"""
Build the Excel summary workbook: output/hr_attrition_summary.xlsx

Pivot-style summary sheets (KPIs, by department, by tenure band, by job role,
overtime & satisfaction) plus the full synthetic dataset, with formatted
headers, percentage formats, conditional formatting, column widths and
freeze panes. Uses openpyxl.

Run after src/generate_data.py:
    python src/build_excel.py
"""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "hr_employee_data.csv"
OUTPUT_PATH = PROJECT_ROOT / "output" / "hr_attrition_summary.xlsx"

NAVY_FILL = PatternFill("solid", fgColor="1F3A5F")
TEAL_FILL = PatternFill("solid", fgColor="1B998B")
LIGHT_FILL = PatternFill("solid", fgColor="EAF2F8")
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(name="Calibri", bold=True, color="1F3A5F", size=14)
BOLD_FONT = Font(name="Calibri", bold=True, color="1F3A5F", size=11)
NORMAL_FONT = Font(name="Calibri", size=11)

TENURE_BINS = [0, 1, 2, 4, 7, 100]
TENURE_LABELS = ["0-1 yrs", "1-2 yrs", "2-4 yrs", "4-7 yrs", "7+ yrs"]


def style_header(ws, row: int, ncols: int) -> None:
    for col in range(1, ncols + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = NAVY_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 30


def write_table(ws, df: pd.DataFrame, start_row: int, title: str,
                pct_columns=(), money_columns=(), widths=None) -> int:
    """Write a titled table; returns the row after the table."""
    ws.cell(row=start_row, column=1, value=title).font = TITLE_FONT
    header_row = start_row + 1
    for col, name in enumerate(df.columns, start=1):
        ws.cell(row=header_row, column=col, value=name)
    style_header(ws, header_row, len(df.columns))

    for r, (_, record) in enumerate(df.iterrows(), start=header_row + 1):
        for c, name in enumerate(df.columns, start=1):
            cell = ws.cell(row=r, column=c, value=record[name])
            cell.font = NORMAL_FONT
            cell.alignment = Alignment(horizontal="left" if c == 1 else "center")
            if name in pct_columns:
                cell.number_format = "0.0%"
            if name in money_columns:
                cell.number_format = '"₹"#,##0'
            if r % 2 == 0:
                cell.fill = LIGHT_FILL

    # Conditional formatting: colour scale on attrition-rate columns
    for name in pct_columns:
        col_letter = get_column_letter(list(df.columns).index(name) + 1)
        rng = f"{col_letter}{header_row + 1}:{col_letter}{header_row + len(df)}"
        ws.conditional_formatting.add(
            rng,
            ColorScaleRule(start_type="min", start_color="C6EFCE",
                           mid_type="percentile", mid_value=50, mid_color="FFEB9C",
                           end_type="max", end_color="FFC7CE"),
        )

    if widths:
        for i, width in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1).coordinate
    ws.auto_filter.ref = (
        f"A{header_row}:{get_column_letter(len(df.columns))}{header_row + len(df)}"
    )
    return header_row + len(df) + 2


def attrition_table(df: pd.DataFrame, column: str, label: str) -> pd.DataFrame:
    table = (
        df.groupby(column, observed=True)
        .agg(Employees=("employee_id", "count"), Leavers=("left", "sum"),
             **{"Avg Monthly Salary (₹)": ("monthly_salary", "mean"),
                "Avg Tenure (yrs)": ("tenure_years", "mean")})
        .reset_index()
        .rename(columns={column: label})
    )
    table["Attrition Rate"] = table["Leavers"] / table["Employees"]
    table["Avg Monthly Salary (₹)"] = table["Avg Monthly Salary (₹)"].round(0)
    table["Avg Tenure (yrs)"] = table["Avg Tenure (yrs)"].round(1)
    return table[[label, "Employees", "Leavers", "Attrition Rate",
                  "Avg Monthly Salary (₹)", "Avg Tenure (yrs)"]]


