import json
import tempfile
import numpy as np
import tensorflow as tf

from pathlib import Path
from PIL import Image, ImageOps
from tensorflow import keras
from utils.predictor import PlantPredictor
from utils.preprocessing import preprocess_image


ROOT = Path(__file__).resolve().parent

IMG_PATH = ROOT / "test_images_v2" / "ekka.jpg"

MODEL_PATH = ROOT / "model" / "best_cnn_optimized_v2.keras"

CLASS_PATH = ROOT / "model" / "class_names_v2.json"

assert IMG_PATH.exists(), f"Image not found: {IMG_PATH}"


# Load model and class mapping

with open(CLASS_PATH, "r", encoding="utf-8") as f:
    classes = json.load(f)

model = keras.models.load_model(
    MODEL_PATH,
    compile=False
)

print("=" * 60)
print("MODEL INFORMATION")
print("=" * 60)

print("Model:", MODEL_PATH.name)
print("Input:", model.input_shape)
print("Output:", model.output_shape)
print("Classes:", len(classes))


# 1. Notebook preprocessing

raw = tf.io.read_file(str(IMG_PATH))

img_nb = tf.io.decode_image(
    raw,
    channels=3,
    expand_animations=False
)

img_nb = tf.image.resize_with_pad(
    img_nb,
    128,
    128,
    antialias=True
)

img_nb = tf.expand_dims(img_nb, axis=0)

p_nb = model.predict(img_nb, verbose=0)[0]

print("\nDIRECT MODEL PREDICTION")
print("-" * 60)

for idx in np.argsort(p_nb)[::-1][:5]:
    print(f"{classes[idx]:20s} {p_nb[idx]*100:.2f}%")


# 2. Backend prediction

with tempfile.TemporaryDirectory() as temp_dir:

    tmp = Path(temp_dir) / "test.png"

    with Image.open(IMG_PATH) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.save(tmp, format="PNG")

    predictor = PlantPredictor()

    img_api = preprocess_image(
        tmp,
        img_size=predictor.img_size
    )

    result = predictor.predict(tmp, top_k=5)

    print("\nBACKEND PREDICTION")
    print("-" * 60)

    print("Loaded model:", predictor.model_path.name)
    print("Model version:", predictor.model_version)
    print("Class count:", predictor.num_classes)

    for item in result["top_predictions"]:

        print(
            f"{item['plant_name']:20s} "
            f"{item['confidence']:.2f}%"
        )

    print("\nPREPROCESSING COMPARISON")
    print("-" * 60)

    print("Notebook shape:", img_nb.shape)
    print("Backend shape:", img_api.shape)

    print("Notebook dtype:", img_nb.dtype)
    print("Backend dtype:", img_api.dtype)

    print(
        "Notebook pixel range:",
        float(tf.reduce_min(img_nb)),
        float(tf.reduce_max(img_nb))
    )

    print(
        "Backend pixel range:",
        float(tf.reduce_min(img_api)),
        float(tf.reduce_max(img_api))
    )

    pixel_diff = tf.abs(
        tf.cast(img_nb, tf.float32)
        - tf.cast(img_api, tf.float32)
    )

    print("Maximum pixel difference:",
          float(tf.reduce_max(pixel_diff)))

    print("Mean pixel difference:",
          float(tf.reduce_mean(pixel_diff)))

    print("Class mapping identical:",
          classes == predictor.class_names)

print("\nDiagnostic test completed!")