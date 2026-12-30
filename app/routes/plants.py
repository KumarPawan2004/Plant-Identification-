import logging

from fastapi import APIRouter, HTTPException

from database.plant_repository import (
    get_all_plants,
    get_plant_by_class
)


router = APIRouter(
    prefix="/plants",
    tags=["Plants"]
)

logger = logging.getLogger(__name__)


@router.get("/")
def list_plants():

    try:
        plants = get_all_plants()
    except Exception:
        logger.exception("Failed to fetch plant records")
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    return {
        "total": len(plants),
        "plants": plants
    }


@router.get("/{class_name}")
def get_plant(class_name: str):

    try:
        plant = get_plant_by_class(class_name)
    except Exception:
        logger.exception("Failed to fetch plant record")
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    if plant is None:
        raise HTTPException(
            status_code=404,
            detail="Plant not found"
        )

    return plant