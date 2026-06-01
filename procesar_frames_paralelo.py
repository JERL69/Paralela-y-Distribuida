# -*- coding: utf-8 -*-
"""
==========================================================================
PORTAL DE PROCESAMIENTO PARALELO Y DISTRIBUIDO DE VIDEO - MÓDULO PARALELO
Divide la carga de trabajo en múltiples procesos locales (multiprocessing).
==========================================================================
"""

import sys
import os
import time
import multiprocessing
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
        height, width = frame.shape[:2]
        return cv2.resize(frame, (width // 2, height // 2))
        
    return frame

def worker_process(worker_id, input_path, temp_output_path, start_frame, end_frame, filter_type, queue):
    """
    Proceso hijo: lee e indexa su segmento correspondiente de video,
    aplica filtros y escribe en su respectivo archivo temporal.
    """
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        queue.put((worker_id, "ERROR: No se pudo abrir el video en el worker"))
        return
        
    # Desplazar el puntero de lectura al frame inicial del rango
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30.0
        
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    out_width = width // 2 if filter_type == "resize" else width
    out_height = height // 2 if filter_type == "resize" else height
    
    fourcc = cv2.VideoWriter_fourcc(*'avc1')
    out = cv2.VideoWriter(temp_output_path, fourcc, fps, (out_width, out_height))
    
    if not out.isOpened():
        cap.release()
        queue.put((worker_id, "ERROR: No se pudo crear el VideoWriter temporal"))
        return
        
    frames_to_process = end_frame - start_frame
    processed_count = 0
    
    for _ in range(frames_to_process):
        ret, frame = cap.read()
        if not ret:
            break
            
        processed_frame = apply_filter(frame, filter_type)
        out.write(processed_frame)
        
        processed_count += 1
        
        # Enviar actualización de progreso cada 5 frames
        if processed_count % 5 == 0 or processed_count == frames_to_process:
            queue.put((worker_id, processed_count))
            
    cap.release()
    out.release()
    queue.put((worker_id, "DONE"))

def main():
    if len(sys.argv) < 4:
        print("Uso: python procesar_frames_paralelo.py <input_path> <output_path> <filter_type>")
        sys.exit(1)
        
    input_path = sys.argv[1]
    output_path = sys.argv[2]
    filter_type = sys.argv[3]
    
    if not os.path.exists(input_path):
        print(f"Error: El video '{input_path}' no existe.")
        sys.exit(1)
        
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        print("Error: No se pudo leer el video original.")
        sys.exit(1)
        
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    
    # Determinar número de procesos según núcleos disponibles (min 2, max 4)
    num_workers = min(multiprocessing.cpu_count(), 4)
    if num_workers < 2:
        num_workers = 2
        
    frames_per_worker = total_frames // num_workers
    
    processes = []
    temp_files = []
    queue = multiprocessing.Queue()
    
    print(f"Dividiendo {total_frames} frames en {num_workers} procesos paralelos...")
    sys.stdout.flush()
    
    # Lanzar subprocesos
    for i in range(num_workers):
        start_frame = i * frames_per_worker
        # El último proceso toma el residuo
        end_frame = (i + 1) * frames_per_worker if i < num_workers - 1 else total_frames
        
        temp_file = f"{output_path}.temp_{i}.mp4"
        temp_files.append(temp_file)
        
        p = multiprocessing.Process(
            target=worker_process,
            args=(i, input_path, temp_file, start_frame, end_frame, filter_type, queue)
        )
        processes.append(p)
        p.start()
        
    # Monitorear progreso desde la cola
    finished_workers = 0
    worker_progress = [0] * num_workers
    
    while finished_workers < num_workers:
        try:
            # Obtener datos de la cola con timeout
            msg = queue.get(timeout=1.0)
            worker_id, val = msg
            
            if val == "DONE":
                finished_workers += 1
            elif isinstance(val, str) and val.startswith("ERROR"):
                print(f"Error detectado en Worker {worker_id}: {val}")
                sys.stdout.flush()
                # Terminar todos los procesos
                for p in processes:
                    p.terminate()
                sys.exit(1)
            else:
                worker_progress[worker_id] = val
                
            # Calcular porcentaje de progreso consolidado
            total_processed = sum(worker_progress)
            progress_pct = int((total_processed / total_frames) * 100)
            if progress_pct > 99:
                progress_pct = 99 # Mantener en 99% hasta concatenar
            print(f"PROGRESS: {progress_pct}")
            sys.stdout.flush()
            
        except multiprocessing.queues.Empty:
            # Verificar si algún proceso murió inesperadamente
            for i, p in enumerate(processes):
                if not p.is_alive() and i not in [w for w, val in enumerate(worker_progress) if val == "DONE"]:
                    # Si un proceso murió y no ha marcado DONE, fallar
                    print(f"Error: El proceso paralelo {i} finalizó de forma inesperada.")
                    sys.exit(1)
            continue
            
    # Esperar a que terminen formalmente
    for p in processes:
        p.join()
        
    # Concatenar archivos de video temporales en orden
    print("PROGRESS: 95")
    print("Concatenando segmentos de video...")
    sys.stdout.flush()
    
    out_width = width // 2 if filter_type == "resize" else width
    out_height = height // 2 if filter_type == "resize" else height
    fourcc = cv2.VideoWriter_fourcc(*'avc1')
    
    final_out = cv2.VideoWriter(output_path, fourcc, fps, (out_width, out_height))
    
    if not final_out.isOpened():
        print("Error: No se pudo crear el archivo final de salida.")
        sys.exit(1)
        
    for temp_file in temp_files:
        temp_cap = cv2.VideoCapture(temp_file)
        while temp_cap.isOpened():
            ret, frame = temp_cap.read()
            if not ret:
                break
            final_out.write(frame)
        temp_cap.release()
        
        # Eliminar archivo temporal
        try:
            os.remove(temp_file)
        except OSError:
            pass
            
    final_out.release()
    print("PROGRESS: 100")
    print("Procesamiento paralelo completado exitosamente.")
    sys.stdout.flush()

if __name__ == "__main__":
    # Necesario para correcto empaquetado de subprocesos en Windows
    multiprocessing.freeze_support()
    main()
