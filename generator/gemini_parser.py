#!/usr/bin/env python3
"""
Gemini Parser para UWE Generator
Usa la API de Gemini para analizar documentos y generar YAML estructurado
"""

import os
import json
import yaml
from pathlib import Path

# Importar extracción de texto
from document_parser import extract_text_from_pdf, extract_text_from_docx

# --- CONSTANTES DE CONFIGURACIÓN ---
# Define el nombre del modelo aquí para cambiarlo fácilmente en el futuro
# Gemini 3 Pro Preview - modelo más inteligente de Google (Nov 2025)
# Contexto: 1M tokens entrada, 64k tokens salida
GEMINI_MODEL_NAME = 'gemini-3-pro-preview' 

# Configuración de generación
GENERATION_CONFIG = {
    "max_output_tokens": 64000,  # Gemini 3 Pro soporta hasta 64k
    "temperature": 0.1,          # Bajo para respuestas precisas (YAML/JSON)
}

def get_gemini_client():
    """Obtiene el cliente de Gemini con la API key."""
    try:
        import google.generativeai as genai
    except ImportError:
        raise ImportError("Instala google-generativeai: pip install google-generativeai")
    
    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        raise ValueError("GEMINI_API_KEY no configurada. Exporta la variable de entorno.")
    
    genai.configure(api_key=api_key)
    
    # Inicialización usando las constantes
    model = genai.GenerativeModel(
        model_name=GEMINI_MODEL_NAME,
        generation_config=genai.GenerationConfig(**GENERATION_CONFIG)
    )
    
    print(f"🤖 Usando modelo: {GEMINI_MODEL_NAME}")
    return model


def list_available_models():
    """Lista todos los modelos disponibles para tu API key."""
    try:
        import google.generativeai as genai
    except ImportError:
        raise ImportError("Instala google-generativeai: pip install google-generativeai")
    
    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        raise ValueError("GEMINI_API_KEY no configurada")
    
    genai.configure(api_key=api_key)
    
    print("Modelos disponibles:")
    for model in genai.list_models():
        if 'generateContent' in model.supported_generation_methods:
            print(f"  ✓ {model.name}")

