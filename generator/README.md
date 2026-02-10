# UWE Model Generator

Generador automático de modelos UWE (UML-based Web Engineering) a partir de documentos PDF/DOCX con integración de Gemini AI.

## Instalación (local)

```bash
cd generator
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Configurar Gemini AI (Recomendado)

1. Obtén tu API key gratis en: https://aistudio.google.com/app/apikey
2. Configura la variable de entorno:

```bash
export GEMINI_API_KEY="tu-api-key-aqui"
```

En Windows:

```powershell
$env:GEMINI_API_KEY="tu-api-key-aqui"
```

Con Gemini, el sistema analiza inteligentemente tu documento y extrae automáticamente:
- Entidades y sus atributos
- Casos de uso
- Actores del sistema
- Páginas/módulos
- Flujos de proceso

## Uso

### Opción 1: Interfaz Web (Recomendado)

```bash
source venv/bin/activate
python app.py
```

Abre http://localhost:5001 en tu navegador.

### Opción 1B: Docker (Recomendado para compartir)

```bash
cd generator
docker build -t uwe-generator .
docker run --rm -p 5001:5001 -e GEMINI_API_KEY="tu-api-key-aqui" uwe-generator
```

Abre http://localhost:5001 en tu navegador.

Para cambiar el puerto:

```bash
docker run --rm -p 5001:5001 -e PORT=5001 -e GEMINI_API_KEY="tu-api-key-aqui" uwe-generator
```

### Opción 2: Línea de comandos con Gemini

```bash
# Analizar documento y generar YAML
python gemini_parser.py documento.docx

# Generar modelos UWE desde el YAML
python uwe_generator.py generated/generated_config.yaml
```

### Opción 3: Línea de comandos con YAML manual

```bash
python uwe_generator.py templates/ejemplo_registro.yaml
```

## Modelos Generados

El generador crea 5 modelos UWE en formato PlantUML:
- `Content Model` - Entidades de datos y relaciones
- `Navigation Model` - Estructura de navegación
- `Presentation Model` - Elementos de interfaz
- `Process Model` - Flujos de proceso
- `Requirements Model` - Casos de uso y actividades

Las actividades se generan como archivos `.puml` separados dentro de `Requirements Model`.

Por defecto, la salida se escribe en `generated/` (ignorado por git).

## Estructura del YAML

Ver `templates/ejemplo_registro.yaml` o `templates/sistema_ohana.yaml` para ejemplos completos.

```yaml
module:
  name: "NombreModulo"
  description: "Descripción"
  
  entities:
    - name: "Entidad"
      attributes:
        - name: "campo"
          type: "String"
  
  pages:
    - id: "PageId"
      name: "Nombre"
      is_home: true
  
  actors:
    - id: "Actor1"
      name: "Usuario"
  
  use_cases:
    - id: "UC_01"
      name: "Caso de Uso"
      type: "processing"
```
