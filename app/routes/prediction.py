import io
import tempfile
import logging

from pathlib import Path
from PIL import Image, ImageOps

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Request
)

from app.schemas import PredictionResponse


router = APIRouter(tags=["Prediction"])

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PIXELS = 20_000_000

ALLOWED_FORMATS = {"JPEG", "PNG"}


@router.post(
    "/predict",
    response_model=PredictionResponse
)
def predict_plant(
    request: Request,
    file: UploadFile = File(...)
):

    temp_path = None

    try:

        content = file.file.read(MAX_FILE_SIZE + 1)

        if not content:

            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )

        if len(content) > MAX_FILE_SIZE:

            raise HTTPException(
                status_code=413,
                detail="Maximum file size is 10 MB"
            )

        # Validate actual image content
        try:

            with Image.open(io.BytesIO(content)) as img:

                if img.format not in ALLOWED_FORMATS:

                    raise ValueError("Unsupported format")

                if img.width <= 0 or img.height <= 0:

                    raise ValueError("Invalid image dimensions")

                if img.width * img.height > MAX_PIXELS:

                    raise ValueError("Image dimensions too large")

                img = ImageOps.exif_transpose(img)
                image = img.convert("RGB")

        except Exception:

            raise HTTPException(
                status_code=400,
                detail="Invalid or unsupported image"
            )

        plant_service = getattr(request.app.state, "plant_service", None)

        if plant_service is None:

            raise HTTPException(
                status_code=503,
                detail="Model service unavailable"
            )

        # Save temporary image
        with tempfile.NamedTemporaryFile(
            suffix=".png",
            delete=False
        ) as temp_file:

            temp_path = Path(temp_file.name)

        image.save(temp_path, format="PNG")

        # Run CNN and retrieve plant information (top_k comes from confidence_config_v4.json)
        result = plant_service.identify_plant(
            temp_path,
            top_k=plant_service.predictor.top_k
        )

        total_classes = result.get("total_classes") or len(plant_service.predictor.class_names)
        confidence_level = result.get("confidence_level", "high")

        if not result.get("is_supported_plant", True):
            if result.get("rejection_reason") == "non_plant_or_unrelated":
                result["warning"] = (
                    "Out-of-distribution alert: This image does not resemble a supported plant "
                    f"leaf. Please upload a clear leaf photograph of one of the {total_classes} supported classes."
                )
            else:
                result["warning"] = (
                    "Low certainty / unsupported species alert: The image does not match any of "
                    f"the {total_classes} supported plant classes with sufficient confidence. Do not "
                    "use this prediction medicinally or for consumption."
                )
        elif confidence_level == "low":
            result["warning"] = (
                "Low confidence prediction: The image may be unclear, poorly lit, non-plant, "
                f"or outside the {total_classes} supported plant classes. Botanical details are "
                "withheld — inspect the top-3 candidates or upload a clearer photo. Do not consume "
                "or use a plant medicinally based on this result."
            )
        elif confidence_level == "medium":
            result["warning"] = (
                "Moderate confidence prediction: Visual features may overlap with similar species. "
                "Review the top-3 candidate predictions and verify with a clearer leaf photo. "
                "Do not consume or use a plant medicinally based solely on this prediction."
            )
        else:
            result["warning"] = (
                "AI-based plant identification may be incorrect. Confidence is a model score, "
                "not a guarantee of accuracy. Do not consume or use a plant medicinally based "
                "solely on this prediction. Consult a qualified expert."
            )

        return result

    except HTTPException:

        raise

    except Exception:

        logger.exception("Plant prediction failed")

        raise HTTPException(
            status_code=500,
            detail="Plant prediction failed"
        )

    finally:

        file.file.close()

        if temp_path is not None:

            temp_path.unlink(missing_ok=True)