def get_uwe_prompt():
    """Retorna el prompt para que Gemini genere el YAML UWE."""
    return """Eres un experto en UWE (UML-Based Web Engineering) y análisis de requisitos de software. 
Analiza el documento EXHAUSTIVAMENTE y genera un YAML completo siguiendo el metamodelo UWE.

## INSTRUCCIONES CRÍTICAS PARA CONTENT MODEL (ENTIDADES):

1. **EXTRAE TODAS LAS ENTIDADES** mencionadas en el documento:
   - Busca sustantivos que representen objetos del negocio (Cliente, Producto, Orden, Pago, etc.)
   - Revisa tablas de base de datos si las hay
   - Identifica entidades en los requisitos funcionales (RF)
   
2. **ATRIBUTOS COMPLETOS**: Para cada entidad incluye TODOS los atributos mencionados:
   - Busca en descripciones de formularios
   - Revisa campos mencionados en requisitos
   - Incluye campos de auditoría si se mencionan (fechas, estados, etc.)
   - Si hay descuentos/totales, incluye: subtotal, descuentoAplicado, total
   
3. **PRODUCTOS FÍSICOS vs DIGITALES**: Si el sistema maneja ambos tipos:
   - Crea entidades separadas (ej: Paquete para servicios, ProductoFisico para impresiones)
   - Incluye atributos específicos: tipo, proveedor, costo, precioVenta, estadoPedido

4. **RELACIONES SEMÁNTICAS**: Usa etiquetas que reflejen el negocio:
   - "asignado_a" en lugar de "atiende" para asignaciones
   - "solicita", "genera", "contiene", "incluye", "produce" según contexto
   - Incluye cardinalidades correctas (1, 0..1, 0..*, 1..*)

## INSTRUCCIONES CRÍTICAS PARA ACTORES Y CASOS DE USO:

1. **LEE TODO EL DOCUMENTO** antes de asignar relaciones actor-caso de uso
2. **IDENTIFICA EL ACTOR PRINCIPAL** del sistema (generalmente quien opera el sistema día a día)
3. **BUSCA TABLAS DE ROLES/ACTORES** que describan responsabilidades específicas
4. **ANALIZA CADA CASO DE USO** y determina:
   - ¿Quién INICIA la acción? (actor principal)
   - ¿Quién PARTICIPA condicionalmente? (usar <<extend>>)
   - ¿Quién solo RECIBE el resultado? (no es actor iniciador)
5. **NO ASUMAS** - si el documento dice que el Fotógrafo es el usuario principal, debe conectar con la mayoría de casos de uso
6. **RELACIONES EXTEND**: Usa cuando un actor solo interviene bajo ciertas condiciones

## METAMODELO UWE - REGLAS OBLIGATORIAS:

### PAQUETE CONTENT (Contenido):
- Clases UML estándar que representan datos del dominio
- Estereotipo: <<content>>
- INCLUIR: id, todos los atributos del documento, métodos de validación/cálculo

### PAQUETE NAVIGATION (Navegación):
- **NavigationClass** (<<navigationClass>>): Nodo navegable asociado a una clase del contenido
  - Atributos especiales: isLandmark (accesible desde cualquier lugar), isHome (página inicio)
- **Menu** (<<menu>>): Lista de opciones fijas de navegación
- **Index** (<<index>>): Lista dinámica que permite seleccionar un item
- **Query** (<<query>>): Formulario de búsqueda con filterExpression
- **NavigationLink** (<<navigationLink>>): Enlace estándar entre nodos
- **ProcessLink** (<<processLink>>): Enlace que entra/sale de ProcessClass

### PAQUETE PRESENTATION (Presentación):
- **Page** (<<page>>): Contenedor raíz, página web completa
- **Form** (<<form>>): Agrupador de inputs para envío
- **Anchor** (<<anchor>>): Hipervínculo que dispara navegación
- **Button** (<<button>>): Dispara acción (submit)
- **Text** (<<text>>): Salida de texto estático
- **TextInput** (<<textInput>>): Entrada de texto
- **Choice** (<<choice>>): Selección (dropdown/radio)

### PAQUETE PROCESS (Procesos):
- **ProcessClass** (<<processClass>>): Nodo que representa lógica de negocio
- **UserAction** (<<userAction>>): Paso donde el sistema espera input del usuario
- **SystemAction** (<<systemAction>>): Acción automática del sistema
- **DisplayAction** (<<displayAction>>): Mostrar información al usuario

## FORMATO YAML REQUERIDO:

```yaml
module:
  name: "NombreSistema"
  description: "Descripción"

  # CONTENT MODEL - INCLUIR TODAS LAS ENTIDADES DEL DOCUMENTO
  entities:
    - name: "Cliente"
      attributes:
        - name: "id"
          type: "Integer"
          private: true
        - name: "nombreCompleto"
          type: "String"
          private: true
        - name: "correo"
          type: "String"
          private: true
        - name: "telefono"
          type: "String"
          private: true
      methods:
        - name: "validarDuplicidad"
          return: "Boolean"
    
    - name: "OrdenVenta"
      attributes:
        - name: "id"
          type: "Integer"
          private: true
        - name: "subtotal"
          type: "Decimal"
          private: true
        - name: "descuentoAplicado"
          type: "Decimal"
          private: true
        - name: "total"
          type: "Decimal"
          private: true
        - name: "estadoPago"
          type: "String"
          private: true
      methods:
        - name: "calcularTotal"
          return: "Decimal"
    
    - name: "ProductoFisico"
      attributes:
        - name: "id"
          type: "Integer"
          private: true
        - name: "tipo"
          type: "String"
          private: true
        - name: "proveedor"
          type: "String"
          private: true
        - name: "costo"
          type: "Decimal"
          private: true
        - name: "precioVenta"
          type: "Decimal"
          private: true
        - name: "estadoPedido"
          type: "String"
          private: true

  # RELACIONES - usar etiquetas semánticas del negocio
  relationships:
    - from: "Cliente"
      to: "OrdenVenta"
      from_card: "1"
      to_card: "0..*"
      label: "solicita"
    - from: "OrdenVenta"
      to: "ProductoFisico"
      from_card: "1"
      to_card: "0..*"
      label: "incluye"
    - from: "Usuario"
      to: "SesionFotografica"
      from_card: "1"
      to_card: "0..*"
      label: "asignado_a"

  # NAVIGATION MODEL - Incluir: Home, Menu, Index (listas), Query (búsqueda), NavigationClass (detalles)
  pages:
    - id: "Home"
      name: "Dashboard"
      stereotype: "navigationClass"
      is_home: true
      is_landmark: false
    - id: "MenuPrincipal"
      name: "Menu Principal"
      stereotype: "menu"
      is_landmark: true
    - id: "ClientesIndex"
      name: "Lista de Clientes"
      stereotype: "index"
    - id: "BuscarCliente"
      name: "Buscar Cliente"
      stereotype: "query"
    - id: "ClienteDetalle"
      name: "Perfil Cliente"
      stereotype: "navigationClass"
    - id: "VentasIndex"
      name: "Historial Ventas"
      stereotype: "index"
    - id: "OrdenDetalle"
      name: "Detalle Orden"
      stereotype: "navigationClass"

  # NAVIGATION LINKS - usar processLink cuando el destino es un proceso
  navigation_links:
    - from: "Home"
      to: "MenuPrincipal"
      stereotype: "navigationLink"
    - from: "MenuPrincipal"
      to: "ClientesIndex"
      stereotype: "navigationLink"
    - from: "MenuPrincipal"
      to: "BuscarCliente"
      stereotype: "navigationLink"
    - from: "ClientesIndex"
      to: "ClienteDetalle"
      stereotype: "navigationLink"
    - from: "BuscarCliente"
      to: "ClienteDetalle"
      stereotype: "navigationLink"
    - from: "ClienteDetalle"
      to: "ProcesoCotizacion"
      stereotype: "processLink"
    - from: "OrdenDetalle"
      to: "ProcesoPago"
      stereotype: "processLink"

  # PRESENTATION MODEL
  presentations:
    - name: "HomePage"
      stereotype: "page"
      elements:
        - name: "Header"
          type: "presentationClass"
          children:
            - name: "Logo"
              type: "image"
            - name: "NavMenu"
              type: "anchor"
        - name: "MainForm"
          type: "form"
          fields:
            - name: "Busqueda"
              type: "textInput"
            - name: "Categoria"
              type: "choice"
            - name: "BuscarBtn"
              type: "button"
        - name: "Resultados"
          type: "text"

  # PROCESS MODEL - Definir procesos principales y sus conexiones
  processes:
    - id: "ProcesoAgendar"
      name: "Agendar Sesión"
      actions:
        - name: "ValidarDisponibilidad"
          type: "systemAction"
        - name: "RegistrarAnticipo"
          type: "userAction"
    - id: "ProcesoCotizacion"
      name: "Cotizar y Vender"
      actions:
        - name: "SeleccionarPaquete"
          type: "userAction"
        - name: "AutorizarSocio"
          type: "userAction"
    - id: "ProcesoPago"
      name: "Registrar Pago"
      actions:
        - name: "ValidarSaldoCero"
          type: "systemAction"
    - id: "ProcesoEntrega"
      name: "Entrega Digital"
      actions:
        - name: "GenerarEnlace"
          type: "systemAction"

  # CONEXIONES ENTRE PROCESOS - Flujo de negocio principal
  process_connections:
    - from: "ProcesoAgendar"
      to: "ProcesoCotizacion"
      label: "Cliente asiste"
    - from: "ProcesoCotizacion"
      to: "ProcesoPago"
      label: "Venta confirmada"
    - from: "ProcesoPago"
      to: "ProcesoEntrega"
      label: "Saldo cubierto"

  # FLUJOS INTERNOS (opcional, para detalle)
  process_flows:
    - from: "ValidarDisponibilidad"
      to: "RegistrarAnticipo"
      label: "disponible"

  # REQUIREMENTS MODEL
  actors:
    - id: "Usuario"
      name: "Usuario"

  use_cases:
    - id: "UC_01"
      name: "Iniciar Sesion"
      type: "processing"

  actor_relations:
    - actor: "Usuario"
      use_case: "UC_01"
    - actor: "Admin"
      use_case: "UC_01"
      type: "extend"
      note: "Solo autoriza descuentos"

  use_case_relations:
    - from: "UC_01"
      to: "UC_02"
      type: "include"
    - from: "UC_03"
      to: "UC_02"
      type: "extend"
      label: "si requiere autorización"
    - from: "UC_06"
      to: "UC_04"
      type: "precondition"
      label: "pago completado"

  # ACTIVITIES - Con soporte para nodos de decisión
  activities:
    - name: "ActividadVenta"
      steps:
        - id: "A_SelectClient"
          name: "Seleccionar Cliente"
          type: "userAction"
          fields: ["cliente_id"]
        - id: "A_SelectPackage"
          name: "Seleccionar Paquete"
          type: "userAction"
          fields: ["paquete_id", "extras"]
        - id: "A_AuthDiscount"
          name: "Autorizar Descuento"
          type: "userAction"
          fields: ["credenciales_socio"]
        - id: "A_SaveOrder"
          name: "Guardar Orden"
          type: "systemAction"
          fields: ["orden_id"]
      # Nodos de decisión (diamond)
      decisions:
        - id: "D_Discount"
          question: "Requiere\\nDescuento?"
      # Flujo principal (sin decisiones)
      flow: ["A_SelectClient", "A_SelectPackage"]
      flow_labels:
        A_SelectClient_A_SelectPackage: "next"
      # Flujos de decisión (branches)
      decision_flows:
        - from: "A_SelectPackage"
          to: "D_Discount"
          label: ""
        - from: "D_Discount"
          to: "A_AuthDiscount"
          label: "Sí"
        - from: "D_Discount"
          to: "A_SaveOrder"
          label: "No"
        - from: "A_AuthDiscount"
          to: "A_SaveOrder"
          label: "autorizado"
        - from: "A_SaveOrder"
          to: "A_End"
          label: ""
```

## INSTRUCCIONES FINALES (MUY IMPORTANTE):

### PARA CONTENT MODEL:
1. Extrae TODAS las entidades mencionadas en requisitos funcionales
2. Si hay productos físicos (impresiones, canvas, etc.) crea entidad ProductoFisico
3. Si hay descuentos, incluye: subtotal, descuentoAplicado, total en OrdenVenta
4. Incluye ubicacion y observaciones en entidades de sesiones/citas
5. Usa etiquetas semánticas: "asignado_a", "solicita", "genera", "incluye", "produce"

### PARA NAVIGATION MODEL:
1. Incluye Home (isHome), Menu (isLandmark), Index (listas), Query (búsquedas), NavigationClass (detalles)
2. Patrón: Menu → Index → Detalle → Proceso
3. Para cada Index, crea su correspondiente Detalle (ej: ClientesIndex → ClienteDetalle)
4. Usa `stereotype: "processLink"` cuando el destino es un proceso
5. Usa `stereotype: "navigationLink"` para navegación entre vistas de datos
6. Los Query deben tener acceso desde el menú Y llevar al detalle

### PARA PROCESS MODEL:
1. Identifica los procesos principales del negocio (Agendar, Vender, Pagar, Entregar, etc.)
2. Conecta los procesos en `process_connections` mostrando el flujo de negocio
3. Cada proceso puede tener acciones internas (userAction, systemAction, displayAction)
4. Las etiquetas de conexión deben indicar la condición de transición (ej: "Venta confirmada", "Saldo cubierto")

### PARA REQUIREMENTS MODEL:
1. El actor que opera el sistema día a día conecta con TODOS los casos de uso que inicia
2. Actores que solo autorizan/aprueban usan relación "extend"
3. Si un caso de uso requiere otro completado, usa "precondition"

### PARA ACTIVITIES (Diagramas de Actividad):
1. Usa `decisions` para nodos de decisión (diamond) cuando hay bifurcaciones
2. Usa `decision_flows` para definir los caminos alternativos (Sí/No)
3. El flujo NO debe ser lineal si hay pasos opcionales (como autorización de descuento)
4. Conecta el último paso a "A_End"

### FORMATO:
- IDs en PascalCase sin espacios
- SOLO responde el YAML válido, sin texto adicional ni explicaciones
- NO incluyas bloques de código markdown, solo el YAML puro

DOCUMENTO A ANALIZAR:
"""

