import numpy as np
import cv2


def _sharpness(image: np.ndarray) -> float:
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def _brightness(image: np.ndarray) -> float:
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    return float(np.mean(gray))


def check_liveness(sequence: list[dict]) -> bool:
    if len(sequence) < 5:
        return False

    sharpness_vals = [_sharpness(item["face"]) for item in sequence]
    brightness_vals = [_brightness(item["face"]) for item in sequence]

    if np.mean(sharpness_vals) < 35:
        return False
    if np.mean(brightness_vals) < 45:
        return False

    centers = []
    for item in sequence:
        x, y, w, h = item["box"]
        centers.append((x + w / 2.0, y + h / 2.0))

    motion = 0.0
    for i in range(1, len(centers)):
        dx = centers[i][0] - centers[i - 1][0]
        dy = centers[i][1] - centers[i - 1][1]
        motion += (dx * dx + dy * dy) ** 0.5

    motion_per_frame = motion / max(1, (len(centers) - 1))
    if motion_per_frame < 1.5:
        return False

    return True
