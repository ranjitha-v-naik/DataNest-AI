
import pandas as pd
from pathlib import Path


def load_sales_data(file_path):
    extension = Path(file_path).suffix.lower()

    if extension == ".csv":
        df = pd.read_csv(file_path)
    elif extension == ".xlsx":
        df = pd.read_excel(file_path)
    else:
        raise ValueError("Only CSV and XLSX files are supported.")

    required = ["Date", "Product", "Quantity", "UnitPrice", "Cost"]
    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    for col in ["Quantity", "UnitPrice", "Cost"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=required)
    df = df[
        (df["Quantity"] > 0) &
        (df["UnitPrice"] >= 0) &
        (df["Cost"] >= 0)
    ].copy()

    if df.empty:
        raise ValueError("No valid sales records found.")

    df["Revenue"] = df["Quantity"] * df["UnitPrice"]
    df["Profit"] = df["Quantity"] * (df["UnitPrice"] - df["Cost"])

    return df


def analyze_question(file_path, question):
    df = load_sales_data(file_path)
    question = question.lower().strip()

    if not question:
        raise ValueError("Please enter a business question.")

    total_revenue = float(df["Revenue"].sum())
    total_profit = float(df["Profit"].sum())
    total_orders = len(df)
    total_units = int(df["Quantity"].sum())

    product_revenue = df.groupby("Product")["Revenue"].sum().sort_values(
        ascending=False
    )
    product_profit = df.groupby("Product")["Profit"].sum().sort_values(
        ascending=False
    )

    asks_lowest = any(word in question for word in [
        "lowest", "least", "minimum", "smallest", "worst"
    ])
    asks_highest = any(word in question for word in [
        "highest", "highest", "maximum", "most", "best", "top"
    ])

    if any(word in question for word in [
        "product", "best selling", "top selling", "popular"
    ]):
        if any(word in question for word in ["profit", "earning", "margin"]):
            values = product_profit
            metric = "profit"
        else:
            values = product_revenue
            metric = "revenue"

        selected = values.iloc[-1] if asks_lowest else values.iloc[0]
        product = str(values.index[-1] if asks_lowest else values.index[0])
        ranking = "Lowest" if asks_lowest else "Highest"

        return {
            "answer": (
                f"{ranking}-{metric} product: {product} "
                f"(?{selected:,.2f})."
            ),
            "tool_used": "Product Performance Analysis",
            "product_revenue": {
                str(name): round(float(value), 2)
                for name, value in product_revenue.items()
            },
            "recommendation": (
                f"Review the performance and business strategy for {product}."
            )
        }

    if any(word in question for word in ["profit", "earning", "margin"]):
        return {
            "answer": (
                f"Total calculated profit is ?{total_profit:,.2f}. "
                f"The highest-profit product is {product_profit.index[0]}."
            ),
            "tool_used": "Profit Analysis",
            "recommendation": (
                f"Review the pricing and costs of {product_profit.index[0]}."
            )
        }

    if any(word in question for word in [
        "revenue", "sales", "income", "turnover"
    ]):
        return {
            "answer": (
                f"Total business revenue is ?{total_revenue:,.2f}. "
                f"There are {total_orders} valid sales records."
            ),
            "tool_used": "Revenue Analysis",
            "recommendation": (
                f"{product_revenue.index[0]} generates the highest revenue. "
                "Review its sales performance and customer demand."
            )
        }

    if any(word in question for word in [
        "order", "quantity", "units", "volume"
    ]):
        return {
            "answer": (
                f"Your dataset contains {total_orders} valid sales records "
                f"and {total_units} units sold."
            ),
            "tool_used": "Order Analysis",
            "recommendation": "Monitor order volume and units sold regularly."
        }

    if any(word in question for word in [
        "business", "overall", "performance", "summary", "report"
    ]):
        return {
            "answer": (
                f"Revenue: ?{total_revenue:,.2f}, "
                f"Profit: ?{total_profit:,.2f}, "
                f"Orders: {total_orders}, Units sold: {total_units}. "
                f"Top revenue product: {product_revenue.index[0]}."
            ),
            "tool_used": "Business Performance Analysis",
            "recommendation": (
                "Track revenue, profit, and product performance regularly."
            )
        }

    return {
        "answer": (
            "I could not identify the requested analysis. "
            "Ask about revenue, profit, products, orders, or business performance."
        ),
        "tool_used": "Question Understanding",
        "recommendation": (
            "Try: Which product generates the highest revenue?"
        )
    }
