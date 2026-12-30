"""Lightweight pretrained non-plant / logo / object gate using MobileNetV2 (ImageNet).

Purpose:
- Screens uploaded images BEFORE displaying Model 4 V4's closed-set 90-class prediction.
- Rejects clearly non-plant inputs (logos, text/documents, websites, clothing, people,
  vehicles, electronics, furniture, animals, packaged products) that softmax CNNs
  otherwise misclassify with high confidence.
- Keeps Model 4 V4 (best_cnn_optimized_v4.keras) completely untouched as the plant classifier.
- Fails open (allows prediction) if MobileNetV2 weights are unavailable offline or disabled
  via ENABLE_NON_PLANT_GATE=false.
"""

import logging
import os

import numpy as np
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)


# ImageNet label substrings that strongly indicate plant/flora/organic/produce/garden content
PLANT_LIKE_KEYWORDS = {
    "plant", "leaf", "leaves", "flower", "blossom", "daisy", "rose", "orchid",
    "sunflower", "tulip", "lily", "lotus", "poppy", "hibiscus", "iris", "fern",
    "moss", "grass", "weed", "vine", "ivy", "bush", "shrub", "tree", "palm",
    "pine", "oak", "maple", "bamboo", "cactus", "succulent", "aloe", "herb",
    "mint", "basil", "pot", "flowerpot", "planter", "vase", "greenhouse",
    "garden", "forest", "jungle", "meadow", "orchard", "hay", "straw", "corn",
    "ear", "wheat", "barley", "rice", "seed", "pod", "bean", "pea", "pepper",
    "chili", "chilli", "tomato", "potato", "onion", "garlic", "ginger", "carrot",
    "radish", "turnip", "cabbage", "broccoli", "cauliflower", "cucumber",
    "zucchini", "squash", "pumpkin", "gourd", "eggplant", "artichoke", "cardoon",
    "lettuce", "spinach", "celery", "asparagus", "apple", "pear", "peach",
    "plum", "cherry", "grape", "berry", "strawberry", "raspberry", "blueberry",
    "blackberry", "lemon", "lime", "orange", "citrus", "mango", "banana",
    "pineapple", "papaya", "guava", "fig", "pomegranate", "avocado", "coconut",
    "nut", "acorn", "buckeye", "hip", "mushroom", "fungus", "agaric", "bolete",
    "rapeseed", "lady_slipper", "head_cabbage", "bell_pepper", "custard_apple",
    "jackfruit", "fig", "olive", "melon", "cantaloupe", "watermelon",
}

