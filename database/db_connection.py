import os
from pathlib import Path
import mysql.connector
from dotenv import load_dotenv

# Find the main project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load .env from the main project folder
load_dotenv(PROJECT_ROOT / ".env")


def get_connection():

    ca_path = os.getenv("TIDB_SSL_CA")

    if not ca_path:
        raise ValueError("TIDB_SSL_CA is missing in .env")

    ca_file = Path(ca_path)

    if not ca_file.is_absolute():
        ca_file = PROJECT_ROOT / ca_file

    if not ca_file.is_file():
        raise FileNotFoundError(
            f"CA certificate not found: {ca_file}"
        )

    try:
        connection = mysql.connector.connect(
            host=os.getenv("TIDB_HOST"),
            port=int(os.getenv("TIDB_PORT", "4000")),
            user=os.getenv("TIDB_USER"),
            password=os.getenv("TIDB_PASSWORD"),
            database=os.getenv("TIDB_DATABASE"),
            ssl_ca=str(ca_file),
            ssl_verify_cert=True,
            ssl_verify_identity=True
        )

        print("TiDB connected successfully!")
        return connection

    except mysql.connector.Error as error:
        print("Connection failed:", error)
        return None
