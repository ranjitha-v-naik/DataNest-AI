import pandas as pd
import numpy as np
from pathlib import Path


def forecast_sales(file_path, days=7):

    if isinstance(days, bool) or not isinstance(days, int):
        raise ValueError("Forecast days must be an integer.")

    if days < 1 or days > 90:
        raise ValueError("Forecast days must be between 1 and 90.")

    extension = Path(file_path).suffix.lower()

    if extension == ".csv":
        df = pd.read_csv(file_path)
    elif extension == ".xlsx":
        df = pd.read_excel(file_path)
    else:
        raise ValueError("Only CSV and XLSX files are supported.")

    required = ["Date", "Quantity", "UnitPrice"]

    if any(col not in df.columns for col in required):
        raise ValueError("Dataset is missing required columns.")

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")

    df = df.dropna(subset=required)

    if df.empty:
        raise ValueError("No valid sales data available.")

    df["Revenue"] = df["Quantity"] * df["UnitPrice"]

    daily_sales = (
        df.groupby("Date")["Revenue"]
        .sum()
        .sort_index()
        .asfreq("D", fill_value=0)
    )

    if len(daily_sales) < 30:
        raise ValueError("At least 30 days of historical data are required.")

    values = daily_sales.to_numpy(dtype=float)

    recent = values[-7:]
    average = float(np.mean(recent))

    previous = float(np.mean(values[-14:-7]))
    trend = (average - previous) / 7

    predictions = []

    for day in range(1, days + 1):
        prediction = max(0, average + trend * day)
        predictions.append(round(float(prediction), 2))

    future_dates = pd.date_range(
        start=daily_sales.index[-1] + pd.Timedelta(days=1),
        periods=days
    )

    return {
        "forecast_days": days,
        "method": "7-day moving average with linear trend",
        "forecast": [
            {
                "date": date.strftime("%Y-%m-%d"),
                "predicted_revenue": prediction
            }
            for date, prediction in zip(future_dates, predictions)
        ]
    }
