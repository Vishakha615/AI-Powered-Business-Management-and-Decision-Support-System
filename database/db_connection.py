
import os
import streamlit as st
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
import certifi

load_dotenv()

def get_connection():

    ca_path = os.getenv("TIDB_SSL_CA")

    # Check certificate file
    if not ca_path or not os.path.isfile(ca_path):
        print("CA certificate not found!")
        print("Check the TIDB_SSL_CA path in your .env file.")
        return None

    try:
        connection = mysql.connector.connect(
            host=os.getenv("TIDB_HOST"),
            port=int(os.getenv("TIDB_PORT", 4000)),
            user=os.getenv("TIDB_USER"),
            password=os.getenv("TIDB_PASSWORD"),
            database=os.getenv("TIDB_DATABASE"),

            ssl_ca=ca_path,
            ssl_verify_cert=True,
            ssl_verify_identity=True
        )

        print("TiDB connected successfully!")
        return connection

    except mysql.connector.Error as error:
        print("Connection failed:", error)
        return None
