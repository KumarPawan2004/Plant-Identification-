import json

from pathlib import Path
from .connection import get_connection


DATA_PATH = Path(__file__).resolve().parent / "plant_data.json"


def populate_plants():

    with open(DATA_PATH, "r", encoding="utf-8") as file:
        plants = json.load(file)

    updated_count = 0

    with get_connection() as connection:

        with connection.cursor() as cursor:

            for plant in plants:

                cursor.execute("""
                    UPDATE public.plants
                    SET
                        common_name = %(common_name)s,
                        scientific_name = %(scientific_name)s,
                        family = %(family)s,
                        description = %(description)s,
                        medicinal_uses = %(medicinal_uses)s,
                        traditional_uses = %(traditional_uses)s,
                        plant_parts_used = %(plant_parts_used)s,
                        habitat = %(habitat)s,
                        precautions = %(precautions)s,
                        toxicity = %(toxicity)s,
                        reference_url = %(reference_url)s,
                        updated_at = CURRENT_TIMESTAMP

                    WHERE class_name = %(class_name)s
                """, plant)

                if cursor.rowcount == 1:

                    updated_count += 1

                    print(
                        f"Updated: {plant['class_name']}"
                    )

                else:

                    print(
                        f"Class not found: {plant['class_name']}"
                    )

        connection.commit()

    print("=" * 45)
    print("PLANT INFORMATION POPULATION COMPLETE")
    print("=" * 45)
    print("Total records processed:", len(plants))
    print("Successfully updated:", updated_count)


if __name__ == "__main__":
    populate_plants()