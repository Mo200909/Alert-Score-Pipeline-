# Alert Score Pipeline

Loads SIEM alert risk scores (`alerts.csv`) and drops corrupt or out-of-range rows. It then prints summary statistics, finds the longest "alert storm" (the same score repeated back-to-back), applies an analyst-entered adjustment capped at 100, and saves the results to `adjusted_scores.txt`.

## Run it

```bash
python alert_score_pipeline.py       # interactive
python -m unittest -v                # 17 auto-tests
```

## Sample run

```
Enter file name: alerts.csv
Count: 10
Mean: 80.30
Highest: 100.00
Lowest: 40.00
Mode: 90.00
The score of 90.0 has the highest streak of 3 times in a row.
Enter the adjustment amount: 5
The scores were successfully adjusted!
Scores saved to file!
```

## Concepts covered (IST 140 Final, Part 2)

- Nested `try/except`: `FileNotFoundError` around the file, `ValueError` around each line
- Filtering with a range check (`0.0 <= x <= 100.0`)
- Count, mean, max, min, and mode, computed by hand
- Streak tracking with 4 variables (current score, current count, best score, best count)
- Validating user input: non-numeric input vs. negative input
- Changing a list in place through its indexes, with a cap at 100
- `with open()` for writing

## Traps the tests catch

- A streak at the very **end** of the list
- `for s in scores: s += x` doesn't change the list
- A mode tie: the first value seen wins
- Negative adjustment: print an error and change nothing
