"""
Alert Score Pipeline
Loads SIEM alert risk scores from a CSV, drops corrupt or out-of-range rows,
prints summary statistics, finds the longest run of a repeated score (an
"alert storm"), applies an analyst adjustment capped at 100, and saves the
adjusted scores.
"""


# ---------------------------------------------------------------------------
# main(): run the pipeline in order: load, stats, streak, adjust, save.
# ---------------------------------------------------------------------------
def main():
    filename = input("Enter file name: ")
    scores = load_alert_scores(filename)
    calculate_statistics(scores)
    find_longest_streak(scores)
    apply_adjustment(scores)
    save_scores(scores)
    print("Success! Scores saved to adjusted_scores.txt")


# ---------------------------------------------------------------------------
# load_alert_scores(): read host,score lines; keep numeric scores from 0 to
# 100; skip bad rows; return [] if the file is missing.
# ---------------------------------------------------------------------------
def load_alert_scores(filename):
    try:
        infile = open(filename,'r')
        scores = []
        for line in infile:
            parts = line.strip().split(",")
            try:
                score = float(parts[1])
            except ValueError as e:
                continue
            if 0 <= score <= 100:
                scores.append(score)
        infile.close()
        return scores
    except FileNotFoundError as e:
        return []


# ---------------------------------------------------------------------------
# calculate_statistics(): print count, mean, highest, lowest, and mode
# (most common score; the first one seen wins a tie).
# ---------------------------------------------------------------------------
def calculate_statistics(scores):
    if scores == []:
        print("No scores provided")
        return scores
    count = len(scores)
    mean = sum(scores)/len(scores)
    highest = max(scores)
    lowest = min(scores)
    best = scores[0]
    best_count = 0
    for score in scores:
        n = scores.count(score)
        if n > best_count:
            best = score
            best_count = n
    print("Count:", count)
    print(f"Average score is {mean:.2f}")
    print(f"Highest score is {highest:.2f}")
    print(f"Lowest score is {lowest:.2f}")
    print(f"Best score is {best:.2f}")

    return scores


# ---------------------------------------------------------------------------
# find_longest_streak(): track the current run and the best run of the same
# score back-to-back; print the winning score and its length.
# ---------------------------------------------------------------------------
def find_longest_streak(scores):
    if scores == []:
        print("No scores provided")
        return scores

    current_score = scores[0]
    current_count = 1
    best_score = scores[0]
    best_count = 1

    for i in range(1, len(scores)):
        if scores[i] == current_score:
            current_count += 1
        else:
            current_score = scores[i]
            current_count = 1
        if current_count > best_count:
            best_score = current_score
            best_count = current_count
    print("Best score is", best_score)
    print("Best count is", best_count)


# ---------------------------------------------------------------------------
# apply_adjustment(): ask for an amount, reject non-numbers and negatives,
# add it to every score in place, and cap each score at 100.
# ---------------------------------------------------------------------------
def apply_adjustment(scores):
    try:
        amount = float(input("Enter the adjustment amount: "))
    except ValueError:
        print("Incorrect Line format")
        return scores
    if amount < 0:
        print("Invalid number")
        return scores
    for i in range(len(scores)):
        scores[i] = scores[i] + amount
        if scores[i] > 100:
            scores[i] = 100.0
    print("Success!")


# ---------------------------------------------------------------------------
# save_scores(): write a header, then one adjusted score per line.
# ---------------------------------------------------------------------------
def save_scores(scores):
    with open("adjusted_scores.txt", "w") as outfile:
        outfile.write("Adjusted Scores:\n")
        for score in scores:
            outfile.write(str(score) + "\n")


# ---------------------------------------------------------------------------
# Entry point (guarded so the tests can import this file).
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    main()