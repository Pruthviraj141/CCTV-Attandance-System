"""
Face Embedding Generation and Identification Module

This module handles:
1. FaceNet model initialization and lazy loading
2. Converting face images to 128-dimensional embeddings
3. Matching embeddings against database using cosine similarity
4. Thread-safe singleton pattern for model reuse

Educational note: Embeddings are compact numerical representations
that capture facial features. Similar faces have similar embeddings,
making comparison easy using distance metrics.
"""

import os
import ssl
import threading
import logging

import certifi
import numpy as np
from keras_facenet import FaceNet

from app.database import load_db, save_db
from app import config

# SSL certificate setup for downloading pre-trained models
os.environ.setdefault("SSL_CERT_FILE", certifi.where())
ssl._create_default_https_context = lambda: ssl.create_default_context(cafile=certifi.where())

logger = logging.getLogger(__name__)

# Singleton pattern for FaceNet model (lazy loading to save memory)
_embedder = None
_embedder_lock = threading.Lock()


def _get_embedder() -> FaceNet:
    """
    Get or create the FaceNet embedder using thread-safe lazy initialization.
    
    Educational note: The singleton pattern ensures only one model instance
    exists in memory, saving resources. The lock prevents race conditions
    in multi-threaded environments.
    
    Returns:
        Initialized FaceNet model instance
    """
    global _embedder
    if _embedder is None:
        with _embedder_lock:
            # Double-check pattern: check again inside lock
            if _embedder is None:
                logger.info("Initializing FaceNet model...")
                try:
                    _embedder = FaceNet()
                    logger.info("FaceNet model loaded successfully")
                except Exception as e:
                    logger.error(f"Failed to load FaceNet model: {e}")
                    raise
    return _embedder


def _normalize(vec: np.ndarray) -> np.ndarray:
    """
    Normalize vector to unit length using L2 norm.
    
    Educational note: Normalization ensures all embeddings have the same scale,
    making distance comparisons fair. L2 norm is the Euclidean length of the vector.
    
    Formula: normalized_vec = vec / ||vec||
    
    Args:
        vec: Input vector to normalize
    
    Returns:
        L2-normalized vector
    """
    norm = np.linalg.norm(vec)
    if norm == 0:
        logger.warning("Zero-norm vector encountered during normalization")
        return vec
    return vec / norm


def generate_embedding(face: np.ndarray) -> np.ndarray:
    """
    Generate a 128-dimensional embedding from a face image.
    
    Educational note: The FaceNet model converts a 160x160x3 face image
    into a compact 128-number vector that uniquely represents the face.
    Similar faces produce similar embeddings.
    
    Args:
        face: Face image array of shape (160, 160, 3) in RGB format
    
    Returns:
        Normalized 128-dimensional embedding vector
    
    Raises:
        Exception: If embedding generation fails
    """
    try:
        embedder = _get_embedder()
        
        # Ensure correct input shape
        if face.shape != (160, 160, 3):
            logger.warning(f"Unexpected face shape: {face.shape}, expected (160, 160, 3)")
        
        # Generate embedding and normalize
        emb = embedder.embeddings([face])[0]
        normalized_emb = _normalize(emb)
        
        logger.debug(f"Generated embedding with shape {normalized_emb.shape}")
        return normalized_emb
        
    except Exception as e:
        logger.error(f"Failed to generate embedding: {e}")
        raise


def save_embedding(user_id: str, embeddings: list[np.ndarray]) -> None:
    """
    Save embeddings for a user to the database.
    
    Educational note: Storing multiple embeddings per person (from different
    angles and lighting) improves recognition accuracy. The database uses
    pickle format for easy serialization of NumPy arrays.
    
    Args:
        user_id: Unique identifier for the user
        embeddings: List of embedding vectors to save
    
    Raises:
        Exception: If database operations fail
    """
    try:
        logger.info(f"Saving {len(embeddings)} embeddings for user: {user_id}")
        
        db = load_db()
        
        # Initialize or append embeddings
        if user_id not in db:
            db[user_id] = []
            logger.info(f"Created new entry for {user_id}")
        else:
            logger.info(f"Updating existing entry for {user_id} ({len(db[user_id])} existing samples)")
        
        db[user_id].extend(embeddings)
        save_db(db)
        
        logger.info(f"Successfully saved embeddings for {user_id}. Total samples: {len(db[user_id])}")
        
    except Exception as e:
        logger.error(f"Failed to save embeddings for {user_id}: {e}")
        raise


def identify(embedding: np.ndarray, threshold: float = None) -> tuple[str, float]:
    """
    Identify a person by comparing an embedding against the database.
    
    Educational note: Uses cosine distance to measure similarity.
    Cosine distance = 1 - cosine_similarity = 1 - (vec1 · vec2)
    Lower distance means more similar faces.
    
    Process:
    1. Load all registered embeddings from database
    2. Compare input embedding with each stored embedding
    3. Find the closest match (minimum distance)
    4. Return "Unknown" if distance exceeds threshold
    
    Args:
        embedding: Normalized 128-d embedding to identify
        threshold: Maximum distance to accept a match (default from config)
    
    Returns:
        Tuple of (person_name, distance_score)
        - name is "Unknown" if no match within threshold
        - distance is between 0.0 (perfect match) and 1.0 (opposite)
    """
    if threshold is None:
        threshold = config.RECOGNITION_THRESHOLD
    
    try:
        db = load_db()
        
        if not db:
            logger.warning("Database is empty, no registered users")
            return "Unknown", 1.0
        
        best_name = "Unknown"
        best_dist = 1.0  # Maximum possible cosine distance
        matches_checked = 0
        
        # Compare against all registered embeddings
        for person, vectors in db.items():
            for idx, vec in enumerate(vectors):
                try:
                    # Ensure vector is normalized
                    vec = _normalize(np.asarray(vec))
                    
                    # Calculate cosine distance: 1 - dot product of normalized vectors
                    # Educational note: For normalized vectors, dot product equals cosine similarity
                    cosine_sim = float(np.dot(vec, embedding))
                    dist = 1.0 - cosine_sim
                    
                    matches_checked += 1
                    
                    # Track best match
                    if dist < best_dist:
                        best_dist = dist
                        best_name = person
                        logger.debug(f"New best match: {person} (distance: {dist:.4f})")
                        
                except Exception as e:
                    logger.error(f"Error comparing with {person}[{idx}]: {e}")
                    continue
        
        logger.debug(f"Checked {matches_checked} embeddings from {len(db)} users")
        logger.debug(f"Best match: {best_name} (distance: {best_dist:.4f}, threshold: {threshold})")
        
        # Apply threshold to filter out weak matches
        if best_dist > threshold:
            logger.info(f"No match within threshold. Best was {best_name} at {best_dist:.4f}")
            return "Unknown", best_dist
        
        logger.info(f"Identified as {best_name} with confidence {1.0 - best_dist:.4f}")
        return best_name, best_dist
        
    except Exception as e:
        logger.error(f"Identification error: {e}", exc_info=True)
        return "Unknown", 1.0
