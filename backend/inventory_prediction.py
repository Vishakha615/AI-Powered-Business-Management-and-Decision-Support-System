
import pandas as pd
import joblib
from pathlib import Path

# Find the main project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load the existing trained model
MODEL_PATH = PROJECT_ROOT / "models" / "inventory_model.pkl"

inventory_model = joblib.load(MODEL_PATH)


# Inventory Status Prediction Function
def predict_inventory_status(
    stock_quantity,
    reserved_quantity,
    reorder_level,
    product_id,
    warehouse
):

    input_data = pd.DataFrame([{
        "Stock_Quantity": int(stock_quantity),
        "Reserved_Quantity": int(reserved_quantity),
        "Reorder_Level": int(reorder_level),
        "Product_ID": str(product_id),
        "Warehouse": str(warehouse)
    }])

    prediction = inventory_model.predict(input_data)[0]

    return str(prediction)
