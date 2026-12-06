
from database.db_connection import get_connection
import pandas as pd


def fetch_data(query):
    connection = get_connection()

    if connection is None:
        return pd.DataFrame()

    try:
        df = pd.read_sql(query, connection)
        return df

    except Exception as error:
        print("Database error:", error)
        return pd.DataFrame()

    finally:
        connection.close()


def get_table_data(table_name):
    allowed_tables = [
        "demand",
        "employees",
        "expenses",
        "inventory",
        "products",
        "revenue",
        "sales",
        "suppliers",
        "users"
    ]

    if table_name not in allowed_tables:
        raise ValueError("Invalid table name")

    return fetch_data(f"SELECT * FROM `{table_name}`")
