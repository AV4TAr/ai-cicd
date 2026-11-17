# The Evidence Ladder

## The idea

The higher the risk tier of a change, the more evidence it must carry, and the more verifiable that evidence must be. The scorer tells the author exactly what is missing and what adding it would unlock.

This does two jobs:

- **It makes the score actionable.** A bare "risk: high" leaves the author nothing to do. "Add API tests for the refund flow and get the plan approved by a payments owner" does.
- **It keeps friction proportional.** A typo fix needs nothing. A refund-logic change by someone new to payments needs a plan and proof.

```mermaid
flowchart TB
  T0[Auto: CI green] --> T1[1 reviewer: CI green + tests touch the change]
  T1 --> T2[Domain reviewer: + coverage of changed lines]
  T2 --> T3[Domain reviewer + evidence: + integration or API test evidence]
  T3 --> T4[+ approved plan: plan approved by an area owner before review]
```

## Evidence is weighted by how verifiable it is

| Kind | Examples | Weight | Why |
|---|---|---|---|
| **Machine-verifiable** | CI results, coverage of changed lines, new tests that exercise the change, API or integration tests run in CI | High | Produced by the pipeline, hard to fake, tied to a commit |
| **Declared** | Screenshots, screen recordings, manual test notes | Low | Easy to attach something irrelevant or stale; cannot be re-run |

Declared evidence still counts. An LLM check can confirm it relates to the change (does the screenshot show the screen that was modified?). It never substitutes for verifiable evidence at the top tiers.

## Plans

A plan is where the human's judgment is most visible: what will change, why, and what could go wrong. That makes it valuable, with one caveat.

**The existence of a plan proves nothing.** An agent writes one in seconds. Three things about a plan can be verified, and only those count:

| What is checked | How |
|---|---|
| **Plan–diff alignment:** the diff does what the plan says, and only that | LLM check comparing plan and diff; flags scope creep and missing pieces |
| **Approved before the code:** an owner of the area approved the plan first | PR and review timestamps |
| **Names the risks:** rollback, migration, affected data | Structured sections in the PR template |

Reviewing a plan is the cheapest checkpoint there is: a few paragraphs instead of a few hundred lines. For high tiers, plan approval comes before code review.

The existing `src/llm/alignment.py` is the starting point for the alignment check.

## What it looks like

```
HOLD SHORT · Risk: HIGH · needs a reviewer with history in payments/

Why
  · Touches payments/refunds.py (critical area in this repo's policy)
  · The author has no merged PRs or reviews in payments/
  · 412 lines across 9 files; 2 are hotspots
  · Agent-assisted (declared in the PR)

What would lower it to MEDIUM
  · Plan approved by a payments/ owner          missing
  · API tests on the refund flow                missing
  · Coverage of changed lines ≥ 80%             currently 54%

Suggested reviewers: two people with the most recent history in payments/
```

## A limit to be honest about

Repository history contains no plans and no structured evidence. These signals cannot be calibrated against the past. They start as **policy rules** and only gain learned weights once a repo has accumulated its own data.

## Guarding against gaming

- High weight goes only to evidence the pipeline produced.
- Evidence must relate to the changed lines, not just exist.
- Recalibration compares evidence against real outcomes; evidence that stops predicting good outcomes loses weight.
