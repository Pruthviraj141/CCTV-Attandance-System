/**
 * Face Recognition Attendance Monitoring Script
 * 
 * This script continuously monitors the camera feed for registered faces
 * and automatically marks attendance when someone is recognized.
 * 
 * Educational note: The recognition process uses "burst capture" - taking
 * multiple frames in quick succession and averaging their embeddings. This
 * improves accuracy compared to single-frame recognition.
 */

// ============================================================================
// DOM Elements and State Management
// ============================================================================

const video = document.getElementById("video");
const canvas = document.getElementById("canvas");
const statusEl = document.getElementById("status");
const startBtn = document.getElementById("startBtn");
const stopBtn = document.getElementById("stopBtn");
const detectedNameEl = document.getElementById("detectedName");
const confidenceEl = document.getElementById("confidence");
const lastSeenEl = document.getElementById("lastSeen");

let monitoring = false;
let videoStream = null;
let recognitionCount = 0;
let lastRecognizedName = null;
let lastRecognitionTime = null;


// ============================================================================
// Configuration
// ============================================================================

const config = {
  burstFrameCount: 6,      // Number of frames to capture per recognition attempt
  burstFrameDelay: 250,    // Milliseconds between frames in a burst
  recognitionInterval: 1500, // Milliseconds between recognition attempts
  cameraWidth: 640,
  cameraHeight: 480
};


// ============================================================================
// Camera Initialization
// ============================================================================

/**
 * Initialize webcam and set up video stream.
 * 
 * Educational note: The MediaDevices API provides access to camera and
 * microphone. We request video with specific constraints for optimal performance.
 */
function initCamera() {
  navigator.mediaDevices.getUserMedia({ 
    video: {
      width: { ideal: config.cameraWidth },
      height: { ideal: config.cameraHeight },
      facingMode: "user"  // Use front camera on mobile
    }
  })
  .then(stream => {
    videoStream = stream;
    video.srcObject = stream;
    updateStatus("📹 Camera ready. Click 'Start Monitoring' to begin.", "info");
    startBtn.disabled = false;
  })
  .catch(error => {
    console.error("Camera error:", error);
    updateStatus("❌ Camera access denied or unavailable.", "error");
    startBtn.disabled = true;
  });
}

// Initialize camera on page load
initCamera();


// ============================================================================
// UI Helper Functions
// ============================================================================

/**
 * Update status message with color coding.
 * 
 * @param {string} message - Status message to display
 * @param {string} type - Message type: 'info', 'success', 'error', 'warning'
 */
function updateStatus(message, type = "info") {
  statusEl.textContent = message;
  statusEl.className = `status-${type}`;
  console.log(`[${type.toUpperCase()}] ${message}`);
}

/**
 * Update recognition display panel.
 * 
 * @param {string} name - Detected person's name
 * @param {number} confidence - Recognition confidence (0-1)
 * @param {boolean} attendanceMarked - Whether attendance was marked
 */
function updateRecognitionDisplay(name, confidence, attendanceMarked = false) {
  lastRecognizedName = name;
  lastRecognitionTime = new Date();
  
  if (detectedNameEl) {
    detectedNameEl.textContent = name;
    detectedNameEl.className = name !== "Unknown" ? "detected-known" : "detected-unknown";
  }
  
  if (confidenceEl) {
    const confidencePercent = (confidence * 100).toFixed(1);
    confidenceEl.textContent = `${confidencePercent}%`;
    confidenceEl.className = confidence > 0.7 ? "confidence-high" : 
                             confidence > 0.5 ? "confidence-medium" : 
                             "confidence-low";
  }
  
  if (lastSeenEl) {
    lastSeenEl.textContent = lastRecognitionTime.toLocaleTimeString();
  }
  
  // Show attendance status
  if (attendanceMarked) {
    updateStatus(`✅ Attendance marked for ${name}!`, "success");
  }
}


// ============================================================================
// Frame Capture Functions
// ============================================================================

/**
 * Capture a burst of frames for robust recognition.
 * 
 * Educational note: Capturing multiple frames and averaging their embeddings
 * reduces the impact of:
 * - Motion blur
 * - Temporary occlusions (blinking, hand gestures)
 * - Lighting variations
 * - Camera noise
 * 
 * @param {number} framesCount - Number of frames to capture
 * @param {number} intervalMs - Delay between captures in milliseconds
 * @returns {Promise<Blob[]>} Array of captured frame blobs
 */
async function captureBurst(framesCount = 6, intervalMs = 250) {
  const frames = [];
  
  for (let i = 0; i < framesCount; i++) {
    // Set canvas size to match video
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    
    // Draw current video frame
    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0);
    
    // Convert to JPEG blob
    await new Promise(resolve => {
      canvas.toBlob(blob => {
        if (blob) {
          frames.push(blob);
        }
        resolve();
      }, "image/jpeg", 0.85);
    });
    
    // Wait before next capture (except for last frame)
    if (i < framesCount - 1) {
      await new Promise(resolve => setTimeout(resolve, intervalMs));
    }
  }
  
  return frames;
}


// ============================================================================
// Recognition Loop
// ============================================================================

/**
 * Main monitoring loop - continuously captures and recognizes faces.
 * 
 * Educational note: This is an async recursive function that:
 * 1. Captures a burst of frames
 * 2. Sends frames to server for recognition
 * 3. Updates UI with results
 * 4. Waits for interval period
 * 5. Repeats if monitoring is still active
 */
