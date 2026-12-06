
import joblib
import streamlit as st
from pathlib import Path

# Main project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Model folder
MODEL_DIR = PROJECT_ROOT / "models"


@st.cache_resource
def load_model(model_name):

    model_path = MODEL_DIR / model_name

    if not model_path.exists():
        raise FileNotFoundError(
            f"Model not found: {model_path}"
        )

    model = joblib.load(model_path)

    return model
