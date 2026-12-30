
import pandas as pd
import numpy as np
from pathlib import Path


def detect_anomalies(file_path):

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

    daily = (
        df.groupby(df["Date"].dt.date)["Revenue"]
        .sum()
        .sort_index()
        .reset_index()
    )

    daily.columns = ["date", "revenue"]

    if len(daily) < 5:
        raise ValueError(
            "At least 5 days of sales data are required."
        )

    values = daily["revenue"].to_numpy(dtype=float)

    median = float(np.median(values))
    mad = float(np.median(np.abs(values - median)))

    if mad == 0:
        daily["anomaly_score"] = np.where(
            values != median,
            np.inf,
            0.0
        )
    else:
        daily["anomaly_score"] = (
            0.6745 * np.abs(values - median) / mad
        )

    daily["is_anomaly"] = daily["anomaly_score"] > 3.5

    anomalies = []

    for _, row in daily[daily["is_anomaly"]].iterrows():
        anomalies.append({
            "date": str(row["date"]),
            "revenue": round(float(row["revenue"]), 2),
            "anomaly_score": (
                "infinite"
                if np.isinf(row["anomaly_score"])
                else round(float(row["anomaly_score"]), 2)
            ),
            "observation": (
                "Unusually high revenue"
                if row["revenue"] > median
                else "Unusually low revenue"
            )
        })

    return {
        "method": "Median Absolute Deviation (MAD)",
        "days_analyzed": len(daily),
        "anomalies_found": len(anomalies),
        "normal_days": len(daily) - len(anomalies),
        "anomalies": anomalies,
        "daily_revenue": [
            {
                "date": str(row["date"]),
                "revenue": round(float(row["revenue"]), 2)
            }
            for _, row in daily.iterrows()
        ]
    }
