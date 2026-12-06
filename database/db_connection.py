
import os
from pathlib import Path

import mysql.connector
import streamlit as st
from dotenv import load_dotenv


# --------------------------------------------------
# PROJECT PATH
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load local .env file
load_dotenv(PROJECT_ROOT / ".env")


# --------------------------------------------------
# GET CONFIGURATION
# Supports local .env and Streamlit Cloud Secrets
# --------------------------------------------------

def get_config(key, default=None):

    value = os.getenv(key)

    if value:
        return value

    try:
        value = st.secrets.get(key, default)
        return value
    except Exception:
        return default


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection():

    # Read database credentials
    host = get_config("TIDB_HOST")
    port = get_config("TIDB_PORT", "4000")
    user = get_config("TIDB_USER")
    password = get_config("TIDB_PASSWORD")
    database = get_config("TIDB_DATABASE")
    ca_path = get_config("TIDB_SSL_CA")

    # Check required credentials
    required = {
        "TIDB_HOST": host,
        "TIDB_USER": user,
        "TIDB_PASSWORD": password,
        "TIDB_DATABASE": database,
        "TIDB_SSL_CA": ca_path
    }

    missing = [
        key for key, value in required.items()
        if not value
    ]

    if missing:
        raise ValueError(
            "Missing database configuration: "
            + ", ".join(missing)
        )

    # Resolve CA certificate path
    ca_file = Path(ca_path)

    if not ca_file.is_absolute():
        ca_file = PROJECT_ROOT / ca_file

    if not ca_file.is_file():
        raise FileNotFoundError(
            f"TiDB CA certificate not found: {ca_file}"
        )

    try:

        connection = mysql.connector.connect(
            host=host,
            port=int(port),
            user=user,
            password=password,
            database=database,
            ssl_ca=str(ca_file),
            ssl_verify_cert=True,
            ssl_verify_identity=True,
            connection_timeout=15
        )

        if connection.is_connected():
            print("TiDB connected successfully!")

        return connection

    except mysql.connector.Error as error:

        print("TiDB connection failed:", error)

        # Pass the actual error to the calling function
        raise
