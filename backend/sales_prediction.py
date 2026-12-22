
import pandas as pd
import joblib
from pathlib import Path

# Find the main project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load the existing trained model
MODEL_PATH = PROJECT_ROOT / "models" / "sales_model.pkl"

sales_model = joblib.load(MODEL_PATH)


# Sales Prediction Function
def predict_sales(product_id, category, date, quantity, unit_price):

    # Convert date
    date = pd.to_datetime(date)

    # Prepare input features exactly as used during model training
    input_data = pd.DataFrame([{
        "Product_ID": str(product_id),
        "Category": str(category),
        "Year": date.year,
        "Month": date.month,
        "Day": date.day,
        "DayOfWeek": date.dayofweek,
        "Quantity": int(quantity),
        "Unit_Price": float(unit_price),
        "Quantity_UnitPrice": quantity * unit_price
    }])

    # Generate prediction
    prediction = sales_model.predict(input_data)[0]

    return round(float(prediction), 2)
