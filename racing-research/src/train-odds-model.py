import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

source = Path(sys.argv[1])
groups = defaultdict(list)
with source.open(encoding="utf-8-sig", newline="") as file:
    for row in csv.DictReader(file):
        groups[(row["race_date"], row["venue_code"], row["race_no"])].append(row)
clean = []
excluded = 0
for key, rows in sorted(groups.items()):
    runners = []
    for row in rows:
        if row["placing"].upper() in ("WV", "WV-A", "SCR"):
            continue
        try:
            odds = float(row["win_odds"])
            if odds <= 0 or not math.isfinite(odds):
                raise ValueError()
        except ValueError:
            break
        runners.append((math.log(odds), row["placing"] == "1"))
    else:
        if len(runners) >= 2 and sum(winner for _, winner in runners) == 1:
            clean.append((key, runners))
            continue
    excluded += 1

dates = sorted({key[0] for key, _ in clean})
cutoff = dates[int(len(dates) * 0.8)]
train = [r for key, r in clean if key[0] < cutoff]
test = [(key, r) for key, r in clean if key[0] >= cutoff]


def probabilities(runners, beta):
    scores = [-beta * log_odds for log_odds, _ in runners]
    largest = max(scores)
    values = [math.exp(score - largest) for score in scores]
    return [value / sum(values) for value in values]


def derivative(beta, races):
    total = 0
    for runners in races:
        probs = probabilities(runners, beta)
        total += sum(log_odds for log_odds, winner in runners if winner)
        total -= sum(p * log_odds for p, (log_odds, _) in zip(probs, runners))
    return total


def fit(races):
    left, right = 0.0, 8.0
    for _ in range(60):
        mid = (left + right) / 2
        if derivative(mid, races) < 0:
            left = mid
        else:
            right = mid
    return (left + right) / 2


def metrics(races, beta):
    losses, correct = [], 0
    for _, runners in races:
        probs = probabilities(runners, beta)
        winner = next(i for i, (_, won) in enumerate(runners) if won)
        losses.append(-math.log(max(probs[winner], 1e-15)))
        pick = max(range(len(probs)), key=lambda i: probs[i])
        correct += pick == winner
    return {"races": len(races), "winner_accuracy": correct / len(races),
            "race_log_loss": sum(losses) / len(losses)}


beta = fit(train)
evaluation = {"source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
              "usable_races": len(clean), "excluded_races": excluded,
              "first_date": dates[0], "last_date": dates[-1], "test_start": cutoff,
              "training_races": len(train), "training_beta": beta,
              "test": metrics(test, beta), "market_test": metrics(test, 1.0),
              "happy_valley_test": metrics([(k, r) for k, r in test if k[1] == "HV"], beta)}
model = {"type": "race_conditional_logit", "beta": fit([r for _, r in clean]),
         "formula": "p_i = exp(-beta*log(win_odds_i))/sum_j(exp(-beta*log(win_odds_j)))",
         "training_races": len(clean), "historical_odds": "results-page closing Win odds",
         "evaluation": evaluation}
folder = Path(__file__).resolve().parent
(folder / "odds-only-model.json").write_text(json.dumps(model, indent=2), encoding="utf-8")
print(json.dumps(model, indent=2))
