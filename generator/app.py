#!/usr/bin/env python3
"""
UWE Generator Web App
Interfaz web para generar modelos UWE a partir de documentos PDF/DOCX
Integración con Gemini AI para análisis inteligente
"""

from flask import Flask, render_template, request, jsonify, send_file
import os
import tempfile
import zipfile
from pathlib import Path
from document_parser import extract_from_document
from uwe_generator import (
    generate_content_model,
    generate_navigation_model,
    generate_presentation_model,
    generate_process_model,
    generate_requirements_model,
    generate_activity_models
)
from uwe_validator import validate_and_fix_config, validate_consistency

# Importar parser de Gemini (opcional)
try:
    from gemini_parser import analyze_document_with_gemini, analyze_document_with_gemini_raw
    GEMINI_AVAILABLE = bool(os.environ.get('GEMINI_API_KEY'))
except ImportError:
    GEMINI_AVAILABLE = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, template_folder=os.path.join(BASE_DIR, 'templates'))
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

UPLOAD_FOLDER = tempfile.mkdtemp()

@app.route('/')
def index():
    return render_template('index.html', gemini_available=GEMINI_AVAILABLE)

@app.route('/status')
def status():
    """Retorna el estado de la configuración."""
    return jsonify({
        'gemini_available': GEMINI_AVAILABLE,
        'gemini_configured': bool(os.environ.get('GEMINI_API_KEY'))
    })

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No se encontró archivo'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No se seleccionó archivo'}), 400
    
    # Guardar archivo temporalmente
    ext = Path(file.filename).suffix.lower()
    if ext not in ['.pdf', '.docx', '.doc']:
        return jsonify({'error': 'Formato no soportado. Use PDF o DOCX'}), 400
    
    temp_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(temp_path)
    
    # Verificar si usar Gemini
    use_gemini = request.form.get('use_gemini', 'false').lower() == 'true'
    
    try:
        if use_gemini and GEMINI_AVAILABLE:
            try:
                # Usar Gemini para análisis inteligente
                from gemini_parser import analyze_document_with_gemini_raw
                config, raw_yaml = analyze_document_with_gemini_raw(temp_path)
                extracted = config.get('module', config)
                message = 'Documento analizado con Gemini AI. Revisa la configuración generada.'
                return jsonify({
                    'success': True,
                    'extracted': extracted,
                    'raw_yaml': raw_yaml,
                    'message': message,
                    'used_gemini': True
                })
            except Exception as e:
                # Fallback al parser básico si Gemini falla
                extracted = extract_from_document(temp_path)
                message = (
                    'Gemini no estuvo disponible o falló. '
                    'Se usó el parser básico. Revisa y ajusta la configuración.'
                )
                return jsonify({
                    'success': True,
                    'extracted': extracted,
                    'message': message,
                    'used_gemini': False,
                    'gemini_error': str(e)
                })
        else:
            # Usar parser básico con regex
            extracted = extract_from_document(temp_path)
            message = 'Documento procesado con parser básico. Revisa y ajusta la configuración.'
            return jsonify({
                'success': True,
                'extracted': extracted,
                'message': message,
                'used_gemini': False
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@app.route('/generate', methods=['POST'])
def generate_models():
    data = request.json
    if not data or 'config' not in data:
        return jsonify({'error': 'Configuración no proporcionada'}), 400
    
    config = {'module': data['config']}
    
    # Aplicar validación y correcciones automáticas
    config = validate_and_fix_config(config)
    warnings = validate_consistency(config)
    if warnings:
        print(f"⚠️ Advertencias de validación: {warnings}")
    
    module_name = config['module'].get('name', 'Modulo')
    
    try:
        models = {
            f'{module_name.lower()}_content.puml': generate_content_model(config),
            f'{module_name.lower()}_navigation.puml': generate_navigation_model(config),
            f'{module_name.lower()}_presentation.puml': generate_presentation_model(config),
            f'{module_name.lower()}_process.puml': generate_process_model(config),
            f'{module_name.lower()}_requirements.puml': generate_requirements_model(config),
        }
        models.update(generate_activity_models(config))
        
        # Crear ZIP con todos los archivos
        zip_path = os.path.join(UPLOAD_FOLDER, f'{module_name}_uwe_models.zip')
        with zipfile.ZipFile(zip_path, 'w') as zf:
            for filename, content in models.items():
                zf.writestr(filename, content)
        
        return send_file(
            zip_path,
            mimetype='application/zip',
            as_attachment=True,
            download_name=f'{module_name}_uwe_models.zip'
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/preview', methods=['POST'])
def preview_models():
    data = request.json
    if not data or 'config' not in data:
        return jsonify({'error': 'Configuración no proporcionada'}), 400
    
    config = {'module': data['config']}
    
    try:
        models = {
            'content': generate_content_model(config),
            'navigation': generate_navigation_model(config),
            'presentation': generate_presentation_model(config),
            'process': generate_process_model(config),
            'requirements': generate_requirements_model(config),
        }
        activity_models = generate_activity_models(config)
        return jsonify({'success': True, 'models': models, 'activities': activity_models})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    port = int(os.environ.get('PORT', '5001'))
    app.run(host='0.0.0.0', debug=debug, port=port)
