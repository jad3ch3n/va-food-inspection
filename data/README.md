# Data Notes

Raw source spreadsheets are intentionally excluded from git because of file size.

Expected layout:

- `data/raw/`: source Excel files named `Food_Facility_Inspection_Violations_*.xlsx`
- `data/interim/`: optional scratch outputs during development
- `data/processed/`: rebuilt local outputs such as `va_food_inspections.parquet`

To rebuild the processed dataset locally, run:

```bash
python scripts/build_dataset.py --output data/processed/va_food_inspections.parquet --csv-output data/processed/va_food_inspections.csv
```
