from .connection import get_connection


def get_all_plants():

    with get_connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT *
                FROM public.plants
                ORDER BY class_name
            """)

            return cursor.fetchall()


def get_plant_by_class(class_name):

    with get_connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT *
                FROM public.plants
                WHERE class_name = %s
            """, (class_name,))

            return cursor.fetchone()


if __name__ == "__main__":

    plants = get_all_plants()

    print("Total plants:", len(plants))

    for plant in plants:

        print(plant["id"], plant["class_name"])