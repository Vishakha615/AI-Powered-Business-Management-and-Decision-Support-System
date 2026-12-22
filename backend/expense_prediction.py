
import pandas as pd
import joblib
from pathlib import Path

# Find the main project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load the existing trained model
MODEL_PATH = PROJECT_ROOT / "models" / "expense_model.pkl"

expense_model = joblib.load(MODEL_PATH)


# Expense Prediction Function
def predict_expense(category, description, department, payment_mode, date):

    date = pd.to_datetime(date)

    input_data = pd.DataFrame([{
        "Category": str(category),
        "Description": str(description),
        "Department": str(department),
        "Payment_Mode": str(payment_mode),
        "Year": date.year,
        "Month": date.month,
        "Day": date.day,
        "DayOfWeek": date.dayofweek
    }])

    prediction = expense_model.predict(input_data)[0]

    return round(float(prediction), 2)
