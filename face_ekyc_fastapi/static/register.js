/**
 * Face Registration Script
 * 
 * This script handles the guided 10-second registration process where users
 * are instructed to look in different directions to capture multiple angles
 * of their face. This multi-angle approach improves recognition accuracy.
 * 
 * Educational note: The registration process captures ~50 frames from different
 * angles to create a robust face profile. This helps the system recognize the
 * person from various viewing angles and lighting conditions.
 */

// ============================================================================
// DOM Elements and Configuration
// ============================================================================

const video = document.getElementById("video");
const canvas = document.getElementById("canvas");
const statusEl = document.getElementById("status");
const registerBtn = document.getElementById("registerBtn");
const userIdInput = document.getElementById("user_id");

// Registration steps with instructions and durations
const steps = [
  { text: "Look at the Center", seconds: 2, instruction: "Face the camera directly" },
  { text: "Look to the Left", seconds: 2, instruction: "Turn your head left" },
  { text: "Look to the Right", seconds: 2, instruction: "Turn your head right" },
  { text: "Look Up", seconds: 2, instruction: "Tilt your head up slightly" },
  { text: "Look Down", seconds: 2, instruction: "Tilt your head down slightly" }
];

const capturesFPS = 5;  // Frames per second during capture
let videoStream = null;


// ============================================================================
// Camera Initialization
// ============================================================================

/**
 * Initialize webcam and set up video stream.
 * 
 * Educational note: getUserMedia() is a browser API that requests access
 * to the user's camera. It returns a Promise that resolves with a MediaStream.
 */
function initCamera() {
  navigator.mediaDevices.getUserMedia({ 
    video: { 
      width: { ideal: 640 },
      height: { ideal: 480 },
      facingMode: "user"  // Use front camera on mobile devices
    } 
  })
  .then(stream => {
    videoStream = stream;
    video.srcObject = stream;
    updateStatus("Camera ready! Enter your ID and click Register.", "info");
    registerBtn.disabled = false;
  })
  .catch(error => {
    console.error("Camera error:", error);
    updateStatus("❌ Camera permission denied or not available.", "error");
    registerBtn.disabled = true;
  });
}

// Start camera when page loads
initCamera();


// ============================================================================
// UI Helper Functions
// ============================================================================

/**
 * Update status message with styling.
 * 
 * @param {string} message - Message to display
 * @param {string} type - Message type: 'info', 'success', 'error', 'warning'
 */
function updateStatus(message, type = "info") {
  statusEl.textContent = message;
  statusEl.className = `status-${type}`;
  
  // Log to console for debugging
  console.log(`[${type.toUpperCase()}] ${message}`);
}

/**
 * Disable/enable registration button during process.
 * 
 * @param {boolean} disabled - Whether button should be disabled
 */
function setButtonState(disabled) {
  registerBtn.disabled = disabled;
  userIdInput.disabled = disabled;
}


// ============================================================================
// Frame Capture Functions
// ============================================================================

/**
 * Capture frames during a single registration step.
 * 
 * Educational note: This function captures multiple frames over the specified
 * duration at a fixed frame rate. Each frame is converted to a JPEG blob
 * for efficient upload.
 * 
 * @param {number} seconds - Duration to capture frames
 * @param {number} fps - Frames per second to capture
 * @returns {Promise<Blob[]>} Array of captured frame blobs
 */
async function captureFramesForStep(seconds, fps = 5) {
  const frames = [];
  const interval = 1000 / fps;  // Milliseconds between captures
  const endAt = Date.now() + seconds * 1000;
  
  let frameCount = 0;

  // Capture frames until duration expires
  while (Date.now() < endAt) {
    // Set canvas size to match video
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    
    // Draw current video frame to canvas
    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0);
    
    // Convert canvas to blob (compressed JPEG)
    await new Promise(resolve => {
      canvas.toBlob(blob => {
        if (blob) {
          frames.push(blob);
          frameCount++;
        } else {
          console.warn("Failed to create blob from canvas");
        }
        resolve();
      }, "image/jpeg", 0.85);  // 85% quality for good balance of size/quality
    });
    
    // Wait before next capture
    await new Promise(resolve => setTimeout(resolve, interval));
  }
  
  console.log(`Captured ${frameCount} frames in ${seconds} seconds`);
  return frames;
}


// ============================================================================
// Registration Process
// ============================================================================

/**
 * Main registration function - guides user through all steps.
 * 
 * Educational note: This async function:
 * 1. Validates user input
 * 2. Guides through each directional step
 * 3. Captures frames for each step
 * 4. Uploads all frames to server
 * 5. Displays result
 */
