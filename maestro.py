# -*- coding: utf-8 -*-
"""
==========================================================================
PORTAL DE PROCESAMIENTO PARALELO Y DISTRIBUIDO DE VIDEO - MAESTRO (SOCKETS)
Lee el video, envía cada frame al Worker remoto y graba el resultado.
==========================================================================
"""

import sys
import os
import socket
import struct
import numpy as np
import cv2

WORKER_IP = "127.0.0.1" # Modificable según IP real del Worker en red LAN
PORT = 5005

def recv_all(sock, length):
    """Recibe la cantidad exacta de bytes controlando fragmentación"""
    data = bytearray()
    while len(data) < length:
        packet = sock.recv(length - len(data))
        if not packet:
            return None
        data.extend(packet)
    return bytes(data)

def main():
    if len(sys.argv) < 4:
        print("Uso: python maestro.py <input_path> <output_path> <filter_type>")
        sys.exit(1)
        
    input_path = sys.argv[1]
    output_path = sys.argv[2]
    filter_type = sys.argv[3]
    
    if not os.path.exists(input_path):
        print(f"Error: El video de entrada '{input_path}' no existe.")
        sys.exit(1)
        
    # 1. Establecer conexión Socket con el Worker
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # Establecer timeout de conexión corto para evitar que Flask se congele
    sock.settimeout(5.0) 
    
    print(f"[MAESTRO] Conectando al Worker en {WORKER_IP}:{PORT}...")
    sys.stdout.flush()
    
    try:
        sock.connect((WORKER_IP, PORT))
        # Quitar timeout para la transferencia de frames largos
        sock.settimeout(None)
        print("[MAESTRO] Conexión establecida con el Worker.")
        sys.stdout.flush()
    except Exception as e:
        print(f"ERROR: No se pudo conectar al Worker en {WORKER_IP}:{PORT}.")
        print("Detalle: Asegúrate de ejecutar 'worker.py' en segundo plano antes de iniciar el procesamiento distribuido.")
        sys.stdout.flush()
        sys.exit(2)
        
    # 2. Abrir archivo de video local
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        print("Error: No se pudo abrir el archivo de video.")
        sock.close()
        sys.exit(1)
        
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30.0
        
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Ajustar dimensiones de salida para filtro de resize
    out_width = width // 2 if filter_type == "resize" else width
    out_height = height // 2 if filter_type == "resize" else height
    
    fourcc = cv2.VideoWriter_fourcc(*'avc1')
    out = cv2.VideoWriter(output_path, fourcc, fps, (out_width, out_height))
    
    if not out.isOpened():
        print("Error: No se pudo crear el archivo de salida.")
        cap.release()
        sock.close()
        sys.exit(1)
        
    frame_count = 0
    print("Iniciando envío distribuido de frames...")
    sys.stdout.flush()
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            # Codificar frame a JPEG
            success, img_encoded = cv2.imencode('.jpg', frame)
            if not success:
                print(f"[MAESTRO] Error al codificar el frame {frame_count}")
                break
                
            encoded_bytes = img_encoded.tobytes()
            encoded_len = len(encoded_bytes)
            
            # A) Enviar encabezado del filtro (16 bytes)
            filter_header = filter_type.ljust(16).encode('utf-8')
            sock.sendall(filter_header)
            
            # B) Enviar tamaño de la imagen (4 bytes)
            sock.sendall(struct.pack('!I', encoded_len))
            
            # C) Enviar bytes de la imagen
            sock.sendall(encoded_bytes)
            
            # D) Recibir tamaño de la respuesta (4 bytes)
            resp_size_data = recv_all(sock, 4)
            if not resp_size_data:
                raise Exception("Conexión perdida al recibir tamaño del Worker")
            resp_size = struct.unpack('!I', resp_size_data)[0]
            
            # E) Recibir bytes de la respuesta procesada
            resp_img_data = recv_all(sock, resp_size)
            if not resp_img_data:
                raise Exception("Conexión perdida al recibir imagen del Worker")
                
            # Decodificar la respuesta procesada
            np_arr = np.frombuffer(resp_img_data, dtype=np.uint8)
            processed_frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            
            if processed_frame is None:
                raise Exception("Error al decodificar la imagen retornada por el Worker")
                
            # Escribir frame en el video final
            out.write(processed_frame)
            
            frame_count += 1
            
            # Reportar progreso
            if frame_count % 5 == 0 or frame_count == total_frames:
                progress = int((frame_count / total_frames) * 100)
                print(f"PROGRESS: {progress}")
                sys.stdout.flush()
                
        # Enviar señal de fin al Worker (Filtro dummy + tamaño 0)
        filter_header = "done".ljust(16).encode('utf-8')
        sock.sendall(filter_header)
        sock.sendall(struct.pack('!I', 0))
        
    except Exception as e:
        print(f"ERROR_EXECUTION: Error durante la transmisión distribuida: {e}")
        sys.stdout.flush()
        sys.exit(1)
    finally:
        cap.release()
        out.release()
        sock.close()
        
    print("PROGRESS: 100")
    print("Procesamiento distribuido completado con éxito.")
    sys.stdout.flush()

if __name__ == "__main__":
    main()
