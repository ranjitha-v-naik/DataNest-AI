
import pandas as pd
from pathlib import Path
from io import BytesIO


REQUIRED_COLUMNS = [
    "Date", "Product", "Category",
    "Quantity", "UnitPrice", "Cost"
]


def create_powerbi_exports(file_path):

    extension = Path(file_path).suffix.lower()

    if extension == ".csv":
        df = pd.read_csv(file_path)
    elif extension == ".xlsx":
        df = pd.read_excel(file_path)
    else:
        raise ValueError("Only CSV and XLSX files are supported.")

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]

    if missing:
        raise ValueError(
            f"Missing columns: {', '.join(missing)}"
        )

    df = df.copy()

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    for col in ["Quantity", "UnitPrice", "Cost"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in ["Product", "Category"]:
        df[col] = df[col].astype("string").str.strip()

    invalid = (
        df["Date"].isna()
        | df["Product"].isna()
        | df["Product"].eq("")
        | df["Category"].isna()
        | df["Category"].eq("")
        | df["Quantity"].isna()
        | df["UnitPrice"].isna()
        | df["Cost"].isna()
        | (df["Quantity"] <= 0)
        | (df["UnitPrice"] < 0)
        | (df["Cost"] < 0)
    )

    df = df.loc[~invalid].copy()

    df.drop_duplicates(
        subset=REQUIRED_COLUMNS,
        keep="first",
        inplace=True
    )

    if df.empty:
        raise ValueError("No valid sales records found.")

    df["Revenue"] = df["Quantity"] * df["UnitPrice"]

    df["Profit"] = (
        df["Quantity"] * (df["UnitPrice"] - df["Cost"])
    )

    df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")

    product_summary = (
        df.groupby("Product", as_index=False)
        .agg(
            Quantity_Sold=("Quantity", "sum"),
            Revenue=("Revenue", "sum"),
            Profit=("Profit", "sum")
        )
    )

    category_summary = (
        df.groupby("Category", as_index=False)
        .agg(
            Quantity_Sold=("Quantity", "sum"),
            Revenue=("Revenue", "sum"),
            Profit=("Profit", "sum")
        )
    )

    daily_summary = (
        df.groupby("Date", as_index=False)
        .agg(
            Revenue=("Revenue", "sum"),
            Profit=("Profit", "sum"),
            Orders=("Product", "count")
        )
    )

    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Sales Data", index=False)
        product_summary.to_excel(writer, sheet_name="Products", index=False)
        category_summary.to_excel(writer, sheet_name="Categories", index=False)
        daily_summary.to_excel(writer, sheet_name="Daily Sales", index=False)

    output.seek(0)

    return output
