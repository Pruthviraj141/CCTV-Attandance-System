const video = document.getElementById("video");
const canvas = document.getElementById("canvas");
const statusEl = document.getElementById("status");

navigator.mediaDevices.getUserMedia({ video: true })
  .then(stream => video.srcObject = stream)
  .catch(() => statusEl.textContent = "Camera permission denied.");

function captureFrames(durationMs = 6000, fps = 5) {
  return new Promise((resolve) => {
    const frames = [];
    const interval = 1000 / fps;
    let elapsed = 0;

    const timer = setInterval(() => {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      canvas.getContext("2d").drawImage(video, 0, 0);
      canvas.toBlob(blob => {
        if (blob) frames.push(blob);
      }, "image/jpeg");

      elapsed += interval;
      if (elapsed >= durationMs) {
        clearInterval(timer);
        setTimeout(() => resolve(frames), 200);
      }
    }, interval);
  });
}

async function sendFrames(endpoint) {
  const userId = document.getElementById("user_id").value.trim();
  statusEl.textContent = "Capturing frames...";

  const frames = await captureFrames(6000, 5);
  if (!frames.length) {
    statusEl.textContent = "No frames captured.";
    return;
  }

  const formData = new FormData();
  frames.forEach((blob, idx) => formData.append("frames", blob, `frame_${idx}.jpg`));
  if (endpoint === "/register") {
    formData.append("user_id", userId);
  }

  statusEl.textContent = "Uploading...";
  const res = await fetch(endpoint, { method: "POST", body: formData });
  const data = await res.json();
  statusEl.textContent = data.message || `Result: ${JSON.stringify(data)}`;
}

function registerUser() {
  const userId = document.getElementById("user_id").value.trim();
  if (!userId) {
    statusEl.textContent = "Enter User ID first.";
    return;
  }
  sendFrames("/register");
}

function recognizeUser() {
  sendFrames("/recognize");
}
