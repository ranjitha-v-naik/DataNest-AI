
import pandas as pd
from pathlib import Path
from io import BytesIO

from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side
)
from openpyxl.utils import get_column_letter

from backend.services.analytics import analyze_sales


def create_sales_report(file_path):

    # ---------------- READ FILE ----------------

    extension = Path(file_path).suffix.lower()

    if extension == ".csv":
        original_df = pd.read_csv(file_path)
    elif extension == ".xlsx":
        original_df = pd.read_excel(file_path)
    else:
        raise ValueError("Only CSV and XLSX files are supported.")

    required = [
        "Date", "Product", "Category",
        "Quantity", "UnitPrice", "Cost"
    ]

    missing = [col for col in required if col not in original_df.columns]

    if missing:
        raise ValueError(
            f"Missing required columns: {', '.join(missing)}"
        )

    # ---------------- DATA QUALITY ----------------

    analytics_result = analyze_sales(file_path)
    quality = analytics_result.get("data_quality", {})

    df = original_df.copy()

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    for col in ["Quantity", "UnitPrice", "Cost"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in ["Product", "Category"]:
        df[col] = df[col].astype("string").str.strip()

    invalid_mask = (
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

    clean_df = df.loc[~invalid_mask].copy()

    duplicate_mask = clean_df.duplicated(
        subset=required,
        keep="first"
    )

    clean_df = clean_df.loc[~duplicate_mask].copy()

    if clean_df.empty:
        raise ValueError("No valid sales records found.")

    clean_df["Revenue"] = (
        clean_df["Quantity"] * clean_df["UnitPrice"]
    )

    clean_df["Profit"] = (
        clean_df["Quantity"]
        * (clean_df["UnitPrice"] - clean_df["Cost"])
    )

    # ---------------- BUSINESS SUMMARY ----------------

    summary = pd.DataFrame({
        "Metric": [
            "Total Revenue",
            "Total Profit",
            "Total Orders",
            "Total Units Sold",
            "Average Order Value"
        ],
        "Value": [
            round(float(clean_df["Revenue"].sum()), 2),
            round(float(clean_df["Profit"].sum()), 2),
            len(clean_df),
            int(clean_df["Quantity"].sum()),
            round(float(clean_df["Revenue"].mean()), 2)
        ]
    })

    # ---------------- PRODUCT PERFORMANCE ----------------

    product_report = (
        clean_df.groupby("Product")
        .agg(
            Quantity_Sold=("Quantity", "sum"),
            Revenue=("Revenue", "sum"),
            Profit=("Profit", "sum")
        )
        .sort_values("Revenue", ascending=False)
        .reset_index()
    )

    # ---------------- DAILY SALES ----------------

    daily_report = (
        clean_df.groupby(clean_df["Date"].dt.date)
        .agg(
            Revenue=("Revenue", "sum"),
            Profit=("Profit", "sum"),
            Orders=("Product", "count")
        )
        .reset_index()
    )

    # ---------------- DATA QUALITY REPORT ----------------

    quality_summary = pd.DataFrame({
        "Metric": [
            "Total Rows",
            "Valid Rows",
            "Invalid Rows",
            "Duplicate Rows",
            "Skipped Rows",
            "Data Quality Status",
            "Quality Message"
        ],
        "Value": [
            quality.get("total_rows", len(original_df)),
            quality.get("valid_rows", len(clean_df)),
            quality.get("invalid_rows", int(invalid_mask.sum())),
            quality.get("duplicate_rows", int(duplicate_mask.sum())),
            quality.get(
                "skipped_rows",
                int(invalid_mask.sum() + duplicate_mask.sum())
            ),
            quality.get("status", "unknown"),
            quality.get("message", "")
        ]
    })

    issues = quality.get("issues", {})

    if issues:
        issues_report = pd.DataFrame([
            {
                "Validation Issue": issue,
                "Affected Rows": count
            }
            for issue, count in issues.items()
        ])
    else:
        issues_report = pd.DataFrame({
            "Validation Issue": ["No validation issues"],
            "Affected Rows": [0]
        })

    # ---------------- EXCEL EXPORT ----------------

    output = BytesIO()

    issues_start = len(quality_summary) + 3
    cleaned_start = issues_start + len(issues_report) + 4

    with pd.ExcelWriter(output, engine="openpyxl") as writer:

        summary.to_excel(
            writer,
            sheet_name="Business Summary",
            index=False
        )

        product_report.to_excel(
            writer,
            sheet_name="Product Performance",
            index=False
        )

        daily_report.to_excel(
            writer,
            sheet_name="Daily Sales",
            index=False
        )

        quality_summary.to_excel(
            writer,
            sheet_name="Data Quality",
            index=False,
            startrow=0
        )

        issues_report.to_excel(
            writer,
            sheet_name="Data Quality",
            index=False,
            startrow=issues_start
        )

        clean_df.to_excel(
            writer,
            sheet_name="Data Quality",
            index=False,
            startrow=cleaned_start
        )

        # ---------------- PROFESSIONAL FORMATTING ----------------

        workbook = writer.book

        header_fill = PatternFill(
            fill_type="solid",
            fgColor="17365D"
        )

        section_fill = PatternFill(
            fill_type="solid",
            fgColor="D9EAF7"
        )

        white_bold = Font(
            name="Calibri",
            size=11,
            bold=True,
            color="FFFFFF"
        )

        section_font = Font(
            name="Calibri",
            size=11,
            bold=True,
            color="17365D"
        )

        body_font = Font(
            name="Calibri",
            size=10,
            color="333333"
        )

        thin_border = Border(
            bottom=Side(style="thin", color="D9E2F3")
        )

        # Main worksheets

        for sheet_name in [
            "Business Summary",
            "Product Performance",
            "Daily Sales"
        ]:

            ws = workbook[sheet_name]

            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions

            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = white_bold
                cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center"
                )

            for row in ws.iter_rows(min_row=2):
                for cell in row:
                    cell.font = body_font
                    cell.border = thin_border

            ws.row_dimensions[1].height = 25

        # Business Summary currency

        ws = workbook["Business Summary"]

        for row in [2, 3, 6]:
            ws.cell(
                row=row,
                column=2
            ).number_format = '₹#,##0.00'

        # Product Performance currency

        ws = workbook["Product Performance"]

        for row in range(2, ws.max_row + 1):
            ws.cell(row=row, column=3).number_format = '₹#,##0.00'
            ws.cell(row=row, column=4).number_format = '₹#,##0.00'

        # Daily Sales formatting

        ws = workbook["Daily Sales"]

        for row in range(2, ws.max_row + 1):
            ws.cell(row=row, column=1).number_format = "dd-mmm-yyyy"
            ws.cell(row=row, column=2).number_format = '₹#,##0.00'
            ws.cell(row=row, column=3).number_format = '₹#,##0.00'

        # Data Quality worksheet

        ws = workbook["Data Quality"]

        ws.freeze_panes = "A2"

        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = white_bold
            cell.alignment = Alignment(horizontal="center")

        # Section titles

        section_rows = [
            issues_start + 1,
            cleaned_start + 1
        ]

        for row_number in section_rows:
            for cell in ws[row_number]:
                cell.fill = section_fill
                cell.font = section_font

        # Validation issue header

        issue_header_row = issues_start + 2

        for cell in ws[issue_header_row]:
            cell.fill = header_fill
            cell.font = white_bold
            cell.alignment = Alignment(horizontal="center")

        # Cleaned sales header

        cleaned_header_row = cleaned_start + 2

        for cell in ws[cleaned_header_row]:
            cell.fill = header_fill
            cell.font = white_bold
            cell.alignment = Alignment(horizontal="center")

        # Body formatting

        for row in ws.iter_rows(min_row=2):
            for cell in row:
                if cell.value is not None:
                    cell.font = body_font
                    cell.border = thin_border

        # Cleaned sales date and currency

        cleaned_columns = {
            cell.value: cell.column
            for cell in ws[cleaned_header_row]
            if cell.value is not None
        }

        for column_name in [
            "UnitPrice", "Cost", "Revenue", "Profit"
        ]:

            if column_name in cleaned_columns:

                col = cleaned_columns[column_name]

                for row in range(
                    cleaned_header_row + 1,
                    ws.max_row + 1
                ):
                    ws.cell(
                        row=row,
                        column=col
                    ).number_format = '₹#,##0.00'

        if "Date" in cleaned_columns:

            date_col = cleaned_columns["Date"]

            for row in range(
                cleaned_header_row + 1,
                ws.max_row + 1
            ):
                ws.cell(
                    row=row,
                    column=date_col
                ).number_format = "dd-mmm-yyyy"

        # Filter cleaned sales table

        ws.auto_filter.ref = (
            f"A{cleaned_header_row}:"
            f"{get_column_letter(ws.max_column)}{ws.max_row}"
        )

        # Column widths and worksheet appearance

        for worksheet in workbook.worksheets:

            for column_cells in worksheet.columns:

                max_length = 0

                column_letter = get_column_letter(
                    column_cells[0].column
                )

                for cell in column_cells:

                    if cell.value is not None:
                        max_length = max(
                            max_length,
                            len(str(cell.value))
                        )

                worksheet.column_dimensions[
                    column_letter
                ].width = min(
                    max(max_length + 3, 14),
                    40
                )

            worksheet.sheet_view.showGridLines = False

    # ---------------- RETURN EXCEL FILE ----------------

    output.seek(0)

    return output
