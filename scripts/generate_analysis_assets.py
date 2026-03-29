from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUTS = [
    PROJECT_ROOT / "data" / "processed" / "va_food_inspections.parquet",
    PROJECT_ROOT / "cleaned_inspections.parquet",
]
REPORTS_DIR = PROJECT_ROOT / "reports"
TABLES_DIR = REPORTS_DIR / "tables"
FIGURES_DIR = PROJECT_ROOT / "figures"


def resolve_input(path: Path | None) -> Path:
    if path and path.exists():
        return path

    for candidate in DEFAULT_INPUTS:
        if candidate.exists():
            return candidate

    raise FileNotFoundError("No processed parquet file found.")


def load_dataset(path: Path) -> pd.DataFrame:
    df = pd.read_parquet(path)
    df["InspectionDate"] = pd.to_datetime(df["InspectionDate"], errors="coerce")

    for column in ["class", "permitType", "status", "healthDistrict", "purpose", "violationType"]:
        if column in df.columns:
            df[column] = df[column].astype("string").str.strip()
            df.loc[df[column].isin(["", "nan", "None", "<NA>"]), column] = pd.NA

    df["class"] = df["class"].replace({"Priority ": "Priority", "Priority  ": "Priority"})
    df["isRepeat"] = df["violationType"].fillna("").str.contains("Repeat", case=False, na=False)
    df["isCorrected"] = df["violationType"].fillna("").str.contains("COS", case=False, na=False)
    df["Year"] = df["InspectionDate"].dt.year
    return df


def summarise_data(df: pd.DataFrame) -> dict[str, pd.DataFrame | dict[str, float | int | str]]:
    overview = {
        "violation_records": int(len(df)),
        "facilities": int(df["permitNumber"].nunique()),
        "districts": int(df["healthDistrict"].nunique()),
        "date_min": df["InspectionDate"].min().date().isoformat(),
        "date_max": df["InspectionDate"].max().date().isoformat(),
        "routine_share": float(df["purpose"].eq("Routine").mean()),
        "priority_share": float(df["class"].eq("Priority").mean()),
        "repeat_share": float(df["isRepeat"].mean()),
        "corrected_share": float(df["isCorrected"].mean()),
    }

    district_profiles = (
        df.groupby("healthDistrict")
        .agg(
            violation_records=("permitNumber", "size"),
            facilities=("permitNumber", "nunique"),
            priority_share=("class", lambda s: (s == "Priority").mean()),
            repeat_share=("isRepeat", "mean"),
            corrected_share=("isCorrected", "mean"),
        )
        .assign(records_per_facility=lambda d: d["violation_records"] / d["facilities"])
        .sort_values(["records_per_facility", "violation_records"], ascending=[False, False])
        .reset_index()
    )

    facility_type_profiles = (
        df.groupby("permitType")
        .agg(
            violation_records=("permitNumber", "size"),
            facilities=("permitNumber", "nunique"),
            priority_share=("class", lambda s: (s == "Priority").mean()),
            repeat_share=("isRepeat", "mean"),
            corrected_share=("isCorrected", "mean"),
        )
        .assign(records_per_facility=lambda d: d["violation_records"] / d["facilities"])
        .query("violation_records >= 1000")
        .sort_values(["priority_share", "records_per_facility"], ascending=[False, False])
        .reset_index()
    )

    annual_trends = (
        df.groupby("Year")
        .agg(
            violation_records=("permitNumber", "size"),
            facilities=("permitNumber", "nunique"),
            priority_share=("class", lambda s: (s == "Priority").mean()),
            repeat_share=("isRepeat", "mean"),
            corrected_share=("isCorrected", "mean"),
        )
        .reset_index()
    )

    repeat_offenders = (
        df.groupby(["permitName", "healthDistrict", "permitType"], dropna=False)
        .agg(
            violation_records=("permitNumber", "size"),
            repeat_violations=("isRepeat", "sum"),
            priority_violations=("class", lambda s: (s == "Priority").sum()),
            corrected_onsite=("isCorrected", "sum"),
        )
        .query("violation_records >= 20")
        .sort_values(["repeat_violations", "violation_records"], ascending=[False, False])
        .head(25)
        .reset_index()
    )

    return {
        "overview": overview,
        "district_profiles": district_profiles,
        "facility_type_profiles": facility_type_profiles,
        "annual_trends": annual_trends,
        "repeat_offenders": repeat_offenders,
    }


def save_tables(results: dict[str, pd.DataFrame | dict[str, float | int | str]]) -> None:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    for key in ["district_profiles", "facility_type_profiles", "annual_trends", "repeat_offenders"]:
        table = results[key]
        assert isinstance(table, pd.DataFrame)
        table.to_csv(TABLES_DIR / f"{key}.csv", index=False)

    overview = pd.DataFrame([results["overview"]])
    overview.to_csv(TABLES_DIR / "overview_metrics.csv", index=False)


