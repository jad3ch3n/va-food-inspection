# Virginia Food Inspection Risk Explorer

This project turns Virginia food facility violation records into a portfolio-ready analytics case study focused on **where food-safety violation burden appears most concentrated, which facility types show a harsher severity mix, and where repeat issues persist**.

The repo combines reproducible data preparation, exploratory analysis, generated summary assets, and a Streamlit dashboard built for operational and public-health visibility.

## Why this project matters

Food inspection data is operationally useful because raw counts alone can hide the real story. A district with the most records is not automatically the one with the highest burden relative to the facilities observed, and a facility type with the most volume is not necessarily the one with the highest share of more severe violations.

This project is designed to answer questions a recruiter, analyst manager, or stakeholder could reasonably care about:

- Where does reported violation burden look heaviest across Virginia?
- Which facility types show a higher share of Priority violations?
- How concentrated are repeat-coded violations?
- How often are violations marked corrected on site?
- What can and cannot be concluded from a violation-record dataset?

## Project framing

The strongest framing supported by the data is:

**A statewide violation-burden and severity profile for Virginia food facilities from 2022 through 2025 year-to-date.**

That framing fits the dataset because the source records individual violation rows rather than a clean pass/fail inspection outcome table. The analysis therefore emphasizes:

- burden
- severity mix
- repeat patterns
- correction patterns
- careful limitations

## Dataset and scope

- Source files: annual Virginia food facility violation spreadsheets for 2022, 2023, 2024, and 2025 year-to-date
- Observation level: one row per reported violation record
- Coverage in the rebuilt processed dataset: 354,270 violation records across 27,340 facilities and 33 health districts
- Date range: 2022-01-03 through 2025-07-23

Important caveat:

This is **not** a full census of all inspection outcomes. Facilities with zero cited violations are not represented in the same way, so comparisons should be treated as descriptive rather than causal or performance-scored.

## Methods

### 1. Data preparation

The prep pipeline is implemented in [`scripts/build_dataset.py`](scripts/build_dataset.py). It:

- locates yearly raw Excel files in `data/raw/` or `data/`
- concatenates the yearly files
- standardizes string fields
- parses inspection dates and risk ratings
- normalizes ZIP codes
- cleans inconsistent categorical values such as violation class labels
- creates reusable analytical flags:
  - `isRepeat`
  - `isCorrected`
  - `isPriority`

### 2. Exploratory analysis

The analysis asset generator is implemented in [`scripts/generate_analysis_assets.py`](scripts/generate_analysis_assets.py). It produces:

- summary metrics
- district-level profiles
- facility-type profiles
- annual trend tables
- repeat-offender tables
- figure assets for documentation
- a short analytical summary in [`reports/analysis_summary.md`](reports/analysis_summary.md)

### 3. Dashboard

The Streamlit app in [`dashboard/app.py`](dashboard/app.py) is the presentation layer for the case study. It focuses on:

- overview KPIs
- geography and district burden
- facility-type burden versus severity
- repeat and correction patterns
- filtered record exploration

## Key findings

These findings are descriptive and grounded in the current processed dataset:

1. **Violation burden is uneven across districts.** In the full filtered dashboard baseline, Henrico shows the highest observed burden at roughly 23.5 violation records per facility.
2. **Severity profile differs by facility type.** Among facility types with at least 1,000 recorded violations, Hospital Food Service has the highest Priority-violation share at about 29.1%.
3. **Repeat issues are concentrated.** The top repeat-coded facility in the generated summary table logs 87 repeat-coded violations across 235 total records.
4. **Time trends require caution.** Recorded volume rises through 2024, while 2025 is only year-to-date and repeat-coded values appear to behave differently, suggesting reporting or coding effects rather than a clean like-for-like annual comparison.

For the generated summary outputs, see:

- [`reports/analysis_summary.md`](reports/analysis_summary.md)
- [`reports/tables/district_profiles.csv`](reports/tables/district_profiles.csv)
- [`reports/tables/facility_type_profiles.csv`](reports/tables/facility_type_profiles.csv)

## Selected visuals

![District burden per facility](figures/district-burden-per-facility.png)

![Facility type priority share](figures/facility-type-priority-share.png)

## Dashboard

The dashboard is intended to support exploratory stakeholder questions, not replace the analysis itself.

Main sections:

- `Overview`: headline KPIs, monthly trend, class mix
- `Geography`: district burden and Priority-share comparison
- `Facility Types`: burden versus severity comparison
- `Repeat & Correction`: facility leaderboard and district comparison
- `Data Explorer`: filtered record download and inspection notes

Run it with:

```bash
streamlit run dashboard/app.py
```

## How to run the project

Install dependencies:

```bash
pip install -r requirements.txt
```

Rebuild the processed dataset from raw Excel files:

```bash
python scripts/build_dataset.py --output data/processed/va_food_inspections.parquet --csv-output data/processed/va_food_inspections.csv
```

Generate analysis outputs:

```bash
python scripts/generate_analysis_assets.py --input data/processed/va_food_inspections.parquet
```

Launch the dashboard:

```bash
streamlit run dashboard/app.py
```

## Project structure

```text
va-food-inspection/
|-- dashboard/
|   `-- app.py
|-- data/
|   |-- raw/
|   |-- interim/
|   `-- processed/
|-- figures/
|-- notebooks/
|-- reports/
|   |-- analysis_summary.md
|   `-- tables/
|-- scripts/
|   |-- build_dataset.py
|   `-- generate_analysis_assets.py
|-- requirements.txt
`-- va-food-inspection-one-pager.md
```

## Limitations

- The dataset tracks violation records, not complete inspection scorecards.
- Comparisons are descriptive and are not normalized for staffing, inspection frequency, or external establishment counts.
- 2025 is partial-year data.
- Repeat-coded behavior in 2025 suggests a possible reporting artifact, so that slice should be handled carefully.

## Portfolio blurb

This project demonstrates an end-to-end analytics workflow: raw file ingestion, data cleaning, feature engineering, exploratory analysis, generated reporting assets, and an interactive dashboard that translates the analysis into a stakeholder-facing tool.
