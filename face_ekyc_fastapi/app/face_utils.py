"""
Face Detection and Validation Utilities

This module handles:
1. Face detection using MTCNN (Multi-task Cascaded Convolutional Networks)
2. Face position validation (size and location checks)
3. Face extraction and preprocessing for embedding generation

Educational note: MTCNN is a deep learning model that detects faces
and facial landmarks (eyes, nose, mouth) in images. It works in three stages:
- Proposal Network (P-Net): Quick scan for face candidates
- Refine Network (R-Net): Filter false positives
- Output Network (O-Net): Final detection with landmarks
"""

import logging
import cv2
from mtcnn.mtcnn import MTCNN
from app import config

logger = logging.getLogger(__name__)

# Singleton MTCNN detector (reused across all requests)
_detector = MTCNN()


def _good_position(box: tuple[int, int, int, int], shape: tuple[int, ...]) -> bool:
    """
    Check if detected face is in a good position for recognition.
    
    Educational note: A "good position" means the face is:
    1. Large enough (at least 18% of frame dimensions)
    2. Not too close to edges (at least 5% margin)
    3. Properly bounded (positive dimensions)
    
    This filtering improves recognition accuracy by rejecting:
    - Faces that are too far away (small)
    - Partially cut-off faces (at edges)
    - Invalid detections (zero/negative size)
    
    Args:
        box: Face bounding box as (x, y, width, height)
        shape: Image shape as (height, width, channels)
    
    Returns:
        True if face is in good position, False otherwise
    """
    h, w = shape[:2]
    x, y, bw, bh = box
    
    # Check for valid dimensions
    if bw <= 0 or bh <= 0:
        logger.debug("Invalid box dimensions: width or height <= 0")
        return False
    
    # Check minimum face size (percentage of frame)
    min_size = config.MIN_FACE_SIZE
    if bw < w * min_size or bh < h * min_size:
        logger.debug(f"Face too small: {bw}x{bh} vs frame {w}x{h} (min {min_size*100}%)")
        return False
    
    # Check edge margins (face should not be cut off)
    margin = config.EDGE_MARGIN
    if x < w * margin or y < h * margin:
        logger.debug(f"Face too close to left/top edge: ({x}, {y})")
        return False
    
    if (x + bw) > w * (1 - margin) or (y + bh) > h * (1 - margin):
        logger.debug(f"Face too close to right/bottom edge: ({x+bw}, {y+bh}) vs ({w}, {h})")
        return False
    
    return True


def extract_face(image):
    """
    Detect and extract face from an image.
    
    Educational note: This function:
    1. Converts BGR (OpenCV) to RGB (MTCNN expects RGB)
    2. Detects all faces in the image
    3. Selects the most confident detection
    4. Validates face position
    5. Crops and resizes face to 160x160 (FaceNet input size)
    
    Args:
        image: Input image in BGR format (OpenCV default)
    
    Returns:
        Tuple of (face_image, bounding_box, metadata) or None if no face found
        - face_image: 160x160x3 RGB array ready for FaceNet
        - bounding_box: (x, y, width, height) in original image
        - metadata: Dict with 'confidence', 'good_position', etc.
    """
    try:
        # Convert BGR to RGB (MTCNN requires RGB)
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Detect faces
        logger.debug(f"Detecting faces in image of shape {rgb.shape}")
        faces = _detector.detect_faces(rgb)
        
        if not faces:
            logger.debug("No faces detected")
            return None
        
        logger.debug(f"Detected {len(faces)} face(s)")
        
        # Select face with highest confidence
        # Educational note: In multi-face scenarios, we pick the most confident detection
        face = max(faces, key=lambda f: f.get("confidence", 0))
        confidence = face.get("confidence", 0)
        logger.debug(f"Selected face with confidence: {confidence:.4f}")
        
        # Extract bounding box
        x, y, w, h = face["box"]
        
        # Validate coordinates
        if x < 0 or y < 0:
            logger.warning(f"Invalid face coordinates: x={x}, y={y}")
            return None
        
        # Calculate crop boundaries
        x2, y2 = x + w, y + h
        
        # Crop face region
        crop = rgb[y:y2, x:x2]
        
        # Check if crop is valid
        if crop.size == 0:
            logger.warning("Empty crop after extraction")
            return None
        
        # Validate face position
        is_good_pos = _good_position((x, y, w, h), rgb.shape)
        face["good_position"] = is_good_pos
        
        if not is_good_pos:
            logger.debug("Face not in good position")
        
        # Resize to FaceNet input size (160x160)
        # Educational note: Neural networks require fixed input sizes
        face_resized = cv2.resize(crop, (160, 160))
        
        logger.debug(f"Successfully extracted face at ({x}, {y}, {w}, {h})")
        
        return face_resized, (x, y, w, h), face
        
    except Exception as e:
        logger.error(f"Error extracting face: {e}", exc_info=True)
        return None
