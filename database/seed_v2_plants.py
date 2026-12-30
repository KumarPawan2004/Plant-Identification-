"""Idempotent Supabase PostgreSQL seed script for Model 4 V2 (54 classes).

- Uses model/class_names_v2.json as the single source of truth.
- Preserves all existing plant records (ON CONFLICT (class_name) DO NOTHING).
- Inserts missing classes with NULL botanical/medicinal fields so no unverified
  scientific names, medicinal benefits, or health claims are fabricated.
- Verifies that every class in class_names_v2.json exists in public.plants.
- Never prints database credentials.
"""

import json
import os
from pathlib import Path

from .connection import get_connection
from .create_database import create_tables


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CLASS_NAMES_PATH = PROJECT_ROOT / "model" / "class_names_v2.json"


def _resolve_class_names_path() -> Path:
    raw = os.getenv("PLANT_CLASS_NAMES_PATH", "").strip()
    if not raw:
        return DEFAULT_CLASS_NAMES_PATH
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    return candidate


def seed_v2_plants():
    class_names_path = _resolve_class_names_path()
    if not class_names_path.exists():
        raise FileNotFoundError(f"Class mapping file not found: {class_names_path}")

    with open(class_names_path, "r", encoding="utf-8") as handle:
        class_names = json.load(handle)

    if not isinstance(class_names, list) or not class_names:
        raise ValueError(f"Invalid class names list in {class_names_path}")

    # Ensure table and RLS policy exist (non-destructive)
    create_tables()

    inserted = []
    already_present = []

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT class_name FROM public.plants")
            existing_set = {row["class_name"] for row in cursor.fetchall()}

            for class_name in class_names:
                if class_name in existing_set:
                    already_present.append(class_name)
                    continue

                cursor.execute(
                    """
                    INSERT INTO public.plants (class_name)
                    VALUES (%s)
                    ON CONFLICT (class_name) DO NOTHING
                    RETURNING class_name
                    """,
                    (class_name,),
                )
                row = cursor.fetchone()
                if row:
                    inserted.append(row["class_name"])
                else:
                    already_present.append(class_name)

            cursor.execute("SELECT class_name FROM public.plants ORDER BY class_name")
            final_db_classes = {row["class_name"] for row in cursor.fetchall()}

        connection.commit()

    missing = [name for name in class_names if name not in final_db_classes]

    print("=" * 55)
    print("MODEL 4 V2 DATABASE MIGRATION / SEED SUMMARY")
    print("=" * 55)
    print(f"Source mapping file : {class_names_path.name}")
    print(f"Expected classes    : {len(class_names)}")
    print(f"Already present     : {len(already_present)}")
    print(f"Newly inserted      : {len(inserted)}")
    print(f"Total DB records    : {len(final_db_classes)}")
    if inserted:
        print("Inserted class names:", ", ".join(inserted))
    if missing:
        print("MISSING classes     :", ", ".join(missing))
        raise RuntimeError(f"Verification failed: {len(missing)} class(es) missing in public.plants")
    print("Verification        : ALL classes from mapping exist in public.plants")


if __name__ == "__main__":
    seed_v2_plants()