# ImageNet labels/substrings strongly associated with logos, graphics, documents,
# web pages, clothing, electronics, vehicles, furniture, household goods, and animals
NON_PLANT_KEYWORDS = {
    # Logos, graphics, text, UI, print, packaging
    "web_site", "website", "comic_book", "book_jacket", "dust_cover", "menu",
    "crossword", "puzzle", "scoreboard", "street_sign", "traffic_light",
    "envelope", "letter_opener", "packet", "carton", "binder", "notebook",
    "magazine", "newspaper", "banner", "flag", "shield", "badge", "plate",
    "scoreboard", "clock", "analog_clock", "digital_clock", "stopwatch",
    "calendar", "stamp", "card", "cash_machine", "slot", "screen", "monitor",
    "television", "laptop", "computer", "keyboard", "mouse", "printer",
    "projector", "remote_control", "cellular_telephone", "cellphone", "ipod",
    "speaker", "microphone", "camera", "lens", "radio", "tape_player",
    "pill_bottle", "lotion", "sunscreen", "hair_spray", "soap_dispenser",
    "perfume", "lipstick", "band_aid", "plastic_bag", "shopping_bag",
    "water_bottle", "wine_bottle", "beer_bottle", "pop_bottle", "coffee_mug",
    "cup", "teapot", "pitcher", "wineglass", "goblet", "bowl", "tray",
    # People & apparel
    "suit", "trench_coat", "lab_coat", "fur_coat", "academic_gown", "vestment",
    "jersey", "sweatshirt", "cardigan", "polo", "shirt", "blouse", "dress",
    "skirt", "jean", "pajama", "swimsuit", "bikini", "tie", "bow_tie",
    "neck_brace", "wig", "sunglass", "goggles", "mask", "helmet", "hat",
    "cap", "sombrero", "cowboy_hat", "shoe", "sneaker", "boot", "sandal",
    "sock", "loafer", "glove", "mitten", "purse", "wallet", "backpack",
    "handbag", "umbrella", "watch", "necklace", "ring", "bracelet",
    "groom", "bride", "scuba_diver", "baseball_player", "football",
    # Vehicles & buildings
    "car", "cab", "taxi", "ambulance", "police_van", "minivan", "jeep",
    "limousine", "convertible", "sports_car", "wagon", "pickup", "truck",
    "bus", "trolley", "train", "locomotive", "bicycle", "motorcycle",
    "moped", "scooter", "airplane", "airliner", "jet", "helicopter", "boat",
    "ship", "yacht", "canoe", "building", "church", "mosque", "palace",
    "castle", "bridge", "tower", "skyscraper", "barn", "bakery", "barbershop",
    "cinema", "library", "restaurant", "storefront", "home_theater",
    # Furniture & indoor items
    "chair", "armchair", "rocking_chair", "folding_chair", "sofa", "couch",
    "studio_couch", "bench", "desk", "table", "bed", "wardrobe", "bookcase",
    "lamp", "lampshade", "chandelier", "curtain", "pillow", "quilt", "carpet",
    "rug", "door", "window", "mirror", "bathtub", "toilet", "sink", "stove",
    "oven", "microwave", "refrigerator", "dishwasher", "toaster", "blender",
    "washer", "vacuum", "iron", "fan", "heater", "safe", "toolbox", "hammer",
    "screwdriver", "wrench", "scissors", "pen", "pencil", "brush", "broom",
    "guitar", "piano", "violin", "drum", "trumpet", "flute", "accordion",
    "ball", "racket", "dumbbell", "barbell", "skateboard", "surfboard",
    "doll", "teddy", "toy", "balloon", "candle",
    # Animals (avoid overly generic substrings that hit plant pests/names)
    "dog", "terrier", "retriever", "spaniel", "poodle", "beagle", "boxer",
    "bulldog", "husky", "chihuahua", "pug", "corgi", "shepherd", "mastiff",
    "cat", "tabby", "persian", "siamese", "lynx", "lion", "tiger", "leopard",
    "cheetah", "jaguar", "bear", "wolf", "fox", "deer", "elk", "zebra",
    "giraffe", "elephant", "rhino", "hippo", "horse", "cow", "ox", "bull",
    "sheep", "goat", "pig", "hog", "monkey", "gorilla", "chimpanzee",
    "orangutan", "baboon", "lemur", "koala", "kangaroo", "panda", "squirrel",
    "rabbit", "hare", "mouse", "rat", "hamster", "bird", "eagle", "hawk",
    "owl", "parrot", "macaw", "penguin", "flamingo", "duck", "goose", "swan",
    "rooster", "hen", "peacock", "shark", "whale", "dolphin", "goldfish",
    "salmon", "turtle", "tortoise", "crocodile", "alligator", "lizard",
    "iguana", "cobra", "python",
}


def _matches_any(label_lower: str, keywords: set[str]) -> bool:
    tokens = set(label_lower.split("_"))
    for kw in keywords:
        if kw in tokens or (len(kw) >= 5 and kw in label_lower):
            return True
    return False


