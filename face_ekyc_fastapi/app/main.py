"""n Face Recognition Attendance System - Main Application

 This FastAPI application provides endpoints for:
 1. User registration with guided multi-angle face capture
 2. Real-time attendance monitoring with face recognition
 3. Web-based interface for easy interaction

 For students: This file demonstrates RESTful API design, async file handling,
 and integration of computer vision with web technologies.
"""

from typing import List
import time
import logging
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.face_utils import extract_face
from app.embeddings import generate_embedding, save_embedding, identify
from app import config

# Configure logging for debugging and monitoring
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI application
app = FastAPI(
    title="Face Recognition Attendance System",
    description="Educational project for student attendance tracking using deep learning",
    version="2.0.0"
)

# Directory paths - using Path for cross-platform compatibility
BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
ATTENDANCE_FILE = BASE_DIR / config.ATTENDANCE_FILE

# Mount static files (CSS, JS, images)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

logger.info(f"Application started. Base directory: {BASE_DIR}")


@app.get("/", response_class=HTMLResponse)
def index():
    """
    Landing page with navigation to registration and attendance.
    
    Returns:
        HTML page with links to main features
    """
    try:
        with open(TEMPLATES_DIR / "index.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        logger.error(f"Template not found: {TEMPLATES_DIR / 'index.html'}")
        raise HTTPException(status_code=500, detail="Template file missing")


@app.get("/register", response_class=HTMLResponse)
def register_page():
    """
    Registration page with guided 10-second face capture.
    
    The registration process guides users to look in different directions
    to capture multiple angles of their face for better recognition accuracy.
    """
    try:
        with open(TEMPLATES_DIR / "register.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        logger.error(f"Template not found: {TEMPLATES_DIR / 'register.html'}")
        raise HTTPException(status_code=500, detail="Template file missing")


@app.get("/attendance", response_class=HTMLResponse)
def attendance_page():
    """
    Attendance monitoring page with real-time face recognition.
    
    Continuously captures frames and identifies registered users,
    automatically marking their attendance when detected.
    """
    try:
        with open(TEMPLATES_DIR / "attendance.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        logger.error(f"Template not found: {TEMPLATES_DIR / 'attendance.html'}")
        raise HTTPException(status_code=500, detail="Template file missing")


@app.post("/register")
async def register_face(user_id: str = Form(...), frames: List[UploadFile] = File(...)):
    """
    Register a new user by processing multiple face images.
    
    Educational note: This endpoint demonstrates:
    - Async file handling for performance
    - Input validation and sanitization
    - Multi-sample processing for robust recognition
    - Error handling with meaningful feedback
    
    Args:
        user_id: Unique identifier for the user (student ID, employee ID, etc.)
        frames: List of image files captured during registration
    
    Returns:
        JSON response with registration status and number of valid samples
    """
    logger.info(f"Registration attempt for user: {user_id}")
    
    # Validate user ID
    if not user_id or not user_id.strip():
        logger.warning("Registration failed: Empty user ID")
        return JSONResponse(
            {"status": "fail", "message": "User ID is required"},
            status_code=400
        )
    
    # Sanitize user ID (remove special characters, limit length)
    user_id = user_id.strip()[:50]
    if not user_id.replace("_", "").replace("-", "").isalnum():
        logger.warning(f"Registration failed: Invalid user ID format: {user_id}")
        return JSONResponse(
            {"status": "fail", "message": "User ID can only contain letters, numbers, hyphens, and underscores"},
            status_code=400
        )
    
    if not frames:
        logger.warning("Registration failed: No frames uploaded")
        return JSONResponse(
            {"status": "fail", "message": "No frames uploaded"},
            status_code=400
        )
    
    logger.info(f"Processing {len(frames)} frames for {user_id}")
    
    sequence = []
    embeddings = []
    skipped = 0
    
    try:
        # Process each uploaded frame
        for idx, frame in enumerate(frames):
            # Read image bytes
            img_bytes = await frame.read()
            if len(img_bytes) == 0:
                skipped += 1
                continue
            
            # Decode image
            np_img = np.frombuffer(img_bytes, np.uint8)
            image = cv2.imdecode(np_img, cv2.IMREAD_COLOR)
            
            if image is None:
                logger.warning(f"Frame {idx}: Failed to decode image")
                skipped += 1
                continue
            
            # Extract and validate face
            result = extract_face(image)
            if result is None:
                logger.debug(f"Frame {idx}: No face detected")
                skipped += 1
                continue
            
            face, box, meta = result
            
            # Check if face is in good position (not too small, not at edges)
            if not meta.get("good_position", True):
                logger.debug(f"Frame {idx}: Face not in good position")
                skipped += 1
                continue
            
            sequence.append({"face": face, "box": box, "meta": meta})
        
        logger.info(f"Valid frames: {len(sequence)}, Skipped: {skipped}")
        
        # Check if we have enough valid samples
        if len(sequence) < config.MIN_REGISTRATION_SAMPLES:
            logger.warning(f"Registration failed: Only {len(sequence)} valid samples (minimum: {config.MIN_REGISTRATION_SAMPLES})")
            return JSONResponse(
                {
                    "status": "fail",
                    "message": f"Not enough clear face images. Got {len(sequence)}, need at least {config.MIN_REGISTRATION_SAMPLES}. Please ensure good lighting and face the camera directly."
                },
                status_code=400
            )
        
        # Generate embeddings from all valid faces
        for idx, item in enumerate(sequence):
            try:
                embedding = generate_embedding(item["face"])
                embeddings.append(embedding)
            except Exception as e:
                logger.error(f"Frame {idx}: Failed to generate embedding: {e}")
                continue
        
        if not embeddings:
            logger.error("Registration failed: No valid embeddings generated")
            return JSONResponse(
                {"status": "fail", "message": "Failed to process face data"},
                status_code=500
            )
        
        # Save to database
        save_embedding(user_id, embeddings)
        
        logger.info(f"Successfully registered {user_id} with {len(embeddings)} samples")
        
        return {
            "status": "success",
            "message": f"Registration successful! Processed {len(embeddings)} face samples.",
            "samples": len(embeddings),
            "user_id": user_id
        }
        
    except Exception as e:
        logger.error(f"Registration error for {user_id}: {str(e)}", exc_info=True)
        return JSONResponse(
            {"status": "fail", "message": f"Server error during registration: {str(e)}"},
            status_code=500
        )


# Track when each person was last marked present (prevents duplicate entries)
# Educational note: Using monotonic time prevents issues with system clock changes
_last_marked = {}
_mark_cooldown = config.ATTENDANCE_COOLDOWN


@app.post("/recognize")
async def recognize_face(frames: List[UploadFile] = File(...)):
    """
    Recognize a face and mark attendance if identified.
    
    Educational note: This endpoint demonstrates:
    - Multi-frame averaging for robust recognition
    - Cooldown mechanism to prevent duplicate entries
    - CSV file handling with proper headers
    - Distance-based matching with threshold
    
    Args:
        frames: List of image files to analyze
    
    Returns:
        JSON with recognized name and confidence distance
    """
    logger.debug(f"Recognition attempt with {len(frames)} frames")
    
    if not frames:
        return JSONResponse(
            {"status": "fail", "message": "No frames provided"},
            status_code=400
        )
    
    sequence = []
    skipped = 0
    
    try:
        # Process each frame in the burst
        for idx, frame in enumerate(frames):
            img_bytes = await frame.read()
            if len(img_bytes) == 0:
                skipped += 1
                continue
            
            np_img = np.frombuffer(img_bytes, np.uint8)
            image = cv2.imdecode(np_img, cv2.IMREAD_COLOR)
            
            if image is None:
                skipped += 1
                continue
            
            result = extract_face(image)
            if result is None:
                skipped += 1
                continue
            
            face, box, meta = result
            
            # Only use well-positioned faces for recognition
            if not meta.get("good_position", True):
                skipped += 1
                continue
            
            sequence.append({"face": face, "box": box, "meta": meta})
        
        logger.debug(f"Valid frames: {len(sequence)}, Skipped: {skipped}")
        
        # Need at least one valid face to proceed
        if not sequence:
            return {
                "status": "fail",
                "message": "No clear face detected. Please face the camera directly."
            }
        
        # Generate embeddings for all valid faces
        embeddings = []
        for item in sequence:
            try:
                embedding = generate_embedding(item["face"])
                embeddings.append(embedding)
            except Exception as e:
                logger.error(f"Failed to generate embedding: {e}")
                continue
        
        if not embeddings:
            return {
                "status": "fail",
                "message": "Failed to process face data"
            }
        
        # Average multiple embeddings for better accuracy
        avg_embedding = np.mean(np.stack(embeddings), axis=0)
        
        # Identify the person
        name, distance = identify(avg_embedding)
        
        logger.info(f"Recognized: {name} (distance: {distance:.4f})")
        
        # Mark attendance if person is identified and cooldown has passed
        attendance_marked = False
        if name != "Unknown":
            now_ts = time.monotonic()
            last_ts = _last_marked.get(name, 0.0)
            
            # Check cooldown period
            time_since_last = now_ts - last_ts
            if time_since_last >= _mark_cooldown:
                try:
                    # Create attendance file with headers if it doesn't exist
                    if not ATTENDANCE_FILE.exists():
                        with open(ATTENDANCE_FILE, "w", encoding="utf-8") as f:
                            f.write(",".join(config.CSV_HEADERS) + "\n")
                        logger.info(f"Created attendance file: {ATTENDANCE_FILE}")
                    
                    # Append attendance record
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    with open(ATTENDANCE_FILE, "a", encoding="utf-8") as f:
                        f.write(f"{name},{timestamp}\n")
                    
                    _last_marked[name] = now_ts
                    attendance_marked = True
                    logger.info(f"Attendance marked for {name} at {timestamp}")
                    
                except Exception as e:
                    logger.error(f"Failed to mark attendance: {e}", exc_info=True)
            else:
                remaining = int(_mark_cooldown - time_since_last)
                logger.debug(f"{name} in cooldown. {remaining}s remaining")
        
        return {
            "status": "success",
            "name": name,
            "distance": float(distance),
            "confidence": float(1.0 - distance),  # Convert distance to confidence score
            "attendance_marked": attendance_marked,
            "frames_processed": len(embeddings)
        }
        
    except Exception as e:
        logger.error(f"Recognition error: {str(e)}", exc_info=True)
        return JSONResponse(
            {"status": "fail", "message": f"Recognition error: {str(e)}"},
            status_code=500
        )
