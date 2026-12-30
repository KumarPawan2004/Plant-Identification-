from .connection import get_connection


def test_connection():

    try:

        with get_connection() as connection:

            with connection.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        current_database() AS database,
                        current_user AS username,
                        version() AS version
                """)

                result = cursor.fetchone()

                print("=" * 50)
                print("SUPABASE CONNECTION SUCCESSFUL")
                print("=" * 50)

                print("Database:", result["database"])
                print("Username:", result["username"])
                print("Version:", result["version"])

    except Exception as error:

        print("Database connection failed!")
        print("Error:", error)
        raise


if __name__ == "__main__":

    test_connection()