#!/usr/bin/env python3
"""
UWE Validator - Validación y corrección automática de modelos UWE
Aplica reglas de negocio y sintaxis UML para garantizar coherencia
"""

def validate_and_fix_config(config: dict) -> dict:
    """
    Valida y corrige la configuración UWE aplicando reglas de negocio.
    """
    module = config.get('module', config)
    
    # 1. Validar Content Model
    module = fix_content_model(module)
    
    # 2. Validar Navigation Model
    module = fix_navigation_model(module)
    
    # 3. Validar Process Model
    module = fix_process_model(module)
    
    # 4. Validar Requirements Model
    module = fix_requirements_model(module)
    
    if 'module' in config:
        config['module'] = module
    else:
        config = module
    
    return config


def fix_content_model(module: dict) -> dict:
    """
    Reglas genéricas para Content Model:
    - Entidades con "Producto" o "Item" deben tener relación con "Orden" o "Venta"
    - Cardinalidad correcta para relaciones de composición
    """
    relationships = module.get('relationships', [])
    entities = module.get('entities', [])
    entity_names = [e.get('name', '') for e in entities]
    
    # Buscar entidades tipo "Producto" y "Orden"
    producto_entities = [e for e in entity_names if any(k in e.lower() for k in ['producto', 'item', 'articulo'])]
    orden_entities = [e for e in entity_names if any(k in e.lower() for k in ['orden', 'venta', 'pedido'])]
    
    # Verificar que existan relaciones entre Orden y Producto
    for orden in orden_entities:
        for producto in producto_entities:
            has_relation = any(
                (r.get('from') == orden and r.get('to') == producto) or
                (r.get('from') == producto and r.get('to') == orden)
                for r in relationships
            )
            if not has_relation:
                relationships.append({
                    'from': orden,
                    'to': producto,
                    'from_card': '1',
                    'to_card': '0..*',
                    'label': 'incluye'
                })
    
    module['relationships'] = relationships
    return module


def fix_navigation_model(module: dict) -> dict:
    """
    Reglas genéricas para Navigation Model:
    - Cada Index debe poder crear nuevos items (processLink a proceso de creación)
    - Todos los Index deben ser accesibles desde el Menu
    """
    pages = module.get('pages', [])
    nav_links = module.get('navigation_links', [])
    processes = module.get('processes', [])
    
    page_ids = [p.get('id', '') for p in pages]
    process_ids = [p.get('id', '') for p in processes]
    
    # Encontrar el menú principal
    menu_id = None
    for p in pages:
        if p.get('stereotype') == 'menu' or 'menu' in p.get('id', '').lower():
            menu_id = p.get('id')
            break
    
    # Encontrar todos los Index
    index_pages = [p for p in pages if p.get('stereotype') == 'index']
    
    # Regla: Cada Index debe estar conectado al Menu
    if menu_id:
        for index_page in index_pages:
            has_link = any(
                l.get('from') == menu_id and l.get('to') == index_page.get('id')
                for l in nav_links
            )
            if not has_link:
                nav_links.append({
                    'from': menu_id,
                    'to': index_page.get('id'),
                    'stereotype': 'navigationLink'
                })
    
    # Regla: Index relacionados con "Agenda/Calendario/Sesion" deben tener processLink a proceso de creación
    for index_page in index_pages:
        index_name = index_page.get('name', '').lower()
        index_id = index_page.get('id', '')
        
        # Buscar proceso relacionado (Agendar, Crear, Nuevo, etc.)
        for proc in processes:
            proc_name = proc.get('name', '').lower()
            proc_id = proc.get('id', '')
            
            # Heurística: si el index es de "agenda/calendario" y hay proceso de "agendar/crear"
            if any(k in index_name for k in ['agenda', 'calendario', 'sesion', 'cita']):
                if any(k in proc_name for k in ['agendar', 'crear', 'nuevo', 'registrar']):
                    has_link = any(
                        l.get('from') == index_id and l.get('to') == proc_id
                        for l in nav_links
                    )
                    if not has_link:
                        nav_links.append({
                            'from': index_id,
                            'to': proc_id,
                            'stereotype': 'processLink'
                        })
    
    module['navigation_links'] = nav_links
    return module


def fix_process_model(module: dict) -> dict:
    """
    Reglas genéricas para Process Model:
    - Conexiones entre procesos deben tener etiquetas descriptivas
    - Procesos de "Agendar/Reservar" que conectan a "Venta/Cotización" deben indicar condición
    """
    connections = module.get('process_connections', [])
    processes = module.get('processes', [])
    
    # Crear mapa de IDs a nombres
    proc_map = {p.get('id', ''): p.get('name', '') for p in processes}
    
    for conn in connections:
        from_name = proc_map.get(conn.get('from', ''), '').lower()
        to_name = proc_map.get(conn.get('to', ''), '').lower()
        
        # Regla: Agendar/Reservar -> Venta/Cotización debe indicar condición
        if any(k in from_name for k in ['agendar', 'reservar', 'cita']):
            if any(k in to_name for k in ['venta', 'cotiza', 'orden']):
                if not conn.get('label'):
                    conn['label'] = 'Tras evento (Anticipo pagado)'
        
        # Regla: Pago -> Entrega debe indicar condición
        if any(k in from_name for k in ['pago', 'factur', 'cobr']):
            if any(k in to_name for k in ['entrega', 'envio', 'galeria']):
                if not conn.get('label'):
                    conn['label'] = 'Saldo cubierto'
    
    module['process_connections'] = connections
    return module


