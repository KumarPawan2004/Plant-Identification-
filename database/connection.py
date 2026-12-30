import os
import psycopg

from pathlib import Path
from dotenv import load_dotenv
from psycopg.rows import dict_row


PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")


def get_connection():

    connection = psycopg.connect(

        host=os.getenv("DB_HOST"),

        port=os.getenv("DB_PORT", "5432"),

        dbname=os.getenv("DB_NAME"),

        user=os.getenv("DB_USER"),

        password=os.getenv("DB_PASSWORD"),

        sslmode=os.getenv("DB_SSLMODE", "require"),

        connect_timeout=10,

        row_factory=dict_row
    )

    return connection