async function startRegistration() {
  // Validate user ID
  const userId = userIdInput.value.trim();
  
  if (!userId) {
    updateStatus("⚠️ Please enter a User ID first.", "warning");
    userIdInput.focus();
    return;
  }
  
  // Validate user ID format (alphanumeric, hyphens, underscores only)
  if (!/^[a-zA-Z0-9_-]+$/.test(userId)) {
    updateStatus("⚠️ User ID can only contain letters, numbers, hyphens, and underscores.", "warning");
    userIdInput.focus();
    return;
  }
  
  if (userId.length > 50) {
    updateStatus("⚠️ User ID must be 50 characters or less.", "warning");
    return;
  }
  
  // Disable controls during registration
  setButtonState(true);
  
  const allFrames = [];
  let totalExpectedFrames = 0;
  
  // Calculate expected frames
  steps.forEach(step => {
    totalExpectedFrames += step.seconds * capturesFPS;
  });
  
  updateStatus(`🎥 Starting registration for "${userId}"... (${totalExpectedFrames} frames expected)`, "info");
  
  try {
    // Execute each step sequentially
    for (let i = 0; i < steps.length; i++) {
      const step = steps[i];
      
      // Show current step instruction
      updateStatus(
        `📸 Step ${i + 1}/${steps.length}: ${step.text} - ${step.instruction}`,
        "info"
      );
      
      // Capture frames for this step
      const stepFrames = await captureFramesForStep(step.seconds, capturesFPS);
      allFrames.push(...stepFrames);
      
      console.log(`Step ${i + 1} complete: ${stepFrames.length} frames`);
      
      // Brief pause between steps
      if (i < steps.length - 1) {
        await new Promise(resolve => setTimeout(resolve, 200));
      }
    }
    
    // Check if we captured frames
    if (allFrames.length === 0) {
      updateStatus("❌ No frames captured. Please check your camera.", "error");
      setButtonState(false);
      return;
    }
    
    // Prepare upload
    updateStatus(`📤 Uploading ${allFrames.length} frames... Please wait.`, "info");
    
    const formData = new FormData();
    
    // Append each frame with a unique filename
    allFrames.forEach((blob, idx) => {
      formData.append("frames", blob, `frame_${idx.toString().padStart(3, '0')}.jpg`);
    });
    
    formData.append("user_id", userId);
    
    // Upload to server
    console.log(`Uploading ${allFrames.length} frames for user: ${userId}`);
    
    const response = await fetch("/register", { 
      method: "POST", 
      body: formData 
    });
    
    // Parse response
    const data = await response.json();
    
    if (!response.ok) {
      throw new Error(data.message || `Server error: ${response.status}`);
    }
    
    // Handle response
    if (data.status === "success") {
      updateStatus(
        `✅ ${data.message} (${data.samples} valid samples from ${allFrames.length} frames)`,
        "success"
      );
      
      // Clear input for next registration
      setTimeout(() => {
        userIdInput.value = "";
        updateStatus("Ready for next registration.", "info");
      }, 5000);
      
    } else {
      updateStatus(`❌ Registration failed: ${data.message}`, "error");
    }
    
  } catch (error) {
    console.error("Registration error:", error);
    updateStatus(`❌ Error: ${error.message}`, "error");
  } finally {
    // Re-enable controls
    setButtonState(false);
  }
}


// ============================================================================
// Event Listeners
// ============================================================================

// Register button click handler
registerBtn.addEventListener("click", startRegistration);

// Allow Enter key to trigger registration
userIdInput.addEventListener("keypress", (event) => {
  if (event.key === "Enter") {
    startRegistration();
  }
});

// Cleanup on page unload
window.addEventListener("beforeunload", () => {
  if (videoStream) {
    videoStream.getTracks().forEach(track => track.stop());
  }
});


// ============================================================================
// Educational Console Messages
// ============================================================================

console.log(`
╔═══════════════════════════════════════════════════════════════╗
║        Face Recognition Registration System                   ║
║        Educational Deep Learning Project                      ║
╠═══════════════════════════════════════════════════════════════╣
║                                                               ║
║  Registration Process:                                        ║
║  1. User provides unique ID                                   ║
║  2. System captures ${totalExpectedFrames = steps.reduce((sum, s) => sum + s.seconds * capturesFPS, 0)} frames over 10 seconds in 5 steps    ║
║  3. Each frame is processed to detect and extract face        ║
║  4. FaceNet generates 128-d embeddings from valid faces       ║
║  5. Embeddings are stored in database for future matching     ║
║                                                               ║
║  Technologies:                                                ║
║  - MTCNN for face detection                                   ║
║  - FaceNet for embedding generation                           ║
║  - FastAPI for backend processing                             ║
║  - MediaDevices API for camera access                         ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
`);
