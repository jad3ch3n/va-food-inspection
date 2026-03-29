# Virginia Food Inspection Risk Explorer

## Objective

Build a recruiter-friendly analytics case study that uses Virginia food facility violation records to identify where recorded violation burden, severity, repeat issues, and on-site correction patterns appear most concentrated.

## Dataset

- Annual Virginia food facility violation spreadsheets for 2022 through 2025 year-to-date
- 354,270 violation records
- 27,340 facilities
- 33 health districts
- Observation level: one row per reported violation

## Methods

- Merged yearly raw Excel files into one processed dataset
- Standardized dates, ZIP codes, risk ratings, and categorical fields
- Created analytical flags for repeat-coded, corrected-on-site, and Priority violations
- Compared health districts and facility types using both raw volume and rate-style metrics such as records per facility and Priority share
- Generated summary tables and figures for documentation and dashboard use

## Key findings

1. Henrico shows the highest observed violation burden in the baseline view at about 23.5 violation records per facility.
2. Hospital Food Service has the highest Priority-violation share among facility types with at least 1,000 recorded violations, at about 29.1%.
3. Repeat-coded violations are concentrated in a relatively small set of facilities rather than being evenly distributed.
4. 2025 should be interpreted cautiously because it is year-to-date and appears to contain a reporting shift in repeat-coded values.

## Tools used

- Python
- pandas
- Streamlit
- Plotly
- matplotlib
- openpyxl

## Dashboard summary

The Streamlit dashboard supports:

- overview KPIs
- district burden comparisons
- facility-type risk profiling
- repeat and correction analysis
- filtered record export

Main app: [`dashboard/app.py`](dashboard/app.py)

## Limitations

- The data represents violation records, not full inspection outcomes.
- Comparisons are descriptive and should not be treated as causal.
- District and facility-type differences may reflect inspection frequency, reporting patterns, and underlying mix rather than pure performance differences.

## Why it works as a portfolio project

This repo shows more than dashboard assembly. It demonstrates cleaning messy public-sector data, creating defensible metrics, acknowledging dataset limits, and communicating results through both written analysis and an interactive product.
