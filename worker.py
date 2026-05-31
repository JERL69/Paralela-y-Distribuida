# -*- coding: utf-8 -*-
"""
==========================================================================
PORTAL DE PROCESAMIENTO PARALELO Y DISTRIBUIDO DE VIDEO - WORKER (SOCKETS)
Servidor TCP de sockets que recibe frames, aplica filtros y retorna resultados.
==========================================================================
"""

import socket
import struct
import numpy as np
import cv2

PORT = 5005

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
        height, width = frame.shape[:2]
        return cv2.resize(frame, (width // 2, height // 2))
        
    return frame

def recv_all(conn, length):
    """Recibe exactamente la cantidad de bytes solicitada controlando fragmentación"""
    data = bytearray()
    while len(data) < length:
        packet = conn.recv(length - len(data))
        if not packet:
            return None
        data.extend(packet)
    return bytes(data)

def handle_client(conn, addr):
    print(f"[WORKER] Cliente conectado desde {addr}")
    try:
        while True:
            # 1. Leer encabezado del filtro (16 bytes)
            filter_header = recv_all(conn, 16)
            if not filter_header:
                break
            filter_type = filter_header.decode('utf-8').strip()
            
            # 2. Leer tamaño de la imagen (4 bytes)
            size_header = recv_all(conn, 4)
            if not size_header:
                break
            img_size = struct.unpack('!I', size_header)[0]
            
            # Si el tamaño es 0, el cliente finalizó la transmisión
            if img_size == 0:
                print("[WORKER] Señal de finalización recibida.")
                break
                
            # 3. Leer los bytes de la imagen JPEG
            img_data = recv_all(conn, img_size)
            if not img_data:
                break
                
            # Decodificar JPEG a matriz OpenCV
            np_arr = np.frombuffer(img_data, dtype=np.uint8)
            frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            
            if frame is None:
                print("[WORKER] Error al decodificar el frame.")
                break
                
            # Procesar el frame con el filtro
            processed_frame = apply_filter(frame, filter_type)
            
            # Codificar frame resultante a JPEG
            success, img_encoded = cv2.imencode('.jpg', processed_frame)
            if not success:
                print("[WORKER] Error al codificar el frame resultante.")
                break
                
            encoded_bytes = img_encoded.tobytes()
            encoded_len = len(encoded_bytes)
            
            # 4. Enviar tamaño del frame procesado (4 bytes)
            conn.sendall(struct.pack('!I', encoded_len))
            
            # 5. Enviar los bytes del frame procesado
            conn.sendall(encoded_bytes)
            
    except ConnectionResetError:
        print("[WORKER] El cliente cerró la conexión abruptamente.")
    except Exception as e:
        print(f"[WORKER] Error durante el procesamiento: {e}")
    finally:
        conn.close()
        print(f"[WORKER] Conexión cerrada con {addr}")

def main():
    # Enlazar a 0.0.0.0 para recibir conexiones locales y externas en LAN
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server_socket.bind(('0.0.0.0', PORT))
        server_socket.listen(5)
        print(f"==========================================================================")
        print(f"[WORKER] Servidor de sockets TCP iniciado en el puerto {PORT}")
        print(f"[WORKER] Escuchando conexiones entrantes...")
        print(f"==========================================================================")
        
        while True:
            conn, addr = server_socket.accept()
            handle_client(conn, addr)
            
    except Exception as e:
        print(f"[WORKER] Error fatal en el servidor: {e}")
    finally:
        server_socket.close()

if __name__ == "__main__":
    main()
