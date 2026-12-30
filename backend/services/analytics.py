
import pandas as pd
from pathlib import Path


def analyze_sales(file_path):
    extension = Path(file_path).suffix.lower()

    # 1. Read dataset
    if extension == ".csv":
        df = pd.read_csv(file_path)
    elif extension == ".xlsx":
        df = pd.read_excel(file_path)
    else:
        raise ValueError("Only CSV and XLSX files are supported.")

    required_columns = [
        "Date", "Product", "Category",
        "Quantity", "UnitPrice", "Cost"
    ]

    # 2. Check required columns
    missing_columns = [
        col for col in required_columns if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {', '.join(missing_columns)}"
        )

    total_rows = len(df)

    if total_rows == 0:
        raise ValueError("The uploaded dataset is empty.")

    df = df[required_columns].copy()

    # 3. Validate individual fields
    dates = pd.to_datetime(df["Date"], errors="coerce")
    quantity = pd.to_numeric(df["Quantity"], errors="coerce")
    unit_price = pd.to_numeric(df["UnitPrice"], errors="coerce")
    cost = pd.to_numeric(df["Cost"], errors="coerce")

    issues = {}
    invalid_mask = pd.Series(False, index=df.index)

    def record_issue(name, mask):
        nonlocal invalid_mask

        mask = mask.fillna(True)
        count = int(mask.sum())

        if count > 0:
            issues[name] = count
            invalid_mask = invalid_mask | mask

    # Missing and invalid values
    record_issue("Missing or invalid date", dates.isna())

    record_issue(
        "Missing or invalid product",
        df["Product"].isna() |
        df["Product"].astype(str).str.strip().eq("")
    )

    record_issue(
        "Missing or invalid category",
        df["Category"].isna() |
        df["Category"].astype(str).str.strip().eq("")
    )

    record_issue("Missing or invalid quantity", quantity.isna())

    record_issue("Missing or invalid unit price", unit_price.isna())

    record_issue("Missing or invalid cost", cost.isna())

    # Business rule validation
    record_issue(
        "Quantity must be greater than zero",
        quantity.notna() & (quantity <= 0)
    )

    record_issue(
        "Unit price cannot be negative",
        unit_price.notna() & (unit_price < 0)
    )

    record_issue(
        "Cost cannot be negative",
        cost.notna() & (cost < 0)
    )

    # 4. Remove invalid records
    valid_mask = ~invalid_mask

    clean_df = df.loc[valid_mask].copy()

    clean_df["Date"] = dates.loc[valid_mask]
    clean_df["Quantity"] = quantity.loc[valid_mask]
    clean_df["UnitPrice"] = unit_price.loc[valid_mask]
    clean_df["Cost"] = cost.loc[valid_mask]

    clean_df["Product"] = (
        clean_df["Product"].astype(str).str.strip()
    )

    clean_df["Category"] = (
        clean_df["Category"].astype(str).str.strip()
    )

    invalid_rows = int(invalid_mask.sum())

    # 5. Detect and remove exact duplicate records
    duplicate_mask = clean_df.duplicated(
        subset=required_columns,
        keep="first"
    )

    duplicate_rows = int(duplicate_mask.sum())

    if duplicate_rows > 0:
        issues["Duplicate records"] = duplicate_rows

    clean_df = clean_df.loc[~duplicate_mask].copy()

    valid_rows = len(clean_df)
    skipped_rows = total_rows - valid_rows

    if clean_df.empty:
        raise ValueError(
            "No valid sales records found. "
            "Please check missing values, prices and quantities."
        )

    # 6. Calculate business metrics
    clean_df["Revenue"] = (
        clean_df["Quantity"] * clean_df["UnitPrice"]
    )

    clean_df["Profit"] = (
        clean_df["Quantity"] *
        (clean_df["UnitPrice"] - clean_df["Cost"])
    )

    product_sales = clean_df.groupby("Product")["Revenue"].sum()

    # 7. Prepare data quality summary
    if skipped_rows > 0:
        message = (
            f"{skipped_rows} row(s) were excluded: "
            f"{invalid_rows} invalid and "
            f"{duplicate_rows} duplicate."
        )
    else:
        message = "All rows passed data validation. No duplicates found."

    data_quality = {
        "total_rows": int(total_rows),
        "valid_rows": int(valid_rows),
        "invalid_rows": int(invalid_rows),
        "duplicate_rows": int(duplicate_rows),
        "skipped_rows": int(skipped_rows),
        "status": "warning" if skipped_rows > 0 else "success",
        "issues": issues,
        "message": message
    }

    # 8. Return analytics and validation results
    return {
        "total_revenue": round(
            float(clean_df["Revenue"].sum()), 2
        ),
        "total_profit": round(
            float(clean_df["Profit"].sum()), 2
        ),
        "total_orders": int(len(clean_df)),
        "total_units": int(clean_df["Quantity"].sum()),
        "average_order_value": round(
            float(clean_df["Revenue"].mean()), 2
        ),
        "top_product": str(product_sales.idxmax()),
        "product_sales": {
            str(k): round(float(v), 2)
            for k, v in product_sales.items()
        },
        "data_quality": data_quality
    }
