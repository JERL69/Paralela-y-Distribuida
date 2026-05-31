# -*- coding: utf-8 -*-
"""
==========================================================================
PORTAL DE PROCESAMIENTO PARALELO Y DISTRIBUIDO DE VIDEO - BACKEND FLASK
Controla la subida de archivos, ejecución de scripts de cómputo y API JSON.
==========================================================================
"""

import os
import sys, mimetypes
import time
import subprocess
import threading
from flask import Flask, request, jsonify, render_template, send_from_directory
from werkzeug.utils import secure_filename

app = Flask(__name__)

# Configuración de rutas físicas
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
OUTPUT_FOLDER = os.path.join(BASE_DIR, 'salida')
STATIC_VIDEOS_FOLDER = os.path.join(BASE_DIR, 'static', 'videos')

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER

# Asegurar la existencia de las carpetas de trabajo
for folder in [UPLOAD_FOLDER, OUTPUT_FOLDER, STATIC_VIDEOS_FOLDER]:
    os.makedirs(folder, exist_ok=True)

# Extensiones de video permitidas
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}

# Estado global para reportar progreso en tiempo real al frontend
progress_status = {
    "status": "idle",       # idle, processing, completed, error
    "progress": 0,          # Porcentaje (0 - 100)
    "time_taken": 0.0,      # Tiempo medido de procesamiento
    "method": "",           # secuencial, paralelo, distribuido
    "filter": "",           # grayscale, blur, edge, resize
    "output_file": "",      # Nombre del archivo resultante
    "error_message": ""     # Descripción del error si ocurre
}

lock = threading.Lock()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Sirve la interfaz web principal"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Recibe y almacena el video subido por el usuario"""
    if 'file' not in request.files:
        return jsonify({"error": "No se envió ninguna parte del archivo"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No se seleccionó ningún archivo"}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Añadir timestamp para evitar conflictos de nombres de archivo
        unique_filename = f"{int(time.time())}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        return jsonify({
            "message": "Archivo subido exitosamente",
            "filename": unique_filename
        }), 200
    
    return jsonify({"error": "Formato de video no permitido. Use MP4, AVI, MOV o MKV"}), 400

def ejecutar_procesamiento(filename, method, filter_type):
    """
    Función de segundo plano que ejecuta el script correspondiente y captura
    su progreso desde la salida estándar (stdout).
    """
    global progress_status
    
    input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    output_filename = f"processed_{method}_{filename}"
    output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
    
    # Determinar qué script de python se debe ejecutar
    if method == "secuencial":
        script = "procesar_frames.py"
    elif method == "paralelo":
        script = "procesar_frames_paralelo.py"
    elif method == "distribuido":
        script = "maestro.py"
    else:
        with lock:
            progress_status["status"] = "error"
            progress_status["error_message"] = "Método de procesamiento no válido"
        return

    script_path = os.path.join(BASE_DIR, script)
    
    # Configurar el estado de inicio
    with lock:
        progress_status["status"] = "processing"
        progress_status["progress"] = 0
        progress_status["time_taken"] = 0.0
        progress_status["method"] = method
        progress_status["filter"] = filter_type
        progress_status["output_file"] = ""
        progress_status["error_message"] = ""

    start_time = time.time()
    
    try:
        # Ejecutar el script como un subproceso
        # Argumentos: python script.py <input_path> <output_path> <filter_type>
        cmd = [sys.executable, script_path, input_path, output_path, filter_type]
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )
        
        # Leer salida estándar en tiempo real para capturar el progreso
        while True:
            line = process.stdout.readline()
            if not line and process.poll() is not None:
                break
            if line:
                line_str = line.strip()
                if line_str.startswith("PROGRESS:"):
                    try:
                        p_val = int(line_str.split(":")[1].strip())
                        with lock:
                            progress_status["progress"] = p_val
                    except ValueError:
                        pass
        
        # Esperar finalización del proceso
        stdout, stderr = process.communicate()
        
        if process.returncode != 0:
            raise Exception(f"El script falló con código {process.returncode}. Detalles: {stderr}")
            
        elapsed_time = time.time() - start_time
        
        with lock:
            progress_status["status"] = "completed"
            progress_status["progress"] = 100
            progress_status["time_taken"] = round(elapsed_time, 2)
            progress_status["output_file"] = output_filename
            
    except Exception as e:
        elapsed_time = time.time() - start_time
        with lock:
            progress_status["status"] = "error"
            progress_status["time_taken"] = round(elapsed_time, 2)
            progress_status["error_message"] = str(e)

@app.route('/process', methods=['POST'])
def start_processing():
    """Inicia el procesamiento del video en un hilo separado"""
    global progress_status
    
    # Prevenir doble ejecución concurrente
    if progress_status["status"] == "processing":
        return jsonify({"error": "Ya hay un proceso en ejecución. Espera a que termine"}), 400
        
    data = request.get_json()
    if not data:
        return jsonify({"error": "No se enviaron datos JSON en la solicitud"}), 400
        
    filename = data.get('filename')
    method = data.get('method')
    filter_type = data.get('filter')
    
    if not filename or not method or not filter_type:
        return jsonify({"error": "Faltan parámetros de configuración (filename, method, filter)"}), 400
        
    input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(input_path):
        return jsonify({"error": "El video original de entrada no existe en el servidor"}), 404

    # Lanzar procesamiento asíncrono
    thread = threading.Thread(target=ejecutar_procesamiento, args=(filename, method, filter_type))
    thread.daemon = True
    thread.start()
    
    return jsonify({"message": "Procesamiento iniciado con éxito"}), 202

@app.route('/status', methods=['GET'])
def get_status():
    """Retorna el estado y avance actual del procesamiento"""
    with lock:
        return jsonify(progress_status)

@app.route('/download/<filename>', methods=['GET'])
def download_file(filename):
    """Permite la descarga y reproducción del video resultante"""
    safe_filename = secure_filename(filename)
    file_path = os.path.join(app.config['OUTPUT_FOLDER'], safe_filename)
    if not os.path.isfile(file_path):
        return jsonify({"error": "Archivo no encontrado"}), 404
    # Guess MIME type based on extension
    mimetype, _ = mimetypes.guess_type(file_path)
    return send_from_directory(app.config['OUTPUT_FOLDER'], safe_filename, as_attachment=False, mimetype=mimetype or 'application/octet-stream')

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    print(f"Iniciando Servidor Flask en http://0.0.0.0:{port}")
    app.run(host='0.0.0.0', port=port, debug=True)

