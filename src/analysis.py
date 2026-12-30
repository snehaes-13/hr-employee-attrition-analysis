"""
HR Employee Attrition Analysis (synthetic / sample data).

Reads data/hr_employee_data.csv, prints the key findings, saves charts to
images/, and writes a machine-readable summary to output/analysis_summary.json
(used to keep the README numbers honest and reproducible).

Run after src/generate_data.py:
    python src/analysis.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "hr_employee_data.csv"
IMAGES_DIR = PROJECT_ROOT / "images"
OUTPUT_DIR = PROJECT_ROOT / "output"

# Clean, consistent chart styling
NAVY = "#1F3A5F"
TEAL = "#1B998B"
CORAL = "#E4572E"
GREY = "#8A94A6"
plt.rcParams.update(
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#CCCCCC",
        "axes.grid": True,
        "grid.color": "#E6E9EF",
        "grid.linewidth": 0.7,
        "axes.axisbelow": True,
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlecolor": NAVY,
        "axes.labelcolor": NAVY,
        "xtick.color": "#333333",
        "ytick.color": "#333333",
    }
)

TENURE_BINS = [0, 1, 2, 4, 7, 100]
TENURE_LABELS = ["0-1 yrs", "1-2 yrs", "2-4 yrs", "4-7 yrs", "7+ yrs"]
SALARY_BINS = [0, 40000, 60000, 80000, 110000, float("inf")]
SALARY_LABELS = ["<40k", "40-60k", "60-80k", "80-110k", "110k+"]
DISTANCE_BINS = [0, 5, 15, 25, 100]
DISTANCE_LABELS = ["0-5 km", "5-15 km", "15-25 km", "25+ km"]


def add_bands(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["tenure_band"] = pd.cut(df["tenure_years"], bins=TENURE_BINS, labels=TENURE_LABELS, include_lowest=True)
    df["salary_band"] = pd.cut(df["monthly_salary"], bins=SALARY_BINS, labels=SALARY_LABELS, include_lowest=True)
    df["distance_band"] = pd.cut(df["distance_from_home_km"], bins=DISTANCE_BINS, labels=DISTANCE_LABELS, include_lowest=True)
    df["left"] = (df["attrition"] == "Yes").astype(int)
    return df


def attrition_by(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Employees, leavers and attrition rate grouped by `column`."""
    grouped = (
        df.groupby(column, observed=True)
        .agg(employees=("employee_id", "count"), leavers=("left", "sum"))
        .reset_index()
    )
    grouped["attrition_rate_pct"] = (grouped["leavers"] / grouped["employees"] * 100).round(1)
    return grouped


def bar_chart(data: pd.DataFrame, x: str, title: str, xlabel: str, filename: str,
              color: str = TEAL, highlight_max: bool = True) -> None:
    fig, ax = plt.subplots(figsize=(8, 4.6))
    colors = [color] * len(data)
    if highlight_max and len(data):
        colors[list(data["attrition_rate_pct"]).index(data["attrition_rate_pct"].max())] = CORAL
    bars = ax.bar(data[x].astype(str), data["attrition_rate_pct"], color=colors, edgecolor="white")
    overall = data["leavers"].sum() / data["employees"].sum() * 100
    ax.axhline(overall, color=NAVY, linestyle="--", linewidth=1.2,
               label=f"Overall attrition ({overall:.1f}%)")
    for bar, value in zip(bars, data["attrition_rate_pct"]):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.4,
                f"{value:.1f}%", ha="center", va="bottom", fontsize=9, color=NAVY)
    ax.set_title(title, loc="left", pad=12)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Attrition rate (%)")
    ax.set_ylim(0, max(data["attrition_rate_pct"].max() * 1.25, overall * 1.3))
    ax.legend(frameon=False, loc="upper right")
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    fig.tight_layout()
    fig.savefig(IMAGES_DIR / filename, dpi=200)
    plt.close(fig)
    print(f"Saved chart: images/{filename}")