def save_figures(results: dict[str, pd.DataFrame | dict[str, float | int | str]]) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    district_profiles = results["district_profiles"]
    facility_type_profiles = results["facility_type_profiles"]
    annual_trends = results["annual_trends"]
    assert isinstance(district_profiles, pd.DataFrame)
    assert isinstance(facility_type_profiles, pd.DataFrame)
    assert isinstance(annual_trends, pd.DataFrame)

    plt.style.use("seaborn-v0_8-whitegrid")

    top_districts = district_profiles.head(12).sort_values("records_per_facility")
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(top_districts["healthDistrict"], top_districts["records_per_facility"], color="#1f77b4")
    ax.set_title("Violation Burden per Facility by Health District")
    ax.set_xlabel("Violation records per unique facility")
    ax.set_ylabel("")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "district-burden-per-facility.png", dpi=200)
    plt.close(fig)

    top_types = facility_type_profiles.head(10).sort_values("priority_share")
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(top_types["permitType"], top_types["priority_share"] * 100, color="#d95f02")
    ax.set_title("Higher-Severity Share by Facility Type")
    ax.set_xlabel("Priority violations (% of violation records)")
    ax.set_ylabel("")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "facility-type-priority-share.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(annual_trends["Year"], annual_trends["violation_records"], marker="o", color="#1b9e77")
    ax.set_title("Recorded Violation Volume by Year")
    ax.set_xlabel("Year")
    ax.set_ylabel("Violation records")
    ax.set_xticks(annual_trends["Year"])
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "annual-violation-trend.png", dpi=200)
    plt.close(fig)


def write_summary(results: dict[str, pd.DataFrame | dict[str, float | int | str]]) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    overview = results["overview"]
    district_profiles = results["district_profiles"]
    facility_type_profiles = results["facility_type_profiles"]
    annual_trends = results["annual_trends"]
    repeat_offenders = results["repeat_offenders"]
    assert isinstance(overview, dict)
    assert isinstance(district_profiles, pd.DataFrame)
    assert isinstance(facility_type_profiles, pd.DataFrame)
    assert isinstance(annual_trends, pd.DataFrame)
    assert isinstance(repeat_offenders, pd.DataFrame)

    top_district = district_profiles.iloc[0]
    top_type = facility_type_profiles.iloc[0]
    repeat_leader = repeat_offenders.iloc[0]

    summary = f"""# Virginia Food Inspection Analysis Summary

## Framing
This project profiles where food-safety violation burden is most concentrated across Virginia's reported food facility violation records from {overview['date_min']} through {overview['date_max']}. The emphasis is on severity mix, repeat patterns, and on-site correction behavior rather than causal claims.

## Scope
- {overview['violation_records']:,} violation records across {overview['facilities']:,} facilities and {overview['districts']} health districts.
- Routine inspections account for {overview['routine_share']:.1%} of records in the dataset.
- Priority violations represent {overview['priority_share']:.1%} of all violation records.
- Repeat violations appear on {overview['repeat_share']:.1%} of records, while {overview['corrected_share']:.1%} were marked corrected on site.

## Findings
1. **Violation burden is uneven across districts.** {top_district['healthDistrict']} has the highest observed burden at {top_district['records_per_facility']:.1f} violation records per facility, indicating a much heavier recorded violation load than districts near the statewide middle.
2. **Facility mix matters.** Among facility types with at least 1,000 recorded violations, {top_type['permitType']} shows the highest Priority share at {top_type['priority_share']:.1%}. That makes it a stronger severity signal than simply ranking by raw volume alone.
3. **Repeat issues are concentrated in a relatively small set of facilities.** The highest-repeat facility in the current table, {repeat_leader['permitName']}, logged {int(repeat_leader['repeat_violations'])} repeat-coded violations across {int(repeat_leader['violation_records'])} total records.
4. **Time trends need careful interpretation.** Recorded volume rises from 2022 to 2024, but 2025 is a partial year. Repeat-coded violations also drop to zero in 2025, which likely reflects a coding or reporting artifact rather than a real elimination of repeat issues.

## Limitations
- The dataset is a record of violations, not a full census of all inspection outcomes. Facilities with zero cited violations are not fully represented in the same way.
- District and facility comparisons are descriptive. They are not adjusted for inspection staffing, inspection frequency, or underlying establishment counts outside the observed facility universe.
- 2025 is year-to-date, so it should not be compared directly to full prior years without normalization.
"""

    (REPORTS_DIR / "analysis_summary.md").write_text(summary, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate portfolio analysis assets from the processed inspection dataset.")
    parser.add_argument("--input", type=Path, default=None, help="Optional parquet input path.")
    args = parser.parse_args()

    source = resolve_input(args.input)
    dataset = load_dataset(source)
    results = summarise_data(dataset)
    save_tables(results)
    save_figures(results)
    write_summary(results)
    print(f"Generated analysis assets from {source}")


if __name__ == "__main__":
    main()
