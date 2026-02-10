#!/usr/bin/env python3
"""
Document Parser para UWE Generator
Extrae información de documentos PDF y DOCX para generar modelos UWE
"""

import re
from pathlib import Path

def extract_text_from_pdf(file_path: str) -> str:
    """Extrae texto de un archivo PDF."""
    try:
        import PyPDF2
        text = ""
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() + "\n"
        return text
    except ImportError:
        # Alternativa con pdfplumber
        import pdfplumber
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text += (page.extract_text() or "") + "\n"
        return text

def extract_text_from_docx(file_path: str) -> str:
    """Extrae texto de un archivo DOCX."""
    from docx import Document
    doc = Document(file_path)
    text = ""
    for para in doc.paragraphs:
        text += para.text + "\n"
    # También extraer de tablas
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text += cell.text + " "
            text += "\n"
    return text

def extract_from_document(file_path: str) -> dict:
    """
    Extrae información estructurada de un documento.
    Analiza el texto buscando patrones comunes de requisitos.
    """
    ext = Path(file_path).suffix.lower()
    
    if ext == '.pdf':
        text = extract_text_from_pdf(file_path)
    elif ext in ['.docx', '.doc']:
        text = extract_text_from_docx(file_path)
    else:
        raise ValueError(f"Formato no soportado: {ext}")
    
    return analyze_text(text)

def analyze_text(text: str) -> dict:
    """
    Analiza el texto del documento y extrae información para UWE.
    Busca patrones como: módulos, entidades, casos de uso, actores, etc.
    """
    result = {
        'name': extract_module_name(text),
        'description': extract_description(text),
        'entities': extract_entities(text),
        'relationships': [],
        'pages': extract_pages(text),
        'navigation_links': [],
        'presentations': extract_presentations(text),
        'processes': extract_processes(text),
        'process_flows': [],
        'actors': extract_actors(text),
        'use_cases': extract_use_cases(text),
        'actor_relations': [],
        'use_case_relations': [],
        'activities': extract_activities(text),
        'raw_text': text[:2000]  # Primeros 2000 chars para referencia
    }
    
    # Generar relaciones automáticas
    result['navigation_links'] = generate_nav_links(result['pages'])
    result['actor_relations'] = generate_actor_relations(result['actors'], result['use_cases'])
    
    return result

