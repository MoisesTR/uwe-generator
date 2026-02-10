#!/usr/bin/env python3
"""
UWE Model Generator
Genera automáticamente los 5 modelos UWE (Content, Navigation, Presentation, Process, Requirements)
a partir de un archivo de configuración YAML.
"""

import yaml
import os
import sys
from pathlib import Path

def load_config(config_path: str) -> dict:
    """Carga la configuración del módulo desde un archivo YAML."""
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def generate_content_model(config: dict) -> str:
    """Genera el Content Model en PlantUML."""
    module_name = config['module']['name']
    entities = config['module'].get('entities', [])
    
    puml = f"""@startuml {module_name.lower()}_content

skinparam shadow false
skinparam packageStyle rectangle
skinparam roundCorner 15
skinparam class {{
  BackgroundColor #FEFECE
  BorderColor #A80036
  ArrowColor #A80036
}}

package "Content {module_name}" {{
"""
    
    # Generar clases de entidades
    for entity in entities:
        puml += f'  class {entity["name"]} <<content>> {{\n'
        for attr in entity.get('attributes', []):
            visibility = '-' if attr.get('private', True) else '+'
            puml += f'    {visibility} {attr["name"]} : {attr["type"]}\n'
        for method in entity.get('methods', []):
            puml += f'    + {method["name"]}() : {method.get("return", "void")}\n'
        puml += '  }\n\n'
    
    # Generar relaciones
    for rel in config['module'].get('relationships', []):
        puml += f'  {rel["from"]} "{rel.get("from_card", "1")}" -- "{rel.get("to_card", "1")}" {rel["to"]} : {rel.get("label", "")}\n'
    
    puml += "}\n@enduml\n"
    return puml

def generate_navigation_model(config: dict) -> str:
    """Genera el Navigation Model en PlantUML."""
    module_name = config['module']['name']
    pages = config['module'].get('pages', [])
    processes = config['module'].get('processes', [])
    
    puml = f"""@startuml {module_name.lower()}_navigation

skinparam shadow false
skinparam packageStyle rectangle
skinparam roundCorner 15
skinparam class {{
  BackgroundColor #FEFECE
  BorderColor #A80036
  ArrowColor #A80036
}}

package "Navigation {module_name}" {{
"""
    
    # Generar clases de navegación
    for page in pages:
        is_home = '{tag=isHome}' if page.get('is_home', False) else ''
        is_landmark = '{tag=isLandmark}' if page.get('is_landmark', False) else ''
        stereotype = page.get('stereotype', 'navigationClass')
        puml += f'  class "{page["name"]}" as {page["id"]} <<{stereotype}>> {{\n'
        if is_home:
            puml += f'    {is_home}\n'
        if is_landmark:
            puml += f'    {is_landmark}\n'
        puml += '  }\n\n'
    
    # Generar clases de proceso (para integración con Process Model)
    for proc in processes:
        puml += f'  class "{proc["name"]}" as {proc["id"]} <<processClass>>\n'
    
    if processes:
        puml += '\n'
    
    # Generar enlaces de navegación
    for nav in config['module'].get('navigation_links', []):
        # Determinar si es processLink o navigationLink
        target_id = nav.get('to', '')
        link_type = nav.get('stereotype', 'navigationLink')
        
        # Auto-detectar si el destino es un proceso
        process_ids = [p.get('id', '') for p in processes]
        if target_id in process_ids or link_type == 'processLink':
            link_stereotype = 'processLink'
        else:
            link_stereotype = 'navigationLink'
        
        label = f' ({nav["label"]})' if nav.get('label') else ''
        puml += f'  {nav["from"]} --> {nav["to"]} : <<{link_stereotype}>>{label}\n'
    
    puml += "}\n@enduml\n"
    return puml

def generate_presentation_model(config: dict) -> str:
    """Genera el Presentation Model en PlantUML."""
    module_name = config['module']['name']
    presentations = config['module'].get('presentations', [])
    
    puml = """@startuml
skinparam packageStyle rectangle

package "Presentation" {
"""
    
    for pres in presentations:
        puml += f'\n  \' --- {pres["name"]} ---\n'
        puml += f'  package "{pres["name"]}" <<presentationPage>> {{\n'
        
        for element in pres.get('elements', []):
            elem_type = element.get('type', 'text')
            if elem_type == 'form':
                puml += f'    package ":{element["name"]}" <<inputForm>> {{\n'
                for field in element.get('fields', []):
                    field_type = field.get('type', 'textInput')
                    puml += f'      rectangle ":{field["name"]}" <<{field_type}>>\n'
                puml += '    }\n'
            else:
                puml += f'    rectangle ":{element["name"]}" <<{elem_type}>>\n'
        
        puml += '  }\n'
    
    puml += "\n}\n\n@enduml\n"
    return puml

