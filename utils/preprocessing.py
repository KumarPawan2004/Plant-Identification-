import numpy as np
import tensorflow as tf
from PIL import Image, ImageOps

IMG_SIZE = (160, 160)
IMG_SIZE_V2 = (224, 224)


def preprocess_image(image_path, img_size=IMG_SIZE):
    """Preprocess an image for Model 4 V4 Enhanced CNN inference.

    - Decodes image as RGB (3 channels).
    - Resizes with aspect-ratio-preserving padding and antialiasing to 160x160.
    - Converts to float32 keeping pixel values in [0, 255]
      (the model contains an internal Rescaling layer).
    - Adds the batch dimension (1, H, W, 3).
    """
    # Read image bytes
    image = tf.io.read_file(str(image_path))

    # Decode image into RGB
    image = tf.io.decode_image(
        image,
        channels=3,
        expand_animations=False
    )

    # Ensure float32 in [0, 255] without normalizing twice
    image = tf.cast(image, tf.float32)

    # Resize while preserving aspect ratio
    image = tf.image.resize_with_pad(
        image,
        img_size[0],
        img_size[1],
        antialias=True
    )

    # Add batch dimension
    image = tf.expand_dims(image, axis=0)

    return image


def load_exif_rgb_resized(image_path, img_size=IMG_SIZE_V2):
    """Load an image with EXIF orientation normalization, RGB conversion, and aspect-preserving resize."""
    with Image.open(image_path) as img:
        rgb = ImageOps.exif_transpose(img).convert("RGB")
        arr = np.asarray(rgb, dtype=np.float32)

    return tf.image.resize_with_pad(
        arr,
        img_size[0],
        img_size[1],
        antialias=True
    )


def preprocess_image_v2(image_path, img_size=IMG_SIZE_V2):
    """Preprocess an image for PlantID v2 EfficientNetB0 inference ([0, 255] float32 batch tensor)."""
    resized = load_exif_rgb_resized(image_path, img_size=img_size)
    return tf.expand_dims(resized, axis=0)


def preprocess_image_v2_multiview(image_path, img_size=IMG_SIZE_V2, center_frac=0.68):
    """Return [full_image, center_crop] 224x224 batch (2, H, W, 3) to handle potted/distant plants."""
    with Image.open(image_path) as img:
        rgb = ImageOps.exif_transpose(img).convert("RGB")
        arr = np.asarray(rgb, dtype=np.float32)

    h, w = arr.shape[:2]
    crop_h = max(1, int(round(h * center_frac)))
    crop_w = max(1, int(round(w * center_frac)))
    y0 = max(0, (h - crop_h) // 2)
    x0 = max(0, (w - crop_w) // 2)
    center_crop = arr[y0 : y0 + crop_h, x0 : x0 + crop_w]

    full_t = tf.image.resize_with_pad(arr, img_size[0], img_size[1], antialias=True)
    center_t = tf.image.resize_with_pad(center_crop, img_size[0], img_size[1], antialias=True)
    return tf.stack([full_t, center_t], axis=0)
