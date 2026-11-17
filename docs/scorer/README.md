# The Scorer

The scorer answers one question for every pull request: **how much review does this change need, and from whom?**

It does not review code. It reads the change, the context around it and the evidence attached to it, and prescribes a level of review. It is being built as a standalone, open-source component. Shipyard's control plane will be its first consumer.

Status: design. Nothing here is built yet beyond the legacy `src/trust` module. See [plan.md](plan.md) for phases and gates.

## Documents

| Document | What it explains |
|---|---|
| [plan.md](plan.md) | The phased plan, the gate at the end of each phase, the technology choices and the open decisions |
| [risk-model.md](risk-model.md) | Likelihood × impact, the signals, hard rules and the decision matrix |
| [evidence-ladder.md](evidence-ladder.md) | How the risk tier sets the evidence required, and how plans count |
| [familiarity-and-accountability.md](familiarity-and-accountability.md) | Who is responsible for a change, and how author history is used without ranking people |
| [calibration.md](calibration.md) | How the model is fitted and tested against real history before it is allowed to decide anything |

## Glossary

| Term | Meaning |
|---|---|
| **Accountable author** | The human who opened the pull request. Responsible for the change whether or not an agent wrote it. |
| **Agent-assisted** | A property of a change: an AI agent produced some or all of it. A signal, not an actor. |
| **As-of scoring** | Scoring a historical PR using only what was known on the day it was opened. |
| **Baseline** | The simplest competing predictor (diff size alone). The scorer must beat it. |
| **Bounce** | A review round that ends in "changes requested". |
| **Calibration** | Fitting the model to a repo's history and checking that predicted risk matches observed outcomes. |
| **Decision matrix** | The table that maps likelihood band and impact tier to a review prescription. |
| **Dry run** | Replaying history through the scorer to see what it would have decided. |
| **Evidence ladder** | The rule that higher risk tiers require more, and more verifiable, evidence. |
| **Familiarity** | How much merged and reviewed work an author has in the area a change touches. A measurable fact. |
| **Forge** | The platform that hosts the repo and its pull requests. GitHub first, behind an interface. |
| **Hard rule** | A policy rule that sets a floor on the review tier, whatever the score says. |
| **Hotspot** | A file with a history of frequent fixes. |
| **Impact** | How much it hurts if a change to this area goes wrong. |
| **Likelihood** | The estimated probability that a change ends in a bad outcome. |
| **Outcome** | What happened after the PR: clean merge, bounce, follow-up fix, revert. |
| **Plan–diff alignment** | Whether the diff does what the attached plan says, and only that. |
| **Prescription** | The scorer's output: who should review, how deep, and what evidence is missing. |
| **Shadow mode** | Running the scorer on live PRs without blocking or posting anything, to compare its calls with what happened. |
