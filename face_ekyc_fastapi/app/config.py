"""
Configuration file for the Face Recognition Attendance System.
This file contains all adjustable parameters for easy customization.

Students can modify these values to experiment with different settings
and understand how they affect the system's performance.
"""

# ============================================================================
# FACE DETECTION SETTINGS
# ============================================================================

# Minimum face size as percentage of frame (0.18 = 18%)
# Higher values = face must be closer to camera
# Lower values = can detect faces from farther away
MIN_FACE_SIZE = 0.18

# Margin from frame edges (0.05 = 5%)
# Prevents faces that are cut off at edges
EDGE_MARGIN = 0.05

# Face detection confidence threshold (0-1)
# Higher values = more strict detection, fewer false positives
FACE_DETECTION_CONFIDENCE = 0.9


# ============================================================================
# FACE RECOGNITION SETTINGS
# ============================================================================

# Cosine distance threshold for face matching (0-1)
# Lower values = stricter matching (may miss correct matches)
# Higher values = looser matching (may have false positives)
# Recommended range: 0.5 - 0.7
RECOGNITION_THRESHOLD = 0.65

# L2 distance threshold (alternative to cosine distance)
# Used in recognize.py standalone script
# Recommended range: 0.7 - 1.0
L2_DISTANCE_THRESHOLD = 0.9


# ============================================================================
# REGISTRATION SETTINGS
# ============================================================================

# Duration for each directional step during registration (seconds)
REGISTRATION_STEP_DURATION = 2

# Frame capture rate during registration (frames per second)
REGISTRATION_CAPTURE_FPS = 5

# Steps for guided registration (order matters!)
REGISTRATION_STEPS = [
    {"direction": "Center", "duration": 2},
    {"direction": "Left", "duration": 2},
    {"direction": "Right", "duration": 2},
    {"direction": "Up", "duration": 2},
    {"direction": "Down", "duration": 2}
]

# Minimum number of valid samples needed for successful registration
MIN_REGISTRATION_SAMPLES = 10


# ============================================================================
# ATTENDANCE SETTINGS
# ============================================================================

# Cooldown period before same person can be marked present again (seconds)
# Prevents duplicate entries within this time window
ATTENDANCE_COOLDOWN = 30

# Number of frames to capture in each recognition burst
BURST_FRAME_COUNT = 6

# Delay between frames in a burst (milliseconds)
BURST_FRAME_DELAY = 250

# Delay between recognition attempts (seconds)
RECOGNITION_INTERVAL = 1.5

# Minimum presence duration before marking attendance (seconds)
# Used in standalone recognize.py script
MIN_PRESENCE_SECONDS = 5.0


# ============================================================================
# PERFORMANCE SETTINGS
# ============================================================================

# Process every Nth frame for performance optimization
# Higher values = faster but may miss quick movements
PROCESS_EVERY_N_FRAMES = 2

# Frame resize scale for detection (0.5 = half size)
# Smaller values = faster processing but less accurate
DETECTION_SCALE = 0.5

# Video capture settings
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30


# ============================================================================
# FILE PATHS AND DATABASE
# ============================================================================

# Embeddings database filename
EMBEDDINGS_FILE = "embeddings.pkl"

# Attendance CSV filename
ATTENDANCE_FILE = "attendance.csv"

# CSV column headers
CSV_HEADERS = ["Name", "Timestamp"]


# ============================================================================
# UI/UX SETTINGS
# ============================================================================

# Status message display duration (milliseconds)
MESSAGE_DISPLAY_DURATION = 3000

# Video element dimensions (CSS)
VIDEO_WIDTH = "640px"
VIDEO_HEIGHT = "480px"

# Colors for UI feedback
COLOR_SUCCESS = "#28a745"
COLOR_ERROR = "#dc3545"
COLOR_WARNING = "#ffc107"
COLOR_INFO = "#17a2b8"


# ============================================================================
# DEBUGGING AND LOGGING
# ============================================================================

# Enable detailed logging
DEBUG_MODE = True

# Log level: "DEBUG", "INFO", "WARNING", "ERROR"
LOG_LEVEL = "INFO"

# Display frame processing info on video feed
SHOW_FPS_COUNTER = False