def main() -> None:
    if not DATA_PATH.exists():
        raise SystemExit(f"Dataset not found: {DATA_PATH}\nRun: python src/generate_data.py")
    df = pd.read_csv(DATA_PATH)
    df["left"] = (df["attrition"] == "Yes").astype(int)
    df["tenure_band"] = pd.cut(df["tenure_years"], bins=TENURE_BINS,
                               labels=TENURE_LABELS, include_lowest=True)

    total, leavers = len(df), int(df["left"].sum())
    wb = Workbook()

    # --- KPIs ---------------------------------------------------------------
    ws = wb.active
    ws.title = "KPIs"
    ws.sheet_properties.tabColor = "1F3A5F"
    ws["A1"] = "HR Employee Attrition — Key Metrics (synthetic / sample data)"
    ws["A1"].font = TITLE_FONT
    kpis = [
        ("Total employees", total, "#,##0"),
        ("Leavers", leavers, "#,##0"),
        ("Stayers", total - leavers, "#,##0"),
        ("Overall attrition rate", leavers / total, "0.0%"),
        ("Average tenure (years)", round(df["tenure_years"].mean(), 1), "0.0"),
        ("Average monthly salary (₹)", round(df["monthly_salary"].mean()), '"₹"#,##0'),
        ("Median monthly salary — leavers (₹)",
         int(df.loc[df["attrition"] == "Yes", "monthly_salary"].median()), '"₹"#,##0'),
        ("Median monthly salary — stayers (₹)",
         int(df.loc[df["attrition"] == "No", "monthly_salary"].median()), '"₹"#,##0'),
        ("Employees working overtime (%)", (df["overtime"] == "Yes").mean(), "0.0%"),
        ("Average job satisfaction (1-4)", round(df["job_satisfaction"].mean(), 2), "0.00"),
        ("Average work-life balance (1-4)", round(df["work_life_balance"].mean(), 2), "0.00"),
    ]
    ws["A3"], ws["B3"] = "Metric", "Value"
    style_header(ws, 3, 2)
    for r, (metric, value, fmt) in enumerate(kpis, start=4):
        ws.cell(row=r, column=1, value=metric).font = BOLD_FONT
        cell = ws.cell(row=r, column=2, value=value)
        cell.font = NORMAL_FONT
        cell.number_format = fmt
        cell.alignment = Alignment(horizontal="center")
        if r % 2 == 0:
            ws.cell(row=r, column=1).fill = LIGHT_FILL
            cell.fill = LIGHT_FILL
    # Flag the headline attrition rate if it is at/above 15%
    ws.conditional_formatting.add(
        "B7", CellIsRule(operator="greaterThanOrEqual", formula=["0.15"],
                         fill=PatternFill("solid", fgColor="FFC7CE"),
                         font=Font(color="9C0006", bold=True)))
    ws.column_dimensions["A"].width = 42
    ws.column_dimensions["B"].width = 20
    ws.freeze_panes = "A4"

    # --- Breakdown sheets ---------------------------------------------------
    sheets = [
        ("By Department", attrition_table(df, "department", "Department")
         .sort_values("Attrition Rate", ascending=False), [24, 14, 12, 16, 22, 16]),
        ("By Tenure Band", attrition_table(df, "tenure_band", "Tenure Band"),
         [18, 14, 12, 16, 22, 16]),
        ("By Job Role", attrition_table(df, "job_role", "Job Role")
         .sort_values("Attrition Rate", ascending=False), [28, 14, 12, 16, 22, 16]),
    ]
    for sheet_name, table, widths in sheets:
        sheet = wb.create_sheet(sheet_name)
        sheet.sheet_properties.tabColor = "1B998B"
        write_table(sheet, table, 1, f"Attrition — {sheet_name.lower()}",
                    pct_columns=("Attrition Rate",),
                    money_columns=("Avg Monthly Salary (₹)",), widths=widths)

    # --- Overtime & satisfaction -------------------------------------------
    ws = wb.create_sheet("Overtime & Satisfaction")
    ws.sheet_properties.tabColor = "E4572E"
    next_row = write_table(ws, attrition_table(df, "overtime", "Overtime"), 1,
                           "Attrition by overtime", pct_columns=("Attrition Rate",),
                           money_columns=("Avg Monthly Salary (₹)",),
                           widths=[28, 14, 12, 16, 22, 16])
    next_row = write_table(ws, attrition_table(df, "job_satisfaction", "Job Satisfaction (1-4)"),
                           next_row, "Attrition by job satisfaction",
                           pct_columns=("Attrition Rate",),
                           money_columns=("Avg Monthly Salary (₹)",))
    write_table(ws, attrition_table(df, "work_life_balance", "Work-Life Balance (1-4)"),
                next_row, "Attrition by work-life balance",
                pct_columns=("Attrition Rate",),
                money_columns=("Avg Monthly Salary (₹)",))

    # --- Full data ----------------------------------------------------------
    ws = wb.create_sheet("Data")
    data = df.drop(columns=["left", "tenure_band"])
    for col, name in enumerate(data.columns, start=1):
        ws.cell(row=1, column=col, value=name)
    style_header(ws, 1, len(data.columns))
    for r, record in enumerate(data.itertuples(index=False), start=2):
        for c, value in enumerate(record, start=1):
            cell = ws.cell(row=r, column=c, value=value)
            cell.font = NORMAL_FONT
            if data.columns[c - 1] == "monthly_salary":
                cell.number_format = '"₹"#,##0'
    for i, name in enumerate(data.columns, start=1):
        ws.column_dimensions[get_column_letter(i)].width = max(14, len(name) + 2)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(data.columns))}{len(data) + 1}"

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUTPUT_PATH)
    print(f"Wrote workbook: {OUTPUT_PATH}  (sheets: {', '.join(wb.sheetnames)})")


if __name__ == "__main__":
    main()
