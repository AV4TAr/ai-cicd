# Risk Model

How Cavok turns the signals on a pull request into a review prescription.

## Why not a weighted sum

The legacy scorer (`src/trust/scorer.py`) averages five factors with fixed weights. An average lets a safe factor cancel a dangerous one: a tiny diff in payments code by someone who has never worked there scores about the same as a medium diff in a README. The weights were also guesses, never checked against outcomes.

The new model separates two questions and never averages them together.

- **Likelihood:** how probable is a bad outcome?
- **Impact:** how much does it hurt if it happens?

```mermaid
flowchart LR
  S[PR signals] --> R{Hard rules}
  S --> L[Likelihood of a bad outcome]
  S --> I[Impact of the area]
  R -->|set a floor| M[Decision matrix]
  L --> M
  I --> M
  M --> P[Prescription: who reviews, what is missing]
  P --> O[Outcome: clean merge, bounce, fix, revert]
  O -.->|periodic recalibration| L
```

## Signals

### Likelihood: signals that raise it

| Signal | Source |
|---|---|
| Size and spread of the change (lines, files, directories) | Diff |
| Touches hotspots (files with a history of fixes) | Git history |
| Kind of change: migration, config, dependency bump, generated code | Diff, paths |
| Low author familiarity with the touched area | PR and review history |
| Author's recent bounces in the area | Review history |
| Agent-assisted, where declared | PR template, commit trailers |

### Likelihood: signals that lower it

| Signal | Source |
|---|---|
| CI green on the head commit | CI |
| Coverage of the changed lines | CI |
| New or changed tests that exercise the change | Diff, CI |
| Plan aligned with the diff | Plan–diff alignment check |
| Plan approved by an owner before the code | PR history |

Mitigating signals can lower likelihood. They can never lower impact.

### Impact

| Signal | Source |
|---|---|
| Criticality of the area (payments, auth, infra, data) | Policy file, CODEOWNERS |
| How much code depends on what was touched | Import graph |
| Reversibility: a data migration cannot be rolled back like a feature flag | Kind of change |

## The interaction that matters most

An engineer with no history in `payments/` uses an agent to change refund logic. Each fact alone is ordinary. Together they are the case reviewers worry about.

The model treats **unfamiliar author × critical area** as its own term, not as two independent addends. Phase 1 tests whether that interaction predicts outcomes better than the two signals separately.

## The formula

Version 0 is written by hand so every term has a stated reason. It is then fitted to history with **logistic regression**:

```
logit(likelihood) = b0 + Σ wi·xi + w_int·(unfamiliarity × area_criticality)
```

Logistic regression is chosen on purpose. The coefficients can be read, explained and challenged, which is a condition for a team to accept a check that gates its merges. A more complex model is only justified if it clearly beats this one in calibration, and it would still need per-PR explanations.

Time of day, a factor in the legacy scorer, is dropped. With agents working around the clock it says nothing about the change.

## Hard rules

Hard rules set a floor on the review tier. The score can raise the tier above the floor but never go below it. Examples:

- Deletes or disables tests → domain reviewer at minimum
- Touches secrets, CI configuration or deployment config → domain reviewer plus evidence
- Data migration → domain reviewer plus approved plan

## The decision matrix

Likelihood is cut into bands and impact into tiers. The cell is the prescription.

| Likelihood ↓ / Impact → | Low | Medium | Critical |
|---|---|---|---|
| **Low** | Auto | 1 reviewer | Domain reviewer |
| **Medium** | 1 reviewer | Domain reviewer | Domain reviewer + evidence |
| **High** | Domain reviewer | Domain reviewer + evidence | Domain reviewer + evidence + approved plan |

The band thresholds come out of calibration. The matrix itself is policy: each repo can tighten or relax it.

## Policy lives in the repo

Areas, hard rules, the matrix and the evidence ladder live in one YAML file inside the repository. It is versioned and reviewed like any other change, so the rules that gate merges are never a black box.

## Output

The scorer never returns only a number. It returns:

- the review tier and the reasons, as plain facts about the change
- what evidence is missing and which tier it would unlock (see [evidence-ladder.md](evidence-ladder.md))
- suggested reviewers with recent history in the area
