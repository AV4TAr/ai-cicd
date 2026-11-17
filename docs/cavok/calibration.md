# Calibration

Calibration is the critical phase. A risk score that has not been checked against real outcomes is an opinion with decimals. Nothing the scorer says is allowed to gate a merge until it has passed this.

## Data source and its rules

The first calibration repo is `PlaybyCourt/platform`. **It is production and strictly read-only.**

- Only read operations: GitHub API `GET` requests, or a read-only clone into a directory outside this repo.
- Never push, comment, label, open PRs or issues, or add workflows there.
- Extracted data stays on the local machine under `data/` (gitignored). It is never committed or uploaded.

A second and third repo from different teams are still needed. One repo cannot show whether the model generalises.

## What is extracted

| Entity | Fields |
|---|---|
| Pull requests | author, files, lines, opened/merged dates, labels, description |
| Reviews | reviewer, state (approved, changes requested), timestamps, comment counts |
| Review rounds | number of changes-requested cycles before merge |
| CI | status per head commit |
| After merge | reverts, follow-up commits touching the same lines, hotfix labels |

## Outcomes: what counts as "bad"

Two separate targets, modelled separately.

| Outcome | Definition (starting point) | Character |
|---|---|---|
| **Defect** | Reverted, or a fix touching the same lines within 14 days of merge | Rare and noisy, but the one that matters most |
| **Friction** | Two or more changes-requested rounds | Common, cleaner signal, and costs real review time |

The 14-day window and the two-round threshold are starting points. They are fixed before looking at results and revisited only with a stated reason.

## The dry run

```mermaid
flowchart LR
  H[History, oldest first] --> F[Features as of each PR's open date]
  F --> TR[Fit on older PRs]
  F --> TE[Evaluate on the most recent months]
  TR --> TE
  TE --> R[Report: calibration curve, lift, worst misses]
  B[Baseline: diff size only] --> R
```

Three rules make the result trustworthy:

1. **As-of scoring.** Each PR is scored using only what existed on the day it was opened. An author's familiarity must not include work they did later.
2. **Time split.** Fit on the past, evaluate on the most recent months. Never a random split, which leaks the future into the past.
3. **Beat the baseline.** Diff size alone is a strong predictor. The scorer has to outperform it, or it adds nothing.

## Hypotheses

Stated before the experiment runs.

- **H1.** Author familiarity with the area predicts bounces and defects, controlling for size.
- **H2.** Hotspot files fail again more often.
- **H3.** Agent-assisted changes have a different outcome profile, where they can be identified.
- **H4.** The combined score beats the size-only baseline.
- **H5.** The unfamiliar-author × critical-area interaction adds predictive power beyond the two signals separately.

If H4 fails, the product does not exist in this form, and we know before building it.

## The gate

Proposed, to be agreed before seeing results:

- The top 20% of PRs by score contain at least half of the bad outcomes.
- The scorer beats the baseline on every repo tested.
- Predicted probabilities match observed rates within a stated tolerance across bands.

## What the report contains

- Calibration curve: predicted versus observed rate per band
- Lift over the baseline
- Coefficients, with the sign and size of each signal
- The PRs the model got most wrong, in both directions, for manual reading
- How much review could have been fast-tracked safely

## Shadow mode

After the offline dry run, the scorer runs on live PRs without affecting them.

For now this is **local only**: a CLI command reads open and recently merged PRs through the API and writes a local report. Nothing is installed in the target repo and nothing is posted to it. A GitHub Action or App is a later decision.

## Recalibration

Codebases, teams and tools change. The model is refitted on a schedule, and a drop in calibration raises a warning before anyone trusts a stale model.

## Known limits

- Plans and structured evidence do not exist in history, so those signals cannot be calibrated at first (see [evidence-ladder.md](evidence-ladder.md)).
- Reverts and follow-up fixes miss defects that were never fixed or were fixed elsewhere.
- Agent use is mostly invisible in historical data.
- Results from one repo may not transfer. Calibration is per repo.