async function loop() {
  // Check if monitoring should continue
  if (!monitoring) {
    return;
  }
  
  recognitionCount++;
  updateStatus(`🔍 Scanning... (attempt #${recognitionCount})`, "info");
  
  try {
    // Capture frames
    const frames = await captureBurst(config.burstFrameCount, config.burstFrameDelay);
    
    if (frames.length === 0) {
      updateStatus("⚠️ No frames captured. Check camera.", "warning");
      setTimeout(loop, config.recognitionInterval);
      return;
    }
    
    // Prepare upload
    const formData = new FormData();
    frames.forEach((blob, idx) => {
      formData.append("frames", blob, `frame_${idx}.jpg`);
    });
    
    // Send to server for recognition
    const response = await fetch("/recognize", { 
      method: "POST", 
      body: formData 
    });
    
    const data = await response.json();
    
    if (!response.ok) {
      throw new Error(data.message || `Server error: ${response.status}`);
    }
    
    // Handle recognition result
    if (data.status === "success") {
      const name = data.name || "Unknown";
      const distance = data.distance || 1.0;
      const confidence = data.confidence || (1.0 - distance);
      const attendanceMarked = data.attendance_marked || false;
      
      // Update display
      updateRecognitionDisplay(name, confidence, attendanceMarked);
      
      // Update status
      if (name !== "Unknown") {
        if (attendanceMarked) {
          updateStatus(`✅ Welcome, ${name}! Attendance recorded.`, "success");
        } else {
          updateStatus(`👤 Detected: ${name} (already marked recently)`, "info");
        }
      } else {
        updateStatus("❓ Face detected but not recognized.", "warning");
      }
      
      console.log(`Recognition result: ${name} (confidence: ${(confidence * 100).toFixed(1)}%, attendance: ${attendanceMarked})`);
      
    } else {
      // No face detected or error
      updateStatus(data.message || "No face detected.", "warning");
      
      // Clear display if no detection
      if (detectedNameEl) {
        detectedNameEl.textContent = "-";
        detectedNameEl.className = "";
      }
      if (confidenceEl) {
        confidenceEl.textContent = "-";
        confidenceEl.className = "";
      }
    }
    
  } catch (error) {
    console.error("Recognition error:", error);
    updateStatus(`❌ Error: ${error.message}`, "error");
  }
  
  // Schedule next recognition attempt
  setTimeout(loop, config.recognitionInterval);
}


// ============================================================================
// Control Functions
// ============================================================================

/**
 * Start continuous monitoring.
 */
function startMonitoring() {
  if (monitoring) {
    return;  // Already monitoring
  }
  
  monitoring = true;
  recognitionCount = 0;
  
  // Update UI
  startBtn.disabled = true;
  stopBtn.disabled = false;
  
  updateStatus("🚀 Monitoring started...", "success");
  console.log("Attendance monitoring started");
  
  // Begin recognition loop
  loop();
}

/**
 * Stop monitoring.
 */
function stopMonitoring() {
  if (!monitoring) {
    return;  // Already stopped
  }
  
  monitoring = false;
  
  // Update UI
  startBtn.disabled = false;
  stopBtn.disabled = true;
  
  updateStatus("⏸️ Monitoring stopped.", "info");
  console.log(`Attendance monitoring stopped after ${recognitionCount} recognition attempts`);
}


// ============================================================================
// Event Listeners
// ============================================================================

// Button click handlers
startBtn.addEventListener("click", startMonitoring);
stopBtn.addEventListener("click", stopMonitoring);

// Keyboard shortcuts
document.addEventListener("keydown", (event) => {
  // Space bar to toggle monitoring
  if (event.code === "Space" && event.target.tagName !== "INPUT") {
    event.preventDefault();
    if (monitoring) {
      stopMonitoring();
    } else {
      startMonitoring();
    }
  }
  
  // Escape to stop
  if (event.code === "Escape") {
    stopMonitoring();
  }
});

// Cleanup on page unload
window.addEventListener("beforeunload", () => {
  if (videoStream) {
    videoStream.getTracks().forEach(track => track.stop());
  }
});

// Prevent accidental navigation during monitoring
window.addEventListener("beforeunload", (event) => {
  if (monitoring) {
    event.preventDefault();
    event.returnValue = "Monitoring is active. Are you sure you want to leave?";
    return event.returnValue;
  }
});


// ============================================================================
// Educational Console Messages
// ============================================================================

console.log(`
╔═══════════════════════════════════════════════════════════════╗
║        Face Recognition Attendance System                     ║
║        Real-time Monitoring Mode                              ║
╠═══════════════════════════════════════════════════════════════╣
║                                                               ║
║  Recognition Process:                                         ║
║  1. Capture ${config.burstFrameCount} frames in burst (every ${config.burstFrameDelay}ms)          ║
║  2. Send frames to server for processing                      ║
║  3. Server detects faces using MTCNN                          ║
║  4. FaceNet generates embeddings from detected faces          ║
║  5. Compare embeddings with database using cosine distance    ║
║  6. Mark attendance if match found (30s cooldown)             ║
║  7. Repeat every ${config.recognitionInterval}ms                                    ║
║                                                               ║
║  Keyboard Shortcuts:                                          ║
║  - SPACE: Start/Stop monitoring                               ║
║  - ESC: Stop monitoring                                       ║
║                                                               ║
║  Technologies:                                                ║
║  - MTCNN: Multi-task CNN for face detection                   ║
║  - FaceNet: Deep learning model for face embeddings           ║
║  - Cosine Distance: Similarity metric for face matching       ║
║  - Burst Capture: Multi-frame averaging for robustness        ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
`);

// Display keyboard shortcuts hint
setTimeout(() => {
  console.log("💡 Tip: Press SPACE to quickly start/stop monitoring");
}, 2000);