def extract_module_name(text: str) -> str:
    """Extrae el nombre del módulo/sistema del documento."""
    patterns = [
        r'(?:sistema|módulo|module|proyecto|project)[:\s]+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+)',
        r'(?:título|title)[:\s]+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+)',
        r'^#\s*([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            name = match.group(1).strip()
            # Limpiar y capitalizar
            return ''.join(word.capitalize() for word in name.split()[:3])
    return "NuevoModulo"

def extract_description(text: str) -> str:
    """Extrae la descripción del módulo."""
    patterns = [
        r'(?:descripción|description|resumen|abstract)[:\s]+([^\n]+)',
        r'(?:objetivo|objective)[:\s]+([^\n]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()[:200]
    return ""

def extract_entities(text: str) -> list:
    """Extrae entidades/clases del documento."""
    entities = []
    
    # Buscar patrones de entidades
    patterns = [
        r'(?:entidad|entity|clase|class|tabla|table)[:\s]+(\w+)',
        r'(?:modelo|model)[:\s]+(\w+)',
    ]
    
    found_names = set()
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for name in matches:
            if name.lower() not in ['de', 'del', 'la', 'el', 'los', 'las']:
                found_names.add(name.capitalize())
    
    for name in found_names:
        entity = {
            'name': name,
            'attributes': [
                {'name': 'id', 'type': 'Integer', 'private': True},
            ],
            'methods': []
        }
        entities.append(entity)
    
    # Si no encontró entidades, crear una por defecto
    if not entities:
        entities.append({
            'name': 'EntidadPrincipal',
            'attributes': [
                {'name': 'id', 'type': 'Integer', 'private': True},
                {'name': 'nombre', 'type': 'String', 'private': True},
                {'name': 'fechaCreacion', 'type': 'Date', 'private': True},
            ],
            'methods': [
                {'name': 'validar', 'return': 'Boolean'}
            ]
        })
    
    return entities

def extract_pages(text: str) -> list:
    """Extrae páginas/vistas del documento."""
    pages = []
    
    patterns = [
        r'(?:página|page|vista|view|pantalla|screen)[:\s]+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+)',
        r'(?:formulario|form)[:\s]+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+)',
    ]
    
    found = set()
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for name in matches:
            clean_name = name.strip()[:30]
            if clean_name and clean_name.lower() not in ['de', 'del', 'la', 'el']:
                found.add(clean_name)
    
    # Crear páginas
    for i, name in enumerate(found):
        page_id = ''.join(word.capitalize() for word in name.split())
        pages.append({
            'id': page_id,
            'name': name,
            'stereotype': 'navigationClass',
            'is_home': i == 0
        })
    
    # Páginas por defecto si no encontró
    if not pages:
        pages = [
            {'id': 'Home', 'name': 'Inicio', 'stereotype': 'navigationClass', 'is_home': True},
            {'id': 'FormPrincipal', 'name': 'Formulario Principal', 'stereotype': 'navigationClass', 'is_home': False},
            {'id': 'Resultado', 'name': 'Resultado', 'stereotype': 'navigationClass', 'is_home': False},
        ]
    
    return pages

def extract_presentations(text: str) -> list:
    """Extrae elementos de presentación/UI."""
    presentations = []
    
    # Buscar campos de formulario
    field_patterns = [
        r'(?:campo|field|input)[:\s]+(\w+)',
        r'(?:botón|button)[:\s]+(\w+)',
    ]
    
    fields = []
    for pattern in field_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for field in matches:
            fields.append({'name': field.capitalize(), 'type': 'textInput'})
    
    # Crear presentación por defecto
    presentations.append({
        'name': 'PaginaPrincipal',
        'elements': [
            {'name': 'Header', 'type': 'anchor'},
            {
                'name': 'FormularioPrincipal',
                'type': 'form',
                'fields': fields if fields else [
                    {'name': 'Campo1', 'type': 'textInput'},
                    {'name': 'Campo2', 'type': 'textInput'},
                    {'name': 'EnviarBtn', 'type': 'button'},
                ]
            },
            {'name': 'Footer', 'type': 'anchor'},
        ]
    })
    
    return presentations

def extract_processes(text: str) -> list:
    """Extrae procesos del documento."""
    processes = []
    
    patterns = [
        r'(?:proceso|process|flujo|flow)[:\s]+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+)',
    ]
    
    found = set()
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for name in matches:
            clean = name.strip()[:30]
            if clean:
                found.add(clean)
    
    for name in found:
        proc_id = ''.join(word.capitalize() for word in name.split()) + 'Flow'
        processes.append({
            'id': proc_id,
            'name': proc_id,
            'actions': [
                {'name': 'Entrada', 'type': 'userAction'},
                {'name': 'Procesamiento', 'type': 'systemAction'},
                {'name': 'Salida', 'type': 'displayAction'},
            ]
        })
    
    if not processes:
        processes.append({
            'id': 'ProcesoMain',
            'name': 'ProcesoMain',
            'actions': [
                {'name': 'EntradaDatos', 'type': 'userAction'},
                {'name': 'Validacion', 'type': 'systemAction'},
                {'name': 'MostrarResultado', 'type': 'displayAction'},
            ]
        })
    
    return processes

def extract_actors(text: str) -> list:
    """Extrae actores del documento."""
    actors = []
    
    patterns = [
        r'(?:actor|usuario|user|rol|role)[:\s]+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+)',
    ]
    
    found = set()
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for name in matches:
            clean = name.strip()[:30]
            if clean and clean.lower() not in ['de', 'del', 'la', 'el', 'los', 'las', 'un', 'una']:
                found.add(clean)
    
    for name in found:
        actor_id = ''.join(word.capitalize() for word in name.split())
        actors.append({
            'id': actor_id,
            'name': name
        })
    
    if not actors:
        actors = [
            {'id': 'Usuario', 'name': 'Usuario'},
            {'id': 'Admin', 'name': 'Administrador'},
        ]
    
    return actors

def extract_use_cases(text: str) -> list:
    """Extrae casos de uso del documento."""
    use_cases = []
    
    patterns = [
        r'(?:caso de uso|use case|CU|UC)[:\s-]*(\d*)[:\s]*([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+)',
        r'(?:funcionalidad|functionality|función|function)[:\s]+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+)',
        r'(?:RF|REQ)[:\s-]*(\d+)[:\s]*([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+)',
    ]
    
    found = []
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            if isinstance(match, tuple):
                name = match[-1].strip()[:40]
            else:
                name = match.strip()[:40]
            if name and name.lower() not in ['de', 'del', 'la', 'el']:
                found.append(name)
    
    for i, name in enumerate(found[:10]):  # Máximo 10 casos de uso
        uc_id = f'UC_{i+1}'
        use_cases.append({
            'id': uc_id,
            'name': name,
            'type': 'processing'
        })
    
    if not use_cases:
        use_cases = [
            {'id': 'UC_1', 'name': 'Gestionar Datos', 'type': 'processing'},
            {'id': 'UC_2', 'name': 'Consultar Información', 'type': 'browsing'},
        ]
    
    return use_cases

def extract_activities(text: str) -> list:
    """Extrae actividades del documento."""
    return [{
        'name': 'ActividadPrincipal',
        'steps': [
            {'id': 'A_Form', 'name': 'Mostrar Formulario', 'type': 'displayAction', 'form_type': 'form', 'fields': ['dato1', 'dato2']},
            {'id': 'A_Input', 'name': 'Ingresar Datos', 'type': 'userAction', 'fields': ['dato1', 'dato2']},
            {'id': 'A_Process', 'name': 'Procesar', 'type': 'systemAction', 'fields': ['resultado']},
        ],
        'flow': ['A_Form', 'A_Input', 'A_Process'],
        'flow_labels': {
            'A_Form_A_Input': 'submit',
            'A_Input_A_Process': 'validate'
        }
    }]

def generate_nav_links(pages: list) -> list:
    """Genera enlaces de navegación entre páginas."""
    links = []
    for i in range(len(pages) - 1):
        links.append({
            'from': pages[i]['id'],
            'to': pages[i + 1]['id']
        })
    return links

def generate_actor_relations(actors: list, use_cases: list) -> list:
    """Genera relaciones entre actores y casos de uso."""
    relations = []
    if actors and use_cases:
        # El primer actor se relaciona con todos los casos de uso
        for uc in use_cases:
            relations.append({
                'actor': actors[0]['id'],
                'use_case': uc['id']
            })
    return relations
