#!/bin/bash
# Script para ejecutar el UWE Generator

echo "🔧 UWE Model Generator"
echo "======================"

# Verificar Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 no encontrado. Por favor instálalo primero."
    exit 1
fi

# Crear entorno virtual si no existe
if [ ! -d "venv" ]; then
    echo "📦 Creando entorno virtual..."
    python3 -m venv venv
fi

# Activar entorno virtual
source venv/bin/activate

# Instalar dependencias
echo "📥 Instalando dependencias..."
pip install -r requirements.txt -q

# Ejecutar aplicación
echo ""
echo "🚀 Iniciando servidor en http://localhost:5000"
echo "   Presiona Ctrl+C para detener"
echo ""
python app.py
