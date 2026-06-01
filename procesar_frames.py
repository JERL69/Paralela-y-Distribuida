# -*- coding: utf-8 -*-
"""
==========================================================================
PORTAL DE PROCESAMIENTO PARALELO Y DISTRIBUIDO DE VIDEO - MÓDULO SECUENCIAL
Aplica filtros OpenCV a un video fotograma por fotograma en un solo hilo.
==========================================================================
"""

import sys
import os
import time
import cv2

def apply_filter(frame, filter_type):
    """Aplica el filtro OpenCV seleccionado sobre el frame"""
    if filter_type == "grayscale":
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        
    elif filter_type == "blur":
        return cv2.GaussianBlur(frame, (15, 15), 0)
        
    elif filter_type == "edge":
        edges = cv2.Canny(frame, 100, 200)
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        
    elif filter_type == "resize":
        # Reducir a la mitad de resolución
        height, width = frame.shape[:2]
        return cv2.resize(frame, (width // 2, height // 2))
        
    return frame # Retorna original si no coincide

def main():
    if len(sys.argv) < 4:
        print("Uso: python procesar_frames.py <input_path> <output_path> <filter_type>")
        sys.exit(1)
        
    input_path = sys.argv[1]
    output_path = sys.argv[2]
    filter_type = sys.argv[3]
    
    if not os.path.exists(input_path):
        print(f"Error: El video de entrada '{input_path}' no existe.")
        sys.exit(1)
        
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        print("Error: No se pudo abrir el archivo de video.")
        sys.exit(1)
        
    # Obtener especificaciones del video original
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30.0 # Valor por defecto si falla
        
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Manejar dimensiones para el filtro de resolución
    out_width = width // 2 if filter_type == "resize" else width
    out_height = height // 2 if filter_type == "resize" else height
    
    # Configurar VideoWriter con códec estándar H.264 o MP4V
    fourcc = cv2.VideoWriter_fourcc(*'avc1')
    out = cv2.VideoWriter(output_path, fourcc, fps, (out_width, out_height))
    
    if not out.isOpened():
        print("Error: No se pudo crear el archivo de video de salida.")
        cap.release()
        sys.exit(1)
        
    frame_count = 0
    
    print("Iniciando procesamiento secuencial...")
    sys.stdout.flush()
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        # Procesar
        processed_frame = apply_filter(frame, filter_type)
        
        # Escribir
        out.write(processed_frame)
        
        frame_count += 1
        
        # Reportar progreso a Flask cada 5 frames o al final
        if frame_count % 5 == 0 or frame_count == total_frames:
            progress = int((frame_count / total_frames) * 100)
            print(f"PROGRESS: {progress}")
            sys.stdout.flush()
            
    # Liberar recursos
    cap.release()
    out.release()
    print("PROGRESS: 100")
    print("Procesamiento completado con éxito.")
    sys.stdout.flush()

if __name__ == "__main__":
    main()
