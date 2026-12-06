
import pandas as pd

from ml.model_loader import load_model


def predict_sales(
    product_id,
    category,
    date,
    quantity,
    unit_price
):

    # Load trained Sales model
    model = load_model("sales_model.pkl")

    # Convert date
    date = pd.to_datetime(date)

    # Calculate additional features
    quantity_unit_price = quantity * unit_price

    # Prepare input in the same feature order
    input_data = pd.DataFrame([{
        "Product_ID": str(product_id),
        "Category": str(category),
        "Year": date.year,
        "Month": date.month,
        "Day": date.day,
        "DayOfWeek": date.dayofweek,
        "Quantity": quantity,
        "Unit_Price": unit_price,
        "Quantity_UnitPrice": quantity_unit_price
    }])

    # Generate prediction
    prediction = model.predict(input_data)

    return float(prediction[0])
