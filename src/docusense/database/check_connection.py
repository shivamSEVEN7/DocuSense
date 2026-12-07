from docusense.database.connection import get_connection


def check_connection():

    try:
        with get_connection() as conn:

            with conn.cursor() as cur:

                cur.execute("SELECT version()")
                print(cur.fetchone()[0])

                cur.execute("""
                    SELECT extname
                    FROM pg_extension
                    WHERE extname = 'vector'
                """)

                print("pgvector:", cur.fetchone())

        print("Database connected successfully!")

    except Exception as e:
        print("Connection failed:", e)


if __name__ == "__main__":
    check_connection()