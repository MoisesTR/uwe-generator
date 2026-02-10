# UWE Tienda Colectiva - Diagram Generator

Generador de modelos UWE (UML-based Web Engineering) a partir de documentos PDF/DOCX.
Incluye una interfaz web y salida en PlantUML para 5 modelos:
Content, Navigation, Presentation, Process y Requirements.

## Inicio rapido (Docker)

```bash
cd generator
docker build -t uwe-generator .
docker run --rm -p 5001:5001 -e GEMINI_API_KEY="tu-api-key-aqui" uwe-generator
```

Abre http://localhost:5001.

Para cambiar el puerto:

```bash
docker run --rm -p 5001:5001 -e PORT=5001 -e GEMINI_API_KEY="tu-api-key-aqui" uwe-generator
```

### Alternativa con Docker Compose

```bash
export GEMINI_API_KEY="tu-api-key-aqui"
docker compose up --build
```

Abre http://localhost:5001.

## Configurar GEMINI_API_KEY

1. Obtén tu API key gratis en: https://aistudio.google.com/app/apikey
2. Configura la variable de entorno:

macOS/Linux:

```bash
export GEMINI_API_KEY="tu-api-key-aqui"
```

Windows PowerShell:

```powershell
$env:GEMINI_API_KEY="tu-api-key-aqui"
```

Windows CMD:

```bat
set GEMINI_API_KEY=tu-api-key-aqui
```

## Inicio rapido (Local)

```bash
cd generator
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Abre http://localhost:5001.

## CLI (opcional)

```bash
cd generator
source venv/bin/activate
python gemini_parser.py documento.docx
python uwe_generator.py generated/generated_config.yaml
```

## Notas

- Para Gemini AI, exporta `GEMINI_API_KEY` antes de ejecutar.
- Los modelos PlantUML se generan como `.puml`.
- Las actividades se generan como archivos `.puml` separados dentro de `Requirements Model`.
- Por defecto, la salida se escribe en `generated/` (ignorado por git).