def analyze_with_gemini(text: str) -> dict:
    """
    Envía el texto del documento a Gemini y obtiene el YAML estructurado.
    """
    config, _ = analyze_with_gemini_raw(text)
    return config


def analyze_with_gemini_raw(text: str) -> tuple:
    """
    Envía el texto del documento a Gemini y obtiene el YAML estructurado.
    Retorna (config_dict, raw_yaml_string).
    """
    model = get_gemini_client()
    
    # Limitar texto solo si es extremadamente largo (100k caracteres)
    text_limited = text[:100000]
    
    prompt = get_uwe_prompt() + "\n\n" + text_limited
    
    print("📤 Enviando a Gemini...")
    response = model.generate_content(prompt)
    print("📥 Respuesta recibida")
    
    # Extraer el YAML de la respuesta
    yaml_text = response.text
    
    # Limpiar si viene con bloques de código
    if "```yaml" in yaml_text:
        yaml_text = yaml_text.split("```yaml")[1].split("```")[0]
    elif "```" in yaml_text:
        parts = yaml_text.split("```")
        if len(parts) >= 2:
            yaml_text = parts[1]
    
    yaml_text = yaml_text.strip()
    raw_yaml = yaml_text  # Guardar el YAML crudo
    
    # Verificar si el YAML está completo (debe terminar correctamente)
    if not yaml_text.endswith('\n'):
        yaml_text += '\n'
    
    # Parsear YAML
    try:
        config = yaml.safe_load(yaml_text)
        if config is None:
            raise ValueError("YAML vacío")
        return config, raw_yaml
    except yaml.YAMLError as e:
        # Intentar reparar YAML truncado
        print("⚠️ YAML incompleto, intentando reparar...")
        yaml_text = repair_truncated_yaml(yaml_text)
        try:
            config = yaml.safe_load(yaml_text)
            if config:
                return config, raw_yaml
        except:
            pass
        raise ValueError(f"Error parseando YAML de Gemini: {e}\n\nRespuesta:\n{yaml_text[:1000]}")