def generate_process_model(config: dict) -> str:
    """Genera el Process Model en PlantUML."""
    module_name = config['module']['name']
    processes = config['module'].get('processes', [])
    process_connections = config['module'].get('process_connections', [])
    
    puml = f"""@startuml {module_name.lower()}_process

skinparam shadow false
skinparam packageStyle rectangle
skinparam roundCorner 15
skinparam class {{
  BackgroundColor #FEFECE
  BorderColor #A80036
  ArrowColor #A80036
}}

package "Process {module_name}" {{
"""
    
    # Generar clases de proceso principales
    puml += "  ' === Clases de Proceso ===\n"
    for proc in processes:
        puml += f'  class "{proc["name"]}" as {proc["id"]} <<processClass>>\n'
    
    puml += '\n'
    
    # Generar conexiones entre procesos (flujo de negocio)
    if process_connections:
        puml += "  ' === Flujo entre Procesos ===\n"
        for conn in process_connections:
            label = conn.get('label', '')
            label_str = f' : <<processLink>>\\n({label})' if label else ' : <<processLink>>'
            puml += f'  {conn["from"]} --> {conn["to"]}{label_str}\n'
        puml += '\n'
    
    # Generar acciones internas (simplificadas)
    has_actions = any(proc.get('actions') for proc in processes)
    if has_actions:
        puml += "  ' === Acciones Internas ===\n"
        for proc in processes:
            for action in proc.get('actions', []):
                action_type = action.get('type', 'userAction')
                action_id = action["name"].replace(" ", "")
                puml += f'  class "{action["name"]}" as {action_id} <<{action_type}>>\n'
        
        puml += '\n'
        
        # Generar composiciones (proceso contiene acciones)
        puml += "  ' === Composición ===\n"
        for proc in processes:
            for action in proc.get('actions', []):
                action_id = action["name"].replace(" ", "")
                puml += f'  {proc["id"]} *-- {action_id}\n'
        
        puml += '\n'
    
    # Generar transiciones internas
    process_flows = config['module'].get('process_flows', [])
    if process_flows:
        puml += "  ' === Flujo Interno ===\n"
        for flow in process_flows:
            label = f' : {flow["label"]}' if flow.get('label') else ''
            from_id = flow["from"].replace(" ", "")
            to_id = flow["to"].replace(" ", "")
            puml += f'  {from_id} --> {to_id}{label}\n'
    
    puml += "}\n@enduml\n"
    return puml

def generate_requirements_model(config: dict) -> str:
    """Genera el Requirements Model en PlantUML."""
    module_name = config['module']['name']
    use_cases = config['module'].get('use_cases', [])
    actors = config['module'].get('actors', [])
    
    puml = f"""@startuml {module_name.lower()}_requirements
skinparam shadow false
skinparam roundCorner 15
skinparam class {{
  BackgroundColor #FEFECE
  BorderColor #A80036
  ArrowColor #A80036
}}
skinparam usecase {{
  BackgroundColor #FEFECE
  BorderColor #A80036
  ArrowColor #A80036
}}

package "Requirements {module_name}" {{
"""
    
    # Generar casos de uso
    for uc in use_cases:
        uc_type = uc.get('type', 'processing')
        puml += f'  usecase "{uc["name"]}" as {uc["id"]} <<{uc_type}>>\n'
    
    puml += '\n'
    
    # Generar actores
    for actor in actors:
        puml += f'  actor "{actor["name"]}" as {actor["id"]}\n'
    
    puml += '}\n\n'
    
    # Generar relaciones actor-caso de uso
    for rel in config['module'].get('actor_relations', []):
        rel_type = rel.get('type', 'direct')
        note = rel.get('note', '')
        
        if rel_type == 'extend':
            # Relación extend con nota
            note_str = f' : <<extend>>\\n{note}' if note else ' : <<extend>>'
            puml += f'{rel["actor"]} ..> {rel["use_case"]}{note_str}\n'
        else:
            # Relación directa normal
            puml += f'{rel["actor"]} --> {rel["use_case"]}\n'
    
    # Generar relaciones entre casos de uso (include, extend, precondition)
    for rel in config['module'].get('use_case_relations', []):
        rel_type = rel.get('type', 'association')
        label = rel.get('label', '')
        
        if rel_type == 'include':
            # UC_01 incluye UC_02: UC_01 ..> UC_02 : <<include>>
            puml += f'{rel["from"]} ..> {rel["to"]} : <<include>>\n'
        elif rel_type == 'extend':
            # UC_02 extiende UC_01: UC_02 ..> UC_01 : <<extend>>
            # Nota: el "from" es el caso de uso que extiende
            label_str = f'\\n{label}' if label else ''
            puml += f'{rel["from"]} ..> {rel["to"]} : <<extend>>{label_str}\n'
        elif rel_type == 'precondition':
            # UC_06 requiere UC_04: UC_06 ..> UC_04 : <<precondition>>
            label_str = f'\\n{label}' if label else ''
            puml += f'{rel["from"]} ..> {rel["to"]} : <<precondition>>{label_str}\n'
        else:
            # Asociación simple
            puml += f'{rel["from"]} --> {rel["to"]}\n'
    
    puml += '@enduml\n'
    return puml

