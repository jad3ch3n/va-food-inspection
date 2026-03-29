from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIRS = [PROJECT_ROOT / "data" / "raw", PROJECT_ROOT / "data"]
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "processed" / "va_food_inspections.parquet"


def find_raw_files() -> list[Path]:
    files: list[Path] = []
    for directory in RAW_DIRS:
        if not directory.exists():
            continue
        files.extend(sorted(directory.glob("Food_Facility_Inspection_Violations_*.xlsx")))

    unique_files: list[Path] = []
    seen: set[Path] = set()
    for path in files:
        resolved = path.resolve()
        if resolved not in seen:
            unique_files.append(path)
            seen.add(resolved)
    return unique_files


def clean_strings(df: pd.DataFrame) -> pd.DataFrame:
    for column in df.select_dtypes(include="object").columns:
        df[column] = df[column].astype("string").str.strip()
        df.loc[df[column].isin(["", "nan", "None", "<NA>"]), column] = pd.NA
    return df


def build_dataset(files: list[Path]) -> pd.DataFrame:
    frames = [pd.read_excel(path) for path in files]
    df = pd.concat(frames, ignore_index=True)
    df = clean_strings(df)

    if "InspectionDate" in df.columns:
        df["InspectionDate"] = pd.to_datetime(df["InspectionDate"], errors="coerce")
        df["Year"] = df["InspectionDate"].dt.year

    if "facilityRiskRating" in df.columns:
        df["facilityRiskRating"] = pd.to_numeric(df["facilityRiskRating"], errors="coerce")

    if "Zip" in df.columns:
        df["Zip"] = (
            df["Zip"]
            .astype("string")
            .str.extract(r"(\d{5})", expand=False)
            .astype("string")
        )

    if "class" in df.columns:
        df["class"] = df["class"].str.replace(r"\s+", " ", regex=True).str.title()
        df["class"] = df["class"].replace(
            {
                "Priority Foundation": "Priority Foundation",
                "Priority": "Priority",
                "Core": "Core",
            }
        )
        df.loc[~df["class"].isin(["Priority", "Priority Foundation", "Core"]), "class"] = pd.NA

    for column in ["permitType", "status", "healthDistrict", "program", "purpose"]:
        if column in df.columns:
            df[column] = df[column].str.replace(r"\s+", " ", regex=True).str.title()

    violation_type = df.get("violationType", pd.Series(index=df.index, dtype="string")).fillna("")
    df["isRepeat"] = violation_type.str.contains("Repeat", case=False, na=False)
    df["isCorrected"] = violation_type.str.contains("COS", case=False, na=False)
    df["isPriority"] = df.get("class", pd.Series(index=df.index, dtype="string")).eq("Priority")

    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the cleaned Virginia food inspection dataset.")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output parquet file path.",
    )
    parser.add_argument(
        "--csv-output",
        type=Path,
        default=None,
        help="Optional CSV output path.",
    )
    args = parser.parse_args()

    raw_files = find_raw_files()
    if not raw_files:
        raise FileNotFoundError(
            "No Excel source files found. Expected files named "
            "'Food_Facility_Inspection_Violations_*.xlsx' in data/raw or data/."
        )

    dataset = build_dataset(raw_files)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_parquet(args.output, index=False)

    if args.csv_output:
        args.csv_output.parent.mkdir(parents=True, exist_ok=True)
        dataset.to_csv(args.csv_output, index=False)

    print(f"Wrote {len(dataset):,} rows to {args.output}")


if __name__ == "__main__":
    main()
