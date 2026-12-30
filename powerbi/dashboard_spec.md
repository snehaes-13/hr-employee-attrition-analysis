# Power BI Dashboard Specification — HR Employee Attrition Analysis

> This project provides the DAX measures ([`dax_measures.dax`](dax_measures.dax)) and this
> dashboard specification so the report can be rebuilt in Power BI Desktop in a few minutes.
> No `.pbix` file is included.

## Data source

- Import `data/hr_employee_data.csv` (synthetic / sample data, 1,500 rows) as table
  **`hr_employee_data`**.
- Set data types: `age`, `job_satisfaction`, `work_life_balance`, `training_hours` and
  `monthly_salary` as whole numbers; `tenure_years`, `distance_from_home_km` and
  `years_since_promotion` as decimal numbers; the rest as text.
- Add two calculated columns for banding visuals:
  - `Tenure Band` =
    `SWITCH(TRUE(), hr_employee_data[tenure_years] <= 1, "0-1 yrs", hr_employee_data[tenure_years] <= 2, "1-2 yrs", hr_employee_data[tenure_years] <= 4, "2-4 yrs", hr_employee_data[tenure_years] <= 7, "4-7 yrs", "7+ yrs")`
  - `Salary Band` =
    `SWITCH(TRUE(), hr_employee_data[monthly_salary] < 40000, "<40k", hr_employee_data[monthly_salary] < 60000, "40-60k", hr_employee_data[monthly_salary] < 80000, "60-80k", hr_employee_data[monthly_salary] < 110000, "80-110k", "110k+")`
  - Sort both columns by a helper sort-order column so bands appear in logical order.
- Paste the measures from `dax_measures.dax` into the model; format
  `Attrition Rate %` and the other `%` measures as Percentage (1 decimal place),
  salary measures as currency/whole number.

## Page 1 — Attrition Overview

Purpose: headline numbers and where attrition is concentrated.

| Visual | Type | Fields / measures |
|---|---|---|
| KPI cards (row) | Card × 5 | `Total Employees`, `Leavers`, `Attrition Rate %`, `Avg Tenure (Years)`, `Avg Monthly Salary` |
| Attrition by department | Clustered bar chart | Axis: `department`; Values: `Attrition Rate %`; data labels on; conditional colour for the highest bar |
| Attrition by job role | Clustered bar chart | Axis: `job_role`; Values: `Attrition Rate %`; sorted descending |
| Employees vs leavers by department | Clustered column chart | Axis: `department`; Values: `Total Employees`, `Leavers` |
| Leavers share by department | Donut chart | Legend: `department`; Values: `Leavers` |

Slicers (synced across pages): `department`, `gender`, `education`.

## Page 2 — What Drives Attrition?

Purpose: compare the main drivers side by side.

| Visual | Type | Fields / measures |
|---|---|---|
| Overtime vs no overtime | Column chart | Axis: `overtime`; Values: `Attrition Rate %` |
| Satisfaction gradient | Column chart | Axis: `job_satisfaction` (1–4); Values: `Attrition Rate %` |
| Work-life balance gradient | Column chart | Axis: `work_life_balance` (1–4); Values: `Attrition Rate %` |
| Tenure band | Column chart | Axis: `Tenure Band`; Values: `Attrition Rate %` |
| Salary band | Column chart | Axis: `Salary Band`; Values: `Attrition Rate %` |
| Leavers vs stayers | Table | Rows: `attrition`; Values: `Total Employees`, `Avg Monthly Salary`, `Avg Tenure (Years)`, `Avg Job Satisfaction`, `Avg Distance From Home (km)` |
| High-risk watch-list | Card | `High-Risk Employees` (satisfaction ≤ 2 and overtime = Yes) |

Slicers: `department`, `overtime`.

## Page 3 — Department Deep-Dive (drill-through)

Purpose: one department at a time for HR business partners.

- Drill-through filter: `department`.
- KPI cards: `Total Employees`, `Leavers`, `Attrition Rate %`, `Avg Monthly Salary`
  (all respond to the drill-through department).
- Bar chart: `Attrition Rate %` by `job_role` within the department.
- Matrix: rows `job_role`, columns `overtime`, values `Attrition Rate %`
  with conditional-formatting colour scale.
- Scatter chart: X `Avg Monthly Salary`, Y `Attrition Rate %`, one point per
  `job_role`, bubble size `Total Employees`.

## Design notes

- Theme colours: navy `#1F3A5F` (titles), teal `#1B998B` (primary series),
  coral `#E4572E` (highlight / highest attrition), matching the Python charts.
- Add a constant line at the overall attrition rate on the department and
  tenure charts (Analytics pane → Constant line → use the `Attrition Rate %`
  value with filters cleared, or type the overall rate).
- Title each page with the takeaway, e.g. "Overtime and low satisfaction are
  the strongest attrition signals", and add a footnote: "Synthetic sample data
  generated for portfolio purposes — not real company data."
- Check totals after building: 1,500 employees, 273 leavers, 18.2% attrition.