class NonPlantGate:
    """Runs MobileNetV2 (ImageNet) to flag clearly non-plant uploads."""

    def __init__(self):
        self.enabled = os.getenv("ENABLE_NON_PLANT_GATE", "true").strip().lower() in (
            "1", "true", "yes", "on"
        )
        self.reject_threshold = float(os.getenv("NON_PLANT_GATE_THRESHOLD", "0.25"))
        self.plant_override_threshold = float(os.getenv("NON_PLANT_PLANT_OVERRIDE", "0.12"))
        self.model = None
        self.preprocess_input = None
        self.decode_predictions = None
        self.status = "disabled"

        if not self.enabled:
            logger.info("NonPlantGate disabled via ENABLE_NON_PLANT_GATE")
            return

        try:
            from tensorflow.keras.applications import MobileNetV2
            from tensorflow.keras.applications.mobilenet_v2 import (
                decode_predictions,
                preprocess_input,
            )

            self.model = MobileNetV2(weights="imagenet")
            self.preprocess_input = preprocess_input
            self.decode_predictions = decode_predictions
            self.status = "active"
            logger.info("NonPlantGate (MobileNetV2 ImageNet) loaded successfully.")
        except Exception as exc:
            self.enabled = False
            self.status = f"unavailable ({type(exc).__name__})"
            logger.warning(
                "NonPlantGate failed to initialize (%s); continuing without non-plant gate.",
                exc,
            )

    def _compute_white_graphic_signal(self, rgb_image: Image.Image) -> float:
        """Estimate probability that an image is a flat logo/graphic/text on white canvas."""
        small = rgb_image.resize((128, 128), Image.Resampling.BILINEAR)
        arr = np.asarray(small, dtype=np.float32)

        # Ratio of near-pure-white background pixels
        near_white = float(np.mean(np.all(arr >= 242, axis=-1)))
        # Ratio of edge/border pixels that are pure white
        border = np.concatenate([
            arr[0, :, :], arr[-1, :, :], arr[:, 0, :], arr[:, -1, :]
        ], axis=0)
        border_white = float(np.mean(np.all(border >= 242, axis=-1)))

        if near_white >= 0.45 and border_white >= 0.85:
            return min(1.0, (near_white - 0.35) * 1.6)
        return 0.0

    def check(self, image_path) -> dict:
        if not self.enabled or self.model is None:
            return {
                "is_plant_candidate": True,
                "rejection_reason": None,
                "gate_score": None,
                "top_imagenet_label": None,
                "top_imagenet_score": None,
                "non_plant_score": None,
                "plant_like_score": None,
                "gate_enabled": False,
                "gate_status": self.status,
            }

        with Image.open(image_path) as img:
            rgb = ImageOps.exif_transpose(img).convert("RGB")
            graphic_signal = self._compute_white_graphic_signal(rgb)
            resized = rgb.resize((224, 224), Image.Resampling.BILINEAR)
            batch = np.expand_dims(np.asarray(resized, dtype=np.float32), axis=0)

        preprocessed = self.preprocess_input(batch)
        preds = self.model.predict(preprocessed, verbose=0)
        top_preds = self.decode_predictions(preds, top=10)[0]

        plant_like_score = 0.0
        non_plant_score = 0.0
        for _, label, prob in top_preds:
            lbl = label.lower()
            p = float(prob)
            if _matches_any(lbl, PLANT_LIKE_KEYWORDS):
                plant_like_score += p
            elif _matches_any(lbl, NON_PLANT_KEYWORDS):
                non_plant_score += p

        top_label = top_preds[0][1].lower()
        top_prob = float(top_preds[0][2])
        top_is_non_plant = _matches_any(top_label, NON_PLANT_KEYWORDS)
        top_is_plant = _matches_any(top_label, PLANT_LIKE_KEYWORDS)

        # Reject if strongly non-plant OR flat white logo/graphic without strong plant evidence
        reject_by_imagenet = (
            (top_is_non_plant and top_prob >= self.reject_threshold and plant_like_score < self.plant_override_threshold)
            or (non_plant_score >= 0.45 and plant_like_score < 0.08)
        )
        reject_by_logo_graphic = (
            graphic_signal >= 0.20
            and not top_is_plant
            and plant_like_score < 0.15
            and (non_plant_score >= 0.12 or top_is_non_plant)
        )

        is_plant_candidate = not (reject_by_imagenet or reject_by_logo_graphic)

        # Score in [0, 1] where lower = more likely non-plant
        gate_score = round(max(0.0, min(1.0, 1.0 - non_plant_score + plant_like_score)), 4)

        return {
            "is_plant_candidate": is_plant_candidate,
            "rejection_reason": None if is_plant_candidate else "non_plant_or_unrelated",
            "gate_score": gate_score,
            "top_imagenet_label": top_label,
            "top_imagenet_score": round(top_prob, 4),
            "non_plant_score": round(non_plant_score, 4),
            "plant_like_score": round(plant_like_score, 4),
            "graphic_signal": round(graphic_signal, 4),
            "gate_enabled": True,
            "gate_status": self.status,
        }