def repair_truncated_yaml(yaml_text: str) -> str:
    """Intenta reparar un YAML truncado."""
    lines = yaml_text.split('\n')
    
    # Encontrar la última línea completa válida
    valid_lines = []
    for line in lines:
        # Ignorar líneas que parecen truncadas
        if line.strip().endswith('"') or line.strip().endswith("'"):
            valid_lines.append(line)
        elif line.strip() and not line.strip().startswith('-') and ':' not in line and not line.strip()[0].isalnum():
            # Línea sospechosa, parar aquí
            break
        else:
            valid_lines.append(line)
    
    return '\n'.join(valid_lines)

def analyze_document_with_gemini(file_path: str) -> dict:
    """
    Analiza un documento PDF o DOCX usando Gemini.
    Retorna la configuración lista para el generador UWE.
    """
    config, _ = analyze_document_with_gemini_raw(file_path)
    return config


def analyze_document_with_gemini_raw(file_path: str) -> tuple:
    """
    Analiza un documento PDF o DOCX usando Gemini.
    Retorna (config_dict, raw_yaml_string).
    """
    ext = Path(file_path).suffix.lower()
    
    if ext == '.pdf':
        text = extract_text_from_pdf(file_path)
    elif ext in ['.docx', '.doc']:
        text = extract_text_from_docx(file_path)
    else:
        raise ValueError(f"Formato no soportado: {ext}")
    
    if not text or len(text.strip()) < 100:
        raise ValueError("No se pudo extraer suficiente texto del documento")
    
    return analyze_with_gemini_raw(text)

def save_yaml_config(config: dict, output_path: str):
    """Guarda la configuración como archivo YAML."""
    output_dir = Path(output_path).parent
    if str(output_dir) not in ('.', ''):
        output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        yaml.dump(config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
    print(f"✓ Configuración guardada en: {output_path}")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Uso: python gemini_parser.py <documento.docx|pdf> [output.yaml]")
        print("\nAsegúrate de tener configurada la variable GEMINI_API_KEY")
        sys.exit(1)
    
    doc_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else "generated/generated_config.yaml"
    
    print(f"📄 Analizando documento: {doc_path}")
    print("🤖 Enviando a Gemini...")
    
    config = analyze_document_with_gemini(doc_path)
    save_yaml_config(config, output_path)
    
    print(f"\n✅ Listo! Ahora ejecuta:")
    print(f"   python uwe_generator.py {output_path} <output_dir>")
