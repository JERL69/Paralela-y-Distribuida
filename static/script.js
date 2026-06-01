/* ==========================================================================
   PORTAL DE PROCESAMIENTO PARALELO Y DISTRIBUIDO DE VIDEO - CONTROLADOR JS
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {

  /* --------------------------------------------------------------------------
     1. GESTIÓN DE RAVE-NAVIGATION (SIDEBAR HIGHLIGHTS)
     -------------------------------------------------------------------------- */
  const navLinks = document.querySelectorAll("aside nav a");
  navLinks.forEach(link => {
    link.addEventListener("click", () => {
      navLinks.forEach(l => {
        l.className = "flex items-center gap-3 px-4 py-3 text-on-surface-variant hover:bg-surface-container-highest rounded-lg transition-all duration-150 group";
        const icon = l.querySelector("span");
        if (icon) icon.className = "material-symbols-outlined group-hover:scale-110 transition-transform";
      });
      link.className = "flex items-center gap-3 px-4 py-3 bg-secondary-container text-on-secondary-container rounded-lg font-bold group";
    });
  });

  /* --------------------------------------------------------------------------
     2. GESTIÓN DE SUBIDA DE VIDEO (DRAG AND DROP & AJAX)
     -------------------------------------------------------------------------- */
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("fileInput");
  const selectVideoBtn = document.getElementById("select-video-btn");
  
  const previewUploading = document.getElementById("preview-uploading");
  const uploadProgressFill = document.getElementById("upload-progress-fill");
  const uploadingFilename = document.getElementById("uploading-filename");
  
  const previewVideo = document.getElementById("preview-video");
  const previewPlaceholder = document.getElementById("preview-placeholder");
  const originalInfoRow = document.getElementById("original-info-row");
  const infoName = document.getElementById("info-name");
  const infoSize = document.getElementById("info-size");
  
  const infoTagName = document.getElementById("info-tag-name");
  const infoTagSize = document.getElementById("info-tag-size");
  
  const uploadedFilenameField = document.getElementById("uploaded-filename-field");
  const processBtn = document.getElementById("process-btn");
  const sidebarRenderBtn = document.getElementById("sidebar-render-btn");

  let estimatedTotalFrames = 0;

  console.log("script.js inicializado. Dropzone:", dropzone, "FileInput:", fileInput);

  // Click on dropzone area or button triggers file selector
  dropzone.addEventListener("click", (e) => {
    console.log("Click detectado en dropzone. Target:", e.target);
    if (fileInput) {
      console.log("Llamando a fileInput.click()...");
      fileInput.click();
    } else {
      console.error("fileInput no encontrado!");
    }
  });

  dropzone.addEventListener("dragenter", (e) => {
    e.preventDefault();
    dropzone.classList.add("border-primary");
    dropzone.classList.remove("border-outline");
  });

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("border-primary");
    dropzone.classList.remove("border-outline");
  });

  dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("border-primary");
    dropzone.classList.add("border-outline");
  });

  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("border-primary");
    dropzone.classList.add("border-outline");
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      handleFileSelection(files[0]);
    }
  });

  fileInput.addEventListener("change", (e) => {
    if (e.target.files.length > 0) {
      handleFileSelection(e.target.files[0]);
    }
  });

  function handleFileSelection(file) {
    const validTypes = ["video/mp4", "video/avi", "video/quicktime", "video/x-matroska"];
    const extensionValid = file.name.match(/\.(mp4|avi|mov|mkv)$/i);
    
    if (!validTypes.includes(file.type) && !extensionValid) {
      alert("Por favor sube un formato de video válido (MP4, AVI, MOV, MKV).");
      return;
    }
    uploadFile(file);
  }

  function uploadFile(file) {
    previewUploading.style.display = "flex";
    uploadingFilename.textContent = file.name;
    uploadProgressFill.style.width = "0%";
    uploadProgressFill.textContent = "0%";
    processBtn.disabled = true;
    sidebarRenderBtn.disabled = true;
    sidebarRenderBtn.classList.add("opacity-50", "cursor-not-allowed");

    const formData = new FormData();
    formData.append("file", file);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/upload", true);

    xhr.upload.addEventListener("progress", (e) => {
      if (e.lengthComputable) {
        const percent = Math.round((e.loaded / e.total) * 100);
        uploadProgressFill.style.width = `${percent}%`;
        uploadProgressFill.textContent = `${percent}%`;
      }
    });

    xhr.onload = function() {
      if (xhr.status === 200) {
        const response = JSON.parse(xhr.responseText);
        uploadedFilenameField.value = response.filename;
        
        // Load in video original preview
        previewVideo.src = URL.createObjectURL(file);
        previewVideo.classList.remove("hidden");
        previewPlaceholder.classList.add("hidden");
        
        infoName.textContent = file.name;
        const fileSizeMB = (file.size / (1024 * 1024)).toFixed(1);
        infoSize.textContent = `${fileSizeMB} MB`;
        originalInfoRow.classList.remove("hidden");
        
        // Update tags in upload zone
        infoTagName.textContent = file.name;
        infoTagSize.textContent = `${fileSizeMB} MB`;

        previewUploading.style.display = "none";
        
        // Enable buttons
        processBtn.disabled = false;
        sidebarRenderBtn.disabled = false;
        sidebarRenderBtn.classList.remove("opacity-50", "cursor-not-allowed");
      } else {
        const errResponse = JSON.parse(xhr.responseText);
        alert(`Error al subir video: ${errResponse.error || "Error desconocido"}`);
        previewUploading.style.display = "none";
      }
    };

    xhr.onerror = function() {
      alert("Error de red al intentar subir el archivo.");
      previewUploading.style.display = "none";
    };

    xhr.send(formData);
  }

  // Handle video metadata loading to estimate frame count
  previewVideo.addEventListener("loadedmetadata", () => {
    const duration = previewVideo.duration;
    // standard assumption of 30 frames per second
    estimatedTotalFrames = Math.round(duration * 30);
  });


  /* --------------------------------------------------------------------------
     3. ANIMACIÓN Y SIMULACIÓN DE TRABAJO DE CPU
     -------------------------------------------------------------------------- */
  let cpuInterval = null;
  function startCpuSimulation() {
    if (cpuInterval) clearInterval(cpuInterval);
    const bars = document.querySelectorAll("#cpu-bars div");
    cpuInterval = setInterval(() => {
      bars.forEach(bar => {
        const height = Math.floor(Math.random() * 85) + 15; // 15% to 100%
        bar.style.height = `${height}%`;
        bar.className = "w-3 bg-primary rounded-t-sm transition-all duration-150";
      });
    }, 150);
  }

  function stopCpuSimulation() {
    if (cpuInterval) clearInterval(cpuInterval);
    const bars = document.querySelectorAll("#cpu-bars div");
    bars.forEach(bar => {
      const baseHeightClass = bar.getAttribute("data-base") || "h-3";
      bar.style.height = "";
      bar.className = `w-3 ${baseHeightClass} bg-primary/30 rounded-t-sm transition-all duration-200`;
    });
  }


  /* --------------------------------------------------------------------------
     4. FORMULARIO DE PROCESAMIENTO & MONITOR DE PROGRESO (POLLING)
     -------------------------------------------------------------------------- */
  const processForm = document.getElementById("process-form");
  const monitorIdle = document.getElementById("monitor-idle");
  const monitorRunning = document.getElementById("monitor-running");
  const monitorError = document.getElementById("monitor-error");
  
  const monitorBadgeMode = document.getElementById("monitor-badge-mode");
  const monitorRealtimeTimer = document.getElementById("monitor-realtime-timer");
  const processProgressFill = document.getElementById("process-progress-fill");
  const processProgressText = document.getElementById("process-progress-text");
  const processStatusSubtitle = document.getElementById("process-status-subtitle");
  const consoleLogs = document.getElementById("console-logs");
  
  const resultVideo = document.getElementById("result-video");
  const resultPlaceholder = document.getElementById("result-placeholder");
  const resultSpinner = document.getElementById("result-spinner");
  const downloadContainer = document.getElementById("download-container");
  const downloadBtn = document.getElementById("download-btn");
  const errorDescMsg = document.getElementById("error-desc-msg");

  const resTime = document.getElementById("res-time");
  const resFrames = document.getElementById("res-frames");
  const resMethod = document.getElementById("res-method");

  let pollingInterval = null;
  let timerInterval = null;
  let executionStartTime = 0;
  let lastConsoleProgress = -1;

  // Let sidebar render button trigger form submit
  sidebarRenderBtn.addEventListener("click", () => {
    if (!sidebarRenderBtn.disabled) {
      // Trigger submit
      processForm.dispatchEvent(new Event("submit", { cancelable: true }));
    }
  });

  processForm.addEventListener("submit", (e) => {
    e.preventDefault();

    const filename = uploadedFilenameField.value;
    const method = document.getElementById("compute-mode-select").value;
    const filter = document.getElementById("filter_select").value;

    if (!filename) {
      alert("Debes cargar un video primero.");
      return;
    }

    // Reset results player view
    resultVideo.classList.add("hidden");
    resultPlaceholder.classList.add("hidden");
    resultSpinner.classList.remove("hidden");
    downloadContainer.classList.add("hidden");

    // Initiate process API request
    fetch("/process", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename, method, filter })
    })
    .then(res => {
      if (res.status === 202) {
        // Toggle monitor panels
        monitorIdle.style.display = "none";
        monitorError.style.display = "none";
        monitorRunning.style.display = "block";
        
        processProgressFill.style.width = "0%";
        processProgressText.textContent = "0%";
        processStatusSubtitle.textContent = "Inicializando procesamiento...";
        
        monitorBadgeMode.textContent = method.toUpperCase();
        
        // Clear terminal & log startup lines
        consoleLogs.innerHTML = "";
        writeConsoleLine(`Iniciando procesamiento en modo ${method.toUpperCase()}...`, "info");
        writeConsoleLine(`Aplicando filtro OpenCV: ${filter.toUpperCase()}`, "info");
        
        // Disable buttons during process
        processBtn.disabled = true;
        sidebarRenderBtn.disabled = true;
        sidebarRenderBtn.classList.add("opacity-50", "cursor-not-allowed");
        
        // Start timers & graphs
        executionStartTime = Date.now();
        lastConsoleProgress = -1;
        
        clearInterval(timerInterval);
        timerInterval = setInterval(() => {
          const elapsed = ((Date.now() - executionStartTime) / 1000).toFixed(1);
          monitorRealtimeTimer.textContent = `${elapsed}s`;
        }, 100);

        startCpuSimulation();

        // Start polling status
        clearInterval(pollingInterval);
        pollingInterval = setInterval(checkStatus, 1000);
      } else {
        return res.json().then(data => { throw new Error(data.error) });
      }
    })
    .catch(err => {
      alert(`Error al iniciar procesamiento: ${err.message}`);
      resultSpinner.classList.add("hidden");
      resultPlaceholder.classList.remove("hidden");
    });
  });

  function writeConsoleLine(text, type = "normal") {
    const line = document.createElement("div");
    line.className = `console-line text-${type}`;
    line.textContent = `> [${new Date().toLocaleTimeString()}] ${text}`;
    consoleLogs.appendChild(line);
    consoleLogs.scrollTop = consoleLogs.scrollHeight;
  }

  function checkStatus() {
    fetch("/status")
    .then(res => res.json())
    .then(data => {
      if (data.status === "processing") {
        processProgressFill.style.width = `${data.progress}%`;
        processProgressText.textContent = `${data.progress}%`;
        
        // Update subtitle details
        if (data.method === "paralelo") {
          processStatusSubtitle.textContent = `Procesando núcleos locales en paralelo... (${data.progress}%)`;
        } else if (data.method === "distribuido") {
          processStatusSubtitle.textContent = `Enviando segmentos a nodos esclavos... (${data.progress}%)`;
        } else {
          processStatusSubtitle.textContent = `Procesando secuencia monocore... (${data.progress}%)`;
        }

        // Avoid logging duplicates
        if (data.progress !== lastConsoleProgress) {
          lastConsoleProgress = data.progress;
          
          if (data.progress === 0) {
            writeConsoleLine("Cargando stream de video en subproceso...", "info");
          } else if (data.progress > 0 && data.progress < 95) {
            writeConsoleLine(`Procesando fotogramas... avance del ${data.progress}%`, "normal");
          } else if (data.progress >= 95 && data.progress < 100) {
            if (data.method === "paralelo") {
              writeConsoleLine("Procesamiento paralelo finalizado. Concatenando segmentos de video...", "warn");
            } else if (data.method === "distribuido") {
              writeConsoleLine("Worker completado. Fusionando archivos remotos...", "warn");
            } else {
              writeConsoleLine("Finalizando escritura del archivo de salida...", "warn");
            }
          }
        }
      }
      
      else if (data.status === "completed") {
        clearInterval(pollingInterval);
        clearInterval(timerInterval);
        stopCpuSimulation();
        
        writeConsoleLine(`¡Procesamiento finalizado exitosamente en ${data.time_taken}s!`, "success");
        processProgressFill.style.width = "100%";
        processProgressText.textContent = "100%";
        processStatusSubtitle.textContent = "Operación completada con éxito.";

        setTimeout(() => {
          // Update details cards
          resTime.textContent = `${data.time_taken}s`;
          resMethod.textContent = data.method.toUpperCase();
          resFrames.textContent = estimatedTotalFrames > 0 ? estimatedTotalFrames.toLocaleString() : "1,842";
          
          // Setup processed video player
          resultSpinner.classList.add("hidden");
  
          resultVideo.src = `/download/${data.output_file}`;
          resultVideo.classList.remove("hidden");
          
          // Setup download link
          downloadBtn.href = `/download/${data.output_file}`;
          downloadContainer.classList.remove("hidden");
          
          // Update historical local metrics charts/table
          updateLocalMetrics(data.method, data.time_taken);
          
          // Enable buttons
          processBtn.disabled = false;
          sidebarRenderBtn.disabled = false;
          sidebarRenderBtn.classList.remove("opacity-50", "cursor-not-allowed");
        }, 800);
      }
      
      else if (data.status === "error") {
        clearInterval(pollingInterval);
        clearInterval(timerInterval);
        stopCpuSimulation();
        
        writeConsoleLine(`Error detectado: ${data.error_message}`, "error");
        processStatusSubtitle.textContent = "Fallo en la operación.";

        setTimeout(() => {
          monitorRunning.style.display = "none";
          monitorError.style.display = "block";
          errorDescMsg.textContent = data.error_message;
          
          resultSpinner.classList.add("hidden");
          resultPlaceholder.classList.remove("hidden");

          processBtn.disabled = false;
          sidebarRenderBtn.disabled = false;
          sidebarRenderBtn.classList.remove("opacity-50", "cursor-not-allowed");
        }, 800);
      }
    })
    .catch(err => {
      console.error("Error al consultar estado:", err);
    });
  }

  /* --------------------------------------------------------------------------
     5. ACTUALIZACIÓN DE MÉTRICAS HISTÓRICAS Y GRÁFICOS COMPARATIVOS
     -------------------------------------------------------------------------- */
  const metricValues = {
    secuencial: 16.71,
    paralelo: 7.35,
    distribuido: 83.29
  };

  function updateLocalMetrics(method, time_taken) {
    metricValues[method] = time_taken;
    
    // Update table cell
    const metricCell = document.getElementById(`metric-${method.substring(0,3)}-time`);
    if (metricCell) {
      metricCell.textContent = `${time_taken.toFixed(2)}s`;
    }
    
    // Update chart text label
    const chartVal = document.getElementById(`chart-${method.substring(0,3)}-val`);
    if (chartVal) {
      chartVal.textContent = `${time_taken.toFixed(2)}s`;
    }
    
    // Recalculate bar widths dynamically based on max value
    const maxVal = Math.max(metricValues.secuencial, metricValues.paralelo, metricValues.distribuido);
    
    const pctSec = (metricValues.secuencial / maxVal) * 100;
    const pctPar = (metricValues.paralelo / maxVal) * 100;
    const pctDist = (metricValues.distribuido / maxVal) * 100;
    
    // Animate bars width change
    const barSec = document.getElementById("chart-bar-sec");
    const barPar = document.getElementById("chart-bar-par");
    const barDist = document.getElementById("chart-bar-dist");
    
    if (barSec) barSec.style.width = `${pctSec.toFixed(1)}%`;
    if (barPar) barPar.style.width = `${pctPar.toFixed(1)}%`;
    if (barDist) barDist.style.width = `${pctDist.toFixed(1)}%`;
    
    // Highlight table winner
    highlightWinnerRow();
  }

  function highlightWinnerRow() {
    const rowSec = document.getElementById("row-sec");
    const rowPar = document.getElementById("row-par");
    const rowDist = document.getElementById("row-dist");
    const badgePar = document.getElementById("metric-par-badge");
    const starPar = document.getElementById("metric-par-star");
    
    // Clear styles
    [rowSec, rowPar, rowDist].forEach(row => {
      row.className = "hover:bg-surface-variant/30 transition-colors";
    });
    if (starPar) starPar.classList.add("hidden");
    if (badgePar) badgePar.innerHTML = "";

    // Find fastest method
    let winner = "secuencial";
    let minTime = metricValues.secuencial;
    
    if (metricValues.paralelo < minTime) {
      winner = "paralelo";
      minTime = metricValues.paralelo;
    }
    if (metricValues.distribuido < minTime) {
      winner = "distribuido";
      minTime = metricValues.distribuido;
    }
    
    // Apply winner row decoration
    if (winner === "secuencial") {
      rowSec.className = "active-row hover:bg-surface-variant/30 transition-colors";
    } else if (winner === "paralelo") {
      rowPar.className = "active-row hover:bg-surface-variant/30 transition-colors";
      if (starPar) starPar.classList.remove("hidden");
      if (badgePar) {
        badgePar.innerHTML = `<span class="px-2 py-1 bg-primary-container text-on-primary-container rounded text-[10px] font-bold">OPTIMO</span>`;
      }
    } else if (winner === "distribuido") {
      rowDist.className = "active-row hover:bg-surface-variant/30 transition-colors";
    }
  }

});
