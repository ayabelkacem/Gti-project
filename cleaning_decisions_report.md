# Cleaning Decisions Report

This document records the cleaning rules applied to the uploaded dataset and the reason for each rule.

## Cleaning rule used

I did **not drop whole rows** during cleaning. Instead, I converted values outside the accepted range to `NA` so the row could still be used if the other fields were valid.

This was done because the project uses monthly collaborator records, and a single bad metric value should not automatically delete the entire observation.

## Bounds applied

- `ASSIDUITE`: accepted range `0 < x < 120`
- `PROD`: accepted range `0 < x < 120`
- `QUAL`: accepted range `-300 < x < 100`
- `DEPASS`: accepted range `-100 < x < 100`

## Values nulled by field

These are the counts of values that were outside the accepted range and were therefore set to `NA`:

- `ASSIDUITE`: 81 values nulled
- `PROD`: 34 values nulled
- `QUAL`: 1,078 values nulled
- `DEPASS`: 1,122 values nulled

## Why these bounds were used

- `ASSIDUITE` and `PROD` are treated as percentage-like or bounded performance measures, so values at or below 0 or at/above 120 are not plausible in the project context.
- `QUAL` can be negative in this dataset, but extremely large positive or negative values are likely encoding, scaling, or entry errors. The chosen range keeps values in a defensible project-relevant band.
- `DEPASS` should also remain in a limited range; very large absolute values are not realistic and were treated as invalid.

## Outcome

- Total rows in the file: 1,679
- Rows removed during cleaning: 0
- Values nulled: replaced only where a field was outside its accepted bounds
- Cleaned file produced: `results_cleaned.xlsx`
- GPI recalculated afterward: `results_cleaned_with_gpi.xlsx`

## Notes for defense

The important point is that the cleaning was **conservative**: I preserved records whenever possible and only nulled suspicious metric values. That is easier to defend than deleting rows, because it avoids throwing away otherwise usable collaborator-month observations.