def generate_activity_models(config: dict) -> dict:
    """Genera Activity Models en PlantUML como archivos separados."""
    module_name = config['module']['name']
    activities = config['module'].get('activities', [])
    models = {}
    
    for activity in activities:
        activity_name = activity["name"]
        safe_name = activity_name.replace(" ", "").replace("/", "")
        puml = f"""@startuml {module_name.lower()}_activity_{safe_name.lower()}
skinparam shadow false
skinparam roundCorner 15

package "Activity {activity_name}" {{
  circle " " as A_Start <<start>>
  circle " " as A_End <<end>>
  skinparam circleBackgroundColor black\n\n"""
        
        reserved_ids = {'A_Start', 'A_End'}
        used_ids = set(reserved_ids)
        id_map = {}
        
        for step in activity.get('steps', []):
            step_type = step.get('type', 'userAction')
            original_id = step["id"]
            safe_id = original_id
            if safe_id in reserved_ids:
                safe_id = f'{safe_id}_Step'
            while safe_id in used_ids:
                safe_id = f'{safe_id}_1'
            used_ids.add(safe_id)
            id_map[original_id] = safe_id
            puml += f'  class "{step["name"]}" as {safe_id} <<{step_type}>> {{\n'
            if step.get('form_type'):
                puml += f'    {{type={step["form_type"]}}}\n'
                puml += '    --\n'
                puml += '    <<interactionPin>>\n'
            for field in step.get('fields', []):
                puml += f'    + {field}\n'
            puml += '  }\n\n'
        
        for decision in activity.get('decisions', []):
            original_id = decision["id"]
            safe_id = original_id
            if safe_id in reserved_ids:
                safe_id = f'{safe_id}_Decision'
            while safe_id in used_ids:
                safe_id = f'{safe_id}_1'
            used_ids.add(safe_id)
            id_map[original_id] = safe_id
            puml += f'  diamond "{decision["question"]}" as {safe_id}\n'
        
        if activity.get('decisions'):
            puml += '\n'
        
        flows = activity.get('flow', [])
        if flows:
            first_id = id_map.get(flows[0], flows[0])
            puml += f'  A_Start --> {first_id}\n'
            for i in range(len(flows) - 1):
                from_id = id_map.get(flows[i], flows[i])
                to_id = id_map.get(flows[i+1], flows[i+1])
                label = activity.get('flow_labels', {}).get(f'{flows[i]}_{flows[i+1]}', '')
                label_str = f' : {label}' if label else ''
                puml += f'  {from_id} --> {to_id}{label_str}\n'
            last_id = id_map.get(flows[-1], flows[-1])
            puml += f'  {last_id} --> A_End\n'
        
        for branch in activity.get('decision_flows', []):
            from_id = id_map.get(branch["from"], branch["from"])
            to_id = id_map.get(branch["to"], branch["to"])
            label = branch.get('label', '')
            label_str = f' : {label}' if label else ''
            puml += f'  {from_id} --> {to_id}{label_str}\n'
        
        puml += "}\n@enduml\n"
        models[f'{module_name.lower()}_activity_{safe_name.lower()}.puml'] = puml
    
    return models

def generate_all_models(config_path: str, output_base: str = 'generated'):
    """Genera todos los modelos UWE a partir de la configuración."""
    config = load_config(config_path)
    module_name = config['module']['name']
    
    # Crear directorios
    dirs = [
        f'Content Model/{module_name}',
        f'Navigation Model/{module_name}',
        f'Presentation Model/{module_name}',
        f'Process Model/{module_name}',
        f'Requirements Model/{module_name}'
    ]
    
    for d in dirs:
        Path(os.path.join(output_base, d)).mkdir(parents=True, exist_ok=True)
    
    # Generar y guardar modelos
    models = {
        f'Content Model/{module_name}/{module_name.lower()}_content.puml': generate_content_model(config),
        f'Navigation Model/{module_name}/{module_name.lower()}_navigation.puml': generate_navigation_model(config),
        f'Presentation Model/{module_name}/{module_name.lower()}_presentation.puml': generate_presentation_model(config),
        f'Process Model/{module_name}/{module_name.lower()}_process.puml': generate_process_model(config),
        f'Requirements Model/{module_name}/{module_name.lower()}_requirements.puml': generate_requirements_model(config),
    }
    
    activity_models = generate_activity_models(config)
    for filename, content in activity_models.items():
        models[f'Requirements Model/{module_name}/{filename}'] = content
    
    for path, content in models.items():
        full_path = os.path.join(output_base, path)
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f'✓ Generado: {path}')
    
    print(f'\n✅ Todos los modelos UWE para "{module_name}" han sido generados exitosamente.')

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Uso: python uwe_generator.py <config.yaml> [output_dir]')
        print('Ejemplo: python uwe_generator.py modules/registro.yaml generated')
        sys.exit(1)
    
    config_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else 'generated'
    
    generate_all_models(config_path, output_dir)
