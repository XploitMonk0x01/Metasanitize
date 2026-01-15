#!/bin/bash
# MetaSanitize GUI Launcher for Linux/macOS

cd "$(dirname "$0")"

if [ -f "venv/bin/python" ]; then
    echo "Starting MetaSanitize GUI..."
    venv/bin/python -m metasanitize gui
elif [ -f "venv/bin/python3" ]; then
    echo "Starting MetaSanitize GUI..."
    venv/bin/python3 -m metasanitize gui
else
    echo "Virtual environment not found!"
    echo "Please run: python -m venv venv"
    echo "Then: venv/bin/pip install -r requirements.txt"
    exit 1
fi
