import pandas as pd
import joblib
from pathlib import Path

# Find the main project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load the existing trained model
MODEL_PATH = PROJECT_ROOT / "models" / "demand_model.pkl"

demand_model = joblib.load(MODEL_PATH)


# Demand Prediction Function
def predict_demand(product_id, date):

    date = pd.to_datetime(date)

    input_data = pd.DataFrame([{
        "Product_ID": str(product_id),
        "Year": date.year,
        "Month": date.month,
        "Day": date.day,
        "DayOfWeek": date.dayofweek
    }])

    prediction = demand_model.predict(input_data)[0]

    return round(float(prediction), 2)