def salary_distribution_chart(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 4.6))
    bins = range(15000, 200001, 10000)
    ax.hist(df.loc[df["attrition"] == "No", "monthly_salary"], bins=bins,
            color=TEAL, alpha=0.55, label="Stayed", density=True, edgecolor="white")
    ax.hist(df.loc[df["attrition"] == "Yes", "monthly_salary"], bins=bins,
            color=CORAL, alpha=0.55, label="Left", density=True, edgecolor="white")
    for label, colour in [("Stayed", TEAL), ("Left", CORAL)]:
        median = df.loc[df["attrition"] == ("No" if label == "Stayed" else "Yes"),
                        "monthly_salary"].median()
        ax.axvline(median, color=colour, linestyle="--", linewidth=1.4,
                   label=f"{label} median (₹{median:,.0f})")
    ax.set_title("Monthly Salary: Leavers vs Stayers", loc="left", pad=12)
    ax.set_xlabel("Monthly salary (₹)")
    ax.set_ylabel("Density (share of group)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(IMAGES_DIR / "salary_distribution_leavers_vs_stayers.svg", dpi=200)
    plt.close(fig)
    print("Saved chart: images/salary_distribution_leavers_vs_stayers.svg")


def main() -> None:
    if not DATA_PATH.exists():
        raise SystemExit(f"Dataset not found: {DATA_PATH}\nRun: python src/generate_data.py")
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = add_bands(pd.read_csv(DATA_PATH))
    total, leavers = len(df), int(df["left"].sum())
    overall_rate = leavers / total * 100

    print("=" * 64)
    print("HR EMPLOYEE ATTRITION ANALYSIS  (synthetic / sample data)")
    print("=" * 64)
    print(f"Total employees : {total:,}")
    print(f"Leavers         : {leavers:,}")
    print(f"Attrition rate  : {overall_rate:.1f}%")

    breakdowns = {}
    for label, column in [
        ("department", "department"),
        ("job_role", "job_role"),
        ("tenure_band", "tenure_band"),
        ("overtime", "overtime"),
        ("job_satisfaction", "job_satisfaction"),
        ("work_life_balance", "work_life_balance"),
        ("salary_band", "salary_band"),
        ("gender", "gender"),
        ("education", "education"),
        ("distance_band", "distance_band"),
    ]:
        table = attrition_by(df, column)
        if column in ("department", "job_role"):
            table = table.sort_values("attrition_rate_pct", ascending=False).reset_index(drop=True)
        breakdowns[label] = table
        print(f"\n--- Attrition by {label.replace('_', ' ')} ---")
        print(table.to_string(index=False))

    # Leavers vs stayers comparison
    compare_cols = ["age", "tenure_years", "monthly_salary", "job_satisfaction",
                    "work_life_balance", "distance_from_home_km",
                    "years_since_promotion", "training_hours"]
    comparison = df.groupby("attrition")[compare_cols].mean().round(2).T
    comparison.columns = ["stayed_mean", "left_mean"]
    print("\n--- Leavers vs stayers (means) ---")
    print(comparison.to_string())

    # Charts (5)
    bar_chart(breakdowns["department"], "department",
              "Attrition Rate by Department", "Department",
              "attrition_by_department.svg")
    bar_chart(breakdowns["tenure_band"], "tenure_band",
              "Attrition Rate by Tenure Band", "Tenure band",
              "attrition_by_tenure_band.svg")
    bar_chart(breakdowns["overtime"], "overtime",
              "Attrition Rate: Overtime vs No Overtime", "Overtime",
              "attrition_by_overtime.svg")
    bar_chart(breakdowns["job_satisfaction"], "job_satisfaction",
              "Attrition Rate by Job Satisfaction (1 = low, 4 = high)",
              "Job satisfaction score", "attrition_by_satisfaction.svg")
    salary_distribution_chart(df)

    # Machine-readable summary for README / verification
    def records(table: pd.DataFrame) -> list:
        return [
            {k: (float(v) if isinstance(v, float) else int(v) if hasattr(v, "item") and not isinstance(v, str) else str(v))
             for k, v in row.items()}
            for row in table.to_dict("records")
        ]

    summary = {
        "total_employees": total,
        "leavers": leavers,
        "stayers": total - leavers,
        "attrition_rate_pct": round(overall_rate, 1),
        "breakdowns": {name: records(table) for name, table in breakdowns.items()},
        "leavers_vs_stayers_means": {
            col: {"stayed": float(comparison.loc[col, "stayed_mean"]),
                  "left": float(comparison.loc[col, "left_mean"])}
            for col in compare_cols
        },
        "median_salary_stayed": float(df.loc[df["attrition"] == "No", "monthly_salary"].median()),
        "median_salary_left": float(df.loc[df["attrition"] == "Yes", "monthly_salary"].median()),
        "avg_tenure_years": round(float(df["tenure_years"].mean()), 2),
        "avg_monthly_salary": round(float(df["monthly_salary"].mean()), 0),
    }
    (OUTPUT_DIR / "analysis_summary.json").write_text(json.dumps(summary, indent=2))
    print("\nSaved summary: output/analysis_summary.json")


if __name__ == "__main__":
    main()
