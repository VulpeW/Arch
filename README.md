# EquiScope · Happy Valley Market Replay

## [▶ Launch the interactive demo](https://vulpew.github.io/Arch/)

Press **Play** to see Danica’s Choice draw level with Savvy Brilliant at **22:46:55 HKT** and take the market lead 25 seconds later. The replay opens just before the turn in Race 9.

[![Open the Happy Valley replay showing the final minutes of Race 9](docs/preview.png)](https://vulpew.github.io/Arch/)

Explore all nine races from 18 November 2026. Drag across the chart, use the slider’s arrow keys to step through observations, or select a runner to isolate its line. Choose **Full session** to see gaps in collection. Playback ranges from 1× to 300×.

The replay converts each recorded win price into a share of the total inverse odds. It tracks changes in market expectations independently of the fitted model below. The last complete pre-race observation sets the end of each replay. Race 5 coverage ends about 30 minutes early.

[Replay source](docs/) · [Data preparation](racing-research/src/build-replay.py) · [Download the research archive](racing-research/data-and-process.zip)

To run offline, open `docs/index.html` in a browser. To regenerate the replay data, run `python racing-research/src/build-replay.py` from the repository root.

## Real-time sports data and probability modelling

This project studies how to collect changing public sports data reliably, reconcile independent observations, and turn market-implied information into reproducible probability forecasts. Public Hong Kong racing records serve as a real-world dataset for exploring browser/API collection, missing-data detection, chronological validation and fault-tolerant cloud execution. AI assistance was used to develop and review the workflow.

## Research purpose — no gambling service

The purpose is data engineering and statistical learning. This repository is not a gambling product, does not accept or place wagers, and does not provide betting advice or encourage gambling. References to odds and archived selection fields describe the source data and experimental outputs; they are not recommendations to stake money. The project makes no claim of profitable wagering or a financial advantage over the market.

## Model size and capacity

The predictive model is a lightweight race-conditional logit with **one learned scalar parameter**, beta. It uses **one input feature per runner**, the logarithm of the displayed win odds, and normalizes scores within each race:

```text
p_i = odds_i^(-beta) / sum_j(odds_j^(-beta))
```

It is not a neural network or a trained language model. It has no hidden layers or runner-specific learned weights. Training starts from 12,433 runner records across 983 races, retains 972 valid races, uses 775 for development and 197 for chronological holdout evaluation, then refits beta on all 972 usable races. The saved parameter/evaluation JSON is under 2 KB. Because beta is positive, the model preserves the inverse-odds ranking: its capacity is to adjust probability concentration, rather than learn a new ordering of horses. It does not model horse form, jockey skill, track conditions or causal effects independently.

## Included materials

- Timestamped observations from November 18 and 22, 2026, including independent backup samples and reconciliation diagnostics.
- Historical runner-level training data, Python training code, fitted parameters and chronological evaluation results.
- Nine November 25 prediction snapshots, the starting roster, combined predictions and execution logs.
- Browser/API collection scripts and archived cloud workflow definitions.
- Technical process notes, data limitations and a file integrity manifest.

## Model and results

The race-conditional model assigns probability proportional to win odds raised to minus beta. The final fitted beta is 1.05661267746259 across 972 usable races. A chronological holdout of 197 races achieved 27.92% winner accuracy, identical to the normalized inverse-odds baseline. Model log loss was 2.06654 versus 2.06645 for the baseline: this experiment does not demonstrate an improvement over market odds.

Closing historical odds were used for training, while live predictions use earlier prices. This timing mismatch limits interpretation. The nine saved live predictions are a small demonstration, not evidence of profitable betting. Suggested selections are model outputs; these files do not establish that any wagers were placed.

## Reproduce training

Extract `racing-research/data-and-process.zip` and run this command in the extracted folder with Python 3.10 or later (standard library only).

```sh
python src/train-odds-model.py data/runners.csv
```

The script writes `src/odds-only-model.json`. The original training-data digest is recorded in the model; the public manifest records the released bytes after text normalization. Browser collectors require Node.js, Playwright and Chromium. Backup API collection also requires curl; PDF report generation requires reportlab. Original scripts are date-specific research records. Review dates, paths and dependencies before reuse. Archived workflows are intentionally outside `.github/workflows` and do not schedule new runs.

## Provenance and privacy

Public racing records originate from Hong Kong Jockey Club pages and feeds. Horse, jockey and trainer names are retained as public sporting data. Source rights remain with their owners; no blanket redistribution license is asserted. Automated collection may require checking the source site's current access terms.

Private correspondence, raw chat exports, screenshots, submission records and original binary bundles are excluded. Technical work is documented in `racing-research/docs/process.md`; it is a retrospective summary, not a verbatim chat export. Personal identifiers, private URLs and local filesystem paths are removed from released text. Original records remain private locally. Previously published copies, external clones and cached views cannot be recalled by editing this repository.
