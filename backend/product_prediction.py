
import pandas as pd
import joblib
from pathlib import Path

# Find the main project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load the existing trained model
MODEL_PATH = PROJECT_ROOT / "models" / "product_model.pkl"

product_model = joblib.load(MODEL_PATH)


# Product Selling Price Prediction Function
def predict_product_price(
    product_name,
    category,
    cost_price,
    supplier_id,
    reorder_level
):

    input_data = pd.DataFrame([{
        "Product_Name": str(product_name),
        "Category": str(category),
        "Cost_Price": float(cost_price),
        "Supplier_ID": str(supplier_id),
        "Reorder_Level": int(reorder_level)
    }])

    prediction = product_model.predict(input_data)[0]

    return round(float(prediction), 2)
