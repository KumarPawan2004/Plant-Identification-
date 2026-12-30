import json

from pathlib import Path
from .connection import get_connection
from .create_database import create_tables


PROJECT_ROOT = Path(__file__).resolve().parent.parent

CLASS_NAMES_PATH = (
    PROJECT_ROOT / "model" / "class_names.json"
)


def seed_plants():

    create_tables()

    with open(CLASS_NAMES_PATH, "r") as file:

        class_names = json.load(file)

    with get_connection() as connection:

        with connection.cursor() as cursor:

            for class_name in class_names:

                cursor.execute("""
                    INSERT INTO public.plants (
                        class_name
                    )
                    VALUES (%s)

                    ON CONFLICT (class_name)
                    DO NOTHING
                """, (class_name,))

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM public.plants
            """)

            result = cursor.fetchone()

        connection.commit()

    print("=" * 45)
    print("DATABASE SEEDING COMPLETED")
    print("=" * 45)

    print("Total plant records:", result["total"])


if __name__ == "__main__":

    seed_plants()