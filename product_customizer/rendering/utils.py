import cv2
import numpy as np


def safe_imread(image_path, flags=cv2.IMREAD_UNCHANGED):
    image = cv2.imread(image_path, flags)
    if image is None:
        return None
    return image


def ensure_rgba(image):
    if image is None:
        return None

    if len(image.shape) == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2BGRA)

    if image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)

    if image.shape[2] == 4:
        return image

    raise ValueError("Unsupported image format")


def estimate_print_area_corners(gray_image, bbox):
    px, py, pw, ph = bbox
    cropped = gray_image[py:py + ph, px:px + pw]
    if cropped.size == 0:
        return np.array([
            [px, py],
            [px + pw, py],
            [px + pw, py + ph],
            [px, py + ph],
        ], dtype=np.float32)

    edges = cv2.Canny(cropped, threshold1=50, threshold2=150, apertureSize=3)
    lines = cv2.HoughLinesP(
        edges,
        rho=1,
        theta=np.pi / 180,
        threshold=max(20, int(min(pw, ph) * 0.15)),
        minLineLength=int(min(pw, ph) * 0.3),
        maxLineGap=20,
    )

    dx = 0
    dy = 0
    if lines is not None:
        angles = []
        for x1, y1, x2, y2 in lines[:, 0]:
            angles.append(np.arctan2((y2 - y1), (x2 - x1)))

        if angles:
            angle = float(np.median(angles))
            dx = int(np.clip(np.cos(angle) * pw * 0.14, -pw * 0.12, pw * 0.12))
            dy = int(np.clip(np.sin(angle) * ph * 0.10, -ph * 0.10, ph * 0.10))

    top_left = np.array([px + dx, py + dy], dtype=np.float32)
    top_right = np.array([px + pw - dx, py + int(dy * 0.5)], dtype=np.float32)
    bottom_right = np.array([px + pw - int(dx * 0.4), py + ph - dy], dtype=np.float32)
    bottom_left = np.array([px + int(dx * 0.2), py + ph + int(dy * 0.2)], dtype=np.float32)

    return np.vstack([top_left, top_right, bottom_right, bottom_left])


def build_displacement_map(gray_image, strength=16):
    blurred = cv2.GaussianBlur(gray_image, (7, 7), 0)
    lap = cv2.Laplacian(blurred, cv2.CV_32F, ksize=5)
    sobel_x = cv2.Sobel(blurred, cv2.CV_32F, 1, 0, ksize=3)
    sobel_y = cv2.Sobel(blurred, cv2.CV_32F, 0, 1, ksize=3)

    contrast = cv2.normalize(np.abs(lap), None, 0.0, 1.0, cv2.NORM_MINMAX)
    dx = cv2.normalize(sobel_x, None, -strength, strength, cv2.NORM_MINMAX)
    dy = cv2.normalize(sobel_y, None, -strength, strength, cv2.NORM_MINMAX)

    dx = dx * contrast
    dy = dy * contrast

    return {
        "dx": dx,
        "dy": dy,
    }
