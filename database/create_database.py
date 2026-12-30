from .connection import get_connection


def create_tables():

    with get_connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS public.plants (

                    id BIGINT GENERATED ALWAYS AS IDENTITY
                        PRIMARY KEY,

                    class_name VARCHAR(100)
                        NOT NULL UNIQUE,

                    common_name VARCHAR(150),

                    scientific_name VARCHAR(200),

                    family VARCHAR(100),

                    description TEXT,

                    medicinal_uses TEXT,

                    traditional_uses TEXT,

                    plant_parts_used TEXT,

                    habitat TEXT,

                    precautions TEXT,

                    toxicity TEXT,

                    reference_url TEXT,

                    image_url TEXT,

                    created_at TIMESTAMPTZ
                        DEFAULT CURRENT_TIMESTAMP,

                    updated_at TIMESTAMPTZ
                        DEFAULT CURRENT_TIMESTAMP
                )
            """)

            cursor.execute("""
                ALTER TABLE public.plants
                ENABLE ROW LEVEL SECURITY
            """)

        connection.commit()

    print("Plants table created successfully!")


if __name__ == "__main__":

    create_tables()