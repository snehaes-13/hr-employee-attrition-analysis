"""
Generate a synthetic HR employee attrition dataset.

This is SAMPLE / SYNTHETIC data created for portfolio and learning purposes.
It does not describe any real company or real employees.

Attrition is simulated from a logistic-style probability so that known
drivers genuinely influence the outcome:
  higher attrition with overtime, low job satisfaction, low work-life
  balance, low salary, early tenure, long commute, and no recent promotion.

Fixed seed => fully reproducible.
Output: data/hr_employee_data.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_EMPLOYEES = 1500
PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = PROJECT_ROOT / "data" / "hr_employee_data.csv"

# Department -> (share of headcount, job roles, salary multiplier)
DEPARTMENTS = {
    "Sales": (0.24, ["Sales Executive", "Sales Manager", "Account Manager"], 0.95),
    "Engineering": (0.28, ["Software Engineer", "Senior Engineer", "Engineering Manager"], 1.35),
    "Operations": (0.20, ["Operations Analyst", "Operations Manager", "Support Specialist"], 0.90),
    "Marketing": (0.12, ["Marketing Executive", "Marketing Manager", "Content Specialist"], 1.00),
    "Finance": (0.09, ["Finance Analyst", "Finance Manager", "Accountant"], 1.15),
    "Human Resources": (0.07, ["HR Executive", "HR Manager", "Recruiter"], 0.95),
}
EDUCATION_LEVELS = ["High School", "Bachelor's", "Master's", "PhD"]
EDUCATION_PROBS = [0.18, 0.52, 0.26, 0.04]
EDUCATION_SALARY_BONUS = {"High School": 0, "Bachelor's": 6000, "Master's": 14000, "PhD": 22000}


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def generate(n: int = N_EMPLOYEES, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    dept_names = list(DEPARTMENTS.keys())
    dept_probs = np.array([DEPARTMENTS[d][0] for d in dept_names])
    dept_probs = dept_probs / dept_probs.sum()
    department = rng.choice(dept_names, size=n, p=dept_probs)

    job_role = np.empty(n, dtype=object)
    salary_multiplier = np.empty(n, dtype=float)
    for dept in dept_names:
        mask = department == dept
        roles = DEPARTMENTS[dept][1]
        # Junior roles are more common than manager roles.
        job_role[mask] = rng.choice(roles, size=mask.sum(), p=[0.58, 0.27, 0.15])
        salary_multiplier[mask] = DEPARTMENTS[dept][2]

    age = np.clip(rng.normal(36, 8.5, n), 21, 62).round().astype(int)
    gender = rng.choice(["Female", "Male"], size=n, p=[0.48, 0.52])
    education = rng.choice(EDUCATION_LEVELS, size=n, p=EDUCATION_PROBS)

    # Tenure cannot exceed plausible working years for the employee's age.
    max_tenure = np.maximum(age - 20, 0)
    tenure_years = np.minimum(rng.gamma(shape=2.0, scale=2.2, size=n), max_tenure)
    tenure_years = np.round(tenure_years, 1)

    is_manager = np.array(["Manager" in r for r in job_role])
    education_bonus = np.array([EDUCATION_SALARY_BONUS[e] for e in education], dtype=float)
    monthly_salary = (
        (32000 + education_bonus + tenure_years * 1400 + np.where(is_manager, 26000, 0))
        * salary_multiplier
        * rng.normal(1.0, 0.16, n)
    )
    monthly_salary = np.clip(monthly_salary, 18000, 220000).round(-2).astype(int)

    job_satisfaction = rng.choice([1, 2, 3, 4], size=n, p=[0.14, 0.26, 0.36, 0.24])
    work_life_balance = rng.choice([1, 2, 3, 4], size=n, p=[0.12, 0.28, 0.38, 0.22])
    overtime = rng.choice(["Yes", "No"], size=n, p=[0.28, 0.72])
    distance_from_home_km = np.clip(rng.gamma(shape=2.0, scale=7.0, size=n), 1, 55).round(1)
    years_since_promotion = np.minimum(
        rng.gamma(shape=1.6, scale=1.8, size=n), tenure_years
    ).round(1)
    training_hours = np.clip(rng.normal(24, 12, n), 0, 80).round().astype(int)

    # --- Simulate attrition (logistic-style probability) -------------------
    salary_z = (monthly_salary - monthly_salary.mean()) / monthly_salary.std()
    logit = (
        -2.40                                        # intercept (tuned to ~18% attrition)
        + np.where(overtime == "Yes", 0.95, 0.0)     # overtime raises risk
        + (2.5 - job_satisfaction) * 0.55            # low satisfaction raises risk
        + (2.5 - work_life_balance) * 0.35           # poor work-life balance raises risk
        - 0.45 * salary_z                            # lower salary raises risk
        + 0.85 * np.exp(-tenure_years / 2.0)         # early tenure raises risk
        + 0.018 * distance_from_home_km              # longer commute raises risk
        + 0.16 * np.minimum(years_since_promotion, 6)  # stale promotion raises risk
        - 0.012 * training_hours                     # more training lowers risk slightly
    )
    attrition_probability = sigmoid(logit)
    attrition = np.where(rng.random(n) < attrition_probability, "Yes", "No")

    df = pd.DataFrame(
        {
            "employee_id": [f"EMP{1001 + i}" for i in range(n)],
            "department": department,
            "job_role": job_role,
            "age": age,
            "gender": gender,
            "education": education,
            "tenure_years": tenure_years,
            "monthly_salary": monthly_salary,
            "job_satisfaction": job_satisfaction,
            "work_life_balance": work_life_balance,
            "overtime": overtime,
            "distance_from_home_km": distance_from_home_km,
            "years_since_promotion": years_since_promotion,
            "training_hours": training_hours,
            "attrition": attrition,
        }
    )
    return df


def main() -> None:
    df = generate()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)
    rate = (df["attrition"] == "Yes").mean()
    print(f"Wrote {len(df):,} rows to {OUTPUT_PATH}")
    print(f"Leavers: {(df['attrition'] == 'Yes').sum():,}  |  Attrition rate: {rate:.1%}")
    print(df.head(3).to_string(index=False))


if __name__ == "__main__":
    main()
