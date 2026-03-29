# Virginia Food Inspection Analysis Summary

## Framing
This project profiles where food-safety violation burden is most concentrated across Virginia's reported food facility violation records from 2022-01-03 through 2025-07-23. The emphasis is on severity mix, repeat patterns, and on-site correction behavior rather than causal claims.

## Scope
- 354,270 violation records across 27,340 facilities and 33 health districts.
- Routine inspections account for 87.8% of records in the dataset.
- Priority violations represent 22.9% of all violation records.
- Repeat violations appear on 8.1% of records, while 41.1% were marked corrected on site.

## Findings
1. **Violation burden is uneven across districts.** Henrico has the highest observed burden at 23.5 violation records per facility, indicating a much heavier recorded violation load than districts near the statewide middle.
2. **Facility mix matters.** Among facility types with at least 1,000 recorded violations, Hospital Food Service shows the highest Priority share at 29.1%. That makes it a stronger severity signal than simply ranking by raw volume alone.
3. **Repeat issues are concentrated in a relatively small set of facilities.** The highest-repeat facility in the current table, Pit Stop Pasta & Grill, logged 87 repeat-coded violations across 235 total records.
4. **Time trends need careful interpretation.** Recorded volume rises from 2022 to 2024, but 2025 is a partial year. Repeat-coded violations also drop to zero in 2025, which likely reflects a coding or reporting artifact rather than a real elimination of repeat issues.

## Limitations
- The dataset is a record of violations, not a full census of all inspection outcomes. Facilities with zero cited violations are not fully represented in the same way.
- District and facility comparisons are descriptive. They are not adjusted for inspection staffing, inspection frequency, or underlying establishment counts outside the observed facility universe.
- 2025 is year-to-date, so it should not be compared directly to full prior years without normalization.