def fix_requirements_model(module: dict) -> dict:
    """
    Reglas genéricas para Requirements Model:
    - Activities: No permitir flujos que salten pasos críticos (como guardar)
    - Actores de "autorización" deben usar asociación directa, no extend para su UC principal
    - Actores de "apoyo/operativo" deben vincularse a casos de uso de inventario/productos
    """
    
    # Corregir actor_relations
    actor_relations = module.get('actor_relations', [])
    actors = module.get('actors', [])
    use_cases = module.get('use_cases', [])
    
    actor_ids = [a.get('id', '') for a in actors]
    
    # Buscar UC de productos físicos o inventario
    uc_productos = None
    for uc in use_cases:
        name_lower = uc.get('name', '').lower()
        if any(k in name_lower for k in ['producto', 'inventario', 'físico', 'fisico', 'stock']):
            uc_productos = uc.get('id')
            break
    
    # Buscar actor de apoyo operativo
    apoyo_actor = None
    for actor in actors:
        name_lower = actor.get('name', '').lower()
        if any(k in name_lower for k in ['apoyo', 'operativo', 'auxiliar', 'asistente']):
            apoyo_actor = actor.get('id')
            break
    
    # Regla: Actor de apoyo debe estar vinculado a productos físicos
    if apoyo_actor and uc_productos:
        has_relation = any(
            r.get('actor') == apoyo_actor and r.get('use_case') == uc_productos
            for r in actor_relations
        )
        if not has_relation:
            actor_relations.append({
                'actor': apoyo_actor,
                'use_case': uc_productos,
                'type': 'direct'
            })
    
    # Regla: Actores con UC de "autorizar" deben usar asociación directa
    for rel in actor_relations:
        uc_id = rel.get('use_case', '')
        uc_obj = next((uc for uc in use_cases if uc.get('id') == uc_id), None)
        if uc_obj:
            uc_name = uc_obj.get('name', '').lower()
            if 'autorizar' in uc_name or 'aprobar' in uc_name:
                # Este es el UC principal del actor autorizador, debe ser directo
                rel['type'] = 'direct'
    
    module['actor_relations'] = actor_relations
    
    # Corregir Activities
    activities = module.get('activities', [])
    for activity in activities:
        decision_flows = activity.get('decision_flows', [])
        steps = activity.get('steps', [])
        
        # Encontrar paso de "guardar/save"
        save_step = None
        for s in steps:
            if any(k in s.get('id', '').lower() or k in s.get('name', '').lower() 
                   for k in ['save', 'guardar', 'registrar', 'crear']):
                save_step = s.get('id')
                break
        
        # Regla: Eliminar flujos que van directo a A_End sin pasar por guardar
        if save_step:
            # Encontrar pasos que NO son el de guardar
            non_save_steps = [s.get('id') for s in steps if s.get('id') != save_step]
            
            # Eliminar flujos directos a A_End desde pasos que no son guardar
            decision_flows = [
                f for f in decision_flows
                if not (f.get('from') in non_save_steps and f.get('to') == 'A_End')
            ]
            
            # Asegurar que SaveStep -> A_End existe
            has_save_to_end = any(
                f.get('from') == save_step and f.get('to') == 'A_End'
                for f in decision_flows
            )
            if not has_save_to_end:
                decision_flows.append({
                    'from': save_step,
                    'to': 'A_End',
                    'label': ''
                })
        
        activity['decision_flows'] = decision_flows
    
    module['activities'] = activities
    return module


def validate_consistency(config: dict) -> list:
    """
    Valida la consistencia entre los 4 modelos UWE.
    Retorna lista de advertencias.
    """
    warnings = []
    module = config.get('module', config)
    
    # Verificar que los procesos en Navigation coincidan con Process Model
    nav_processes = set()
    for link in module.get('navigation_links', []):
        if link.get('stereotype') == 'processLink':
            nav_processes.add(link.get('to'))
    
    process_ids = {p.get('id') for p in module.get('processes', [])}
    
    missing = nav_processes - process_ids
    if missing:
        warnings.append(f"Procesos referenciados en Navigation pero no definidos en Process: {missing}")
    
    # Verificar que actores tengan al menos un caso de uso
    actors = {a.get('id') for a in module.get('actors', [])}
    actors_with_uc = {r.get('actor') for r in module.get('actor_relations', [])}
    
    orphan_actors = actors - actors_with_uc
    if orphan_actors:
        warnings.append(f"Actores sin casos de uso asignados: {orphan_actors}")
    
    return warnings
