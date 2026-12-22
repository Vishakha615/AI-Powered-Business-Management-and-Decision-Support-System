
import pandas as pd
import joblib
from pathlib import Path

# Find the main project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load the existing trained model
MODEL_PATH = PROJECT_ROOT / "models" / "revenue_model.pkl"

revenue_model = joblib.load(MODEL_PATH)


# Revenue Prediction Function
def predict_revenue(date):

    date = pd.to_datetime(date)

    input_data = pd.DataFrame([{
        "Year": date.year,
        "Month": date.month,
        "Day": date.day,
        "DayOfWeek": date.dayofweek
    }])

    prediction = revenue_model.predict(input_data)[0]

    return round(float(prediction), 2)
