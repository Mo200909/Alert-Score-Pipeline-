# Alert Score Pipeline

A small Python tool for a first pass over SIEM alert risk scores. It cleans a raw score export, summarizes it, spots **alert storms** (the same score firing back-to-back), applies an analyst's adjustment, and saves the result.

## Features

- Loads `host,risk_score` lines from a CSV
- Drops corrupt rows: non-numeric scores and scores outside 0–100
- Prints count, mean, highest, lowest, and the most common score (2 decimals)
- Finds the longest run of one score repeated back-to-back
- Applies an analyst adjustment to every score, capped at 100; rejects non-numeric or negative input without changing anything
- Saves the adjusted scores to `adjusted_scores.txt`
- 17 automated tests (`unittest`)

## Quick start

```bash
python alert_score_pipeline.py       # run interactively
python -m unittest -v                # run the 17 tests
```

## Example

Input (`alerts.csv`, 14 rows, 4 of them invalid):

```
web-01,90.0
web-01,90.0
db-01,-10.0        <- out of range, dropped
web-01,90.0
mail-01,105.0      <- out of range, dropped
vpn-01,85.0
fw-01,abc          <- non-numeric, dropped
vpn-01,85.0
dc-01,80.0
ids-01,score       <- non-numeric, dropped
web-02,65.0
dc-01,100.0
printer-01,40.0
dns-01,78.0
```

Session (adjustment of 5):

```
Enter file name: alerts.csv
Count: 10
Average score is 80.30
Highest score is 100.00
Lowest score is 40.00
Best score is 90.00
Best score is 90.0
Best count is 3
Enter the adjustment amount: 5
Success!
Success! Scores saved to adjusted_scores.txt
```

The first "Best score" is the most common score; the second block is the longest streak: `90.0` fired 3 times in a row.

Output (`adjusted_scores.txt`):

```
Adjusted Scores:
95.0
95.0
95.0
90.0
90.0
85.0
70.0
100.0
45.0
83.0
```

`100.0 + 5` is capped at `100.0`.

## Design

| Function | Responsibility |
|---|---|
| `load_alert_scores()` | Parse the CSV, skip bad rows, return `[]` if the file is missing |
| `calculate_statistics()` | Count, mean, highest, lowest, mode |
| `find_longest_streak()` | Track the current run and the best run in one pass |
| `apply_adjustment()` | Validate input, add to each score in place, cap at 100 |
| `save_scores()` | Write a header and one score per line (`with open`) |
| `main()` | Run the steps in order |

## Limitations

- A line with no comma (for example a blank line) raises `IndexError`, because only `ValueError` is caught per row.
- A missing file is treated as "no scores": the program still asks for an adjustment and saves an empty file.
- Scores only; host names are read but not used in the analysis.
- The streak counts identical scores, not identical hosts.

## Next steps

- Catch `IndexError` alongside `ValueError` when parsing rows
- Stop early when no scores are loaded
- Group streaks by host to detect a single host flooding alerts
- Read Wazuh alert JSON instead of a 2-column CSV

## Build note

The project spec, test suite, and sample data were AI-generated. The implementation is hand-written, with AI debugging feedback; final output formatting (decimal places, print order, `100.0` cap) was applied with AI help.
