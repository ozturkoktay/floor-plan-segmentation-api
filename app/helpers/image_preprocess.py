import cv2
import numpy as np

def preprocess_image(image, target_size=(640, 640)):
    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    
    height, width = image.shape[:2]
    if height < 1080 or width < 1080:
        scale_factor = max(1080 / height, 1080 / width)
        image = cv2.resize(image, None, fx=scale_factor, fy=scale_factor, interpolation=cv2.INTER_CUBIC)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    sharpened = cv2.addWeighted(gray, 1.5, blurred, -0.5, 0)

    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(sharpened)

    processed_image = cv2.resize(enhanced, target_size, interpolation=cv2.INTER_AREA)
    return processed_image.astype(np.float32) / 255.0