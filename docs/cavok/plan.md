# Plan

Version 2 · 2026-11-16

## Direction

Build **Cavok**, a risk scorer for pull requests, first, prove it against real history, then rebuild Shipyard as a thin control plane on top of it.

The scorer answers: how much review does this change need, and from whom? Shipyard stops being the CI and keeps what nothing else does: decomposing goals, assigning agents, deciding how much autonomy each change gets, and the operator UI.

## Decisions made

| Decision | Choice |
|---|---|
| Forge | GitHub only at first, behind a `Forge` interface so others can be added |
| Accountability | The human author is responsible. Agent use is a property of the change |
| Order | Scorer first. The control plane waits for the Phase 1 gate |
| Calibration data | `PlaybyCourt/platform`, strictly read-only. Two more repos still needed |
| GitHub Action / App | Not yet. Shadow mode runs locally from the CLI |
| Name | **Cavok** for the scorer; Shipyard for the control plane |
| Where the scorer lives | A separate package in this repo (`packages/cavok/`) until it has its first external user |
| Language | English for all code, docs and artifacts |
| Licence | Open source. Exact licence still open |

## Phases

```mermaid
flowchart LR
  P0[0 · Clean house] --> P1[1 · Calibration experiment]
  P1 -->|go| P2[2 · Scorer core]
  P1 -->|no-go| X[Stop or rethink]
  P2 --> P3[3 · Local shadow mode]
  P3 --> P4[4 · Decisions, plans, evidence]
  P4 --> P5[5 · Shipyard v2 control plane]
```

### Phase 0 · Clean house — done

- Merged `feature/leases-worktrees-agents` into `main`; removed 14 stale `worktree-agent-*` branches
- Lint clean (was 83 errors); test suite kept offline
- Fixed the three legacy scorer bugs: validation signals dropped before scoring, root-level sensitive paths not matched, affected services never passed in
- A task is marked completed only after its branch merged; approvals stay blocked when the merge fails

**Gate:** `main` current, tests and lint green. Met.

### Phase 1 · Calibration experiment — decides everything

- Extractor: GitHub history into a local SQLite dataset (read-only)
- Outcome labels: defect and friction
- Signals computed as of each PR's open date
- Formula v0, logistic fit, evaluation against the size-only baseline
- Report: calibration curves, lift, coefficients, worst misses

**Gate (go / no-go):** the top 20% of PRs by score hold at least half of the bad outcomes, and the scorer beats the baseline on every repo tested. Thresholds are agreed before looking at results. See [calibration.md](calibration.md).

### Phase 2 · Cavok core

- Pure library grown from `src/trust`, with no imports from the rest of Shipyard
- Policy in YAML: areas, hard rules, decision matrix, evidence ladder
- Explained output: reasons, missing evidence, suggested reviewers
- CLI: `cavok init` (load history), `cavok score` (one PR), `cavok calibrate` (dry run and report)

**Gate:** reproduces the Phase 1 results from the CLI on a fresh repo with no code changes.

### Phase 3 · Local shadow mode

- A CLI command scores open and recently merged PRs through the API and writes a local report
- Nothing is installed in or posted to the target repo
- Records what the scorer would have decided and what happened afterwards
- `Forge` interface with GitHub as the first implementation

**Gate:** several weeks on a real repo with calibration holding on new PRs, and reviewers who read the reports saying the calls are useful.

### Phase 4 · Decisions, plans and evidence

- Delivery into the PR: required check and review requests to people with history in the area. This is where an Action or App is decided
- Auto-approval of the lowest tier where repo policy allows it
- PR template with machine-readable plan and evidence sections
- Plan–diff alignment check, starting from `src/llm/alignment.py`
- Scheduled recalibration and a warning when the model degrades

**Gate:** one team runs it as a required check and review time drops without defects rising.

### Phase 5 · Shipyard v2, the control plane

- Task = branch + pull request; agents deliver with `git push`, from a laptop or the cloud
- Validation runs in CI; Shipyard reads results by webhook
- The scorer decides the autonomy of each change. The accountable person is whoever launched the goal or approved the plan
- A real reviewer agent, merge queue, and an existing agent harness in place of the custom loop
- Removed: `sandbox/`, `coordination/`, server-side validation runners, server-side worktrees

**Gate:** one full project end to end on a real GitHub repo with agents running off the server machine.

## Technology

Short answer: keep Python, change the structure around it.

### What stays

| Choice | Why |
|---|---|
| **Python 3.11+** | The hard part of this product is modelling and statistics, and that ecosystem is Python. Rewriting in Go or TypeScript would cost months and buy nothing the product needs now |
| **Pydantic v2** | Already used throughout; right tool for policy and signal schemas |
| **FastAPI** | Fine for the control plane and, later, for webhooks |
| **OpenRouter** | LLM gateway for the alignment check and agents |
| **pytest + ruff** | Working and green |

### What I would add for the scorer

| Choice | Why |
|---|---|
| **Separate package** (`packages/cavok/`, own `pyproject.toml`) | Enforces zero dependency on Shipyard; makes extraction trivial later |
| **Minimal core dependencies** (pydantic, pyyaml) | A scorer that gates merges must be easy to audit and install |
| **Calibration extras** (pandas, statsmodels or scikit-learn) | Optional install; statsmodels gives readable coefficients with confidence intervals |
| **SQLite for the history dataset** | Standard library, one file, enough for tens of thousands of PRs. DuckDB if analytical queries get slow |
| **GitHub REST + GraphQL over httpx**, GET only | Read-only by construction for the extractor |
| **uv** for environments and packaging | Fast, and handles a multi-package repo cleanly |

### What I would change later, not now

| Today | Later, if this becomes a product |
|---|---|
| SQLite rows holding JSON blobs | Postgres with a real schema and migrations once there are multiple users |
| Leases, freeze and bans in memory | Persisted state |
| One 4,186-line HTML file as the UI | A real frontend, only when the UI becomes a selling point |
| Custom five-tool agent loop | An existing agent harness running in containers |
| Pipeline run inside the HTTP request | A job queue |

### What I would not do

- **Rewrite in another language.** TypeScript only becomes attractive if a GitHub App turns out to be the main delivery channel, and that decision is deferred to Phase 4.
- **Reach for a complex model.** Logistic regression first. See [risk-model.md](risk-model.md).

## Risks

| Risk | How it is handled |
|---|---|
| The score does not beat diff size | Phase 1 gate. Stop or rethink before building |
| What calibrates on one repo fails on another | Test on repos from different teams; calibrate per repo |
| Perceived as surveillance | Facts about the change, no rankings, local data, open formula |
| People optimise for the score | High weight only for verifiable evidence; recalibrate against outcomes |
| Agent use cannot be detected | Used only where declared or signed; the model does not depend on it |
| Something similar already exists | Survey rule-based PR routing and AI review tools before Phase 2. Not yet verified |
| Side-project time | Each phase is independently useful and ends at a gate |

## Open decisions

1. Two more calibration repos, from different teams.
2. The go / no-go thresholds for Phase 1.
3. Licence.
4. A GitHub organisation name: `cavok` is free on PyPI, npm and crates.io (checked 2026-11-16), but the GitHub user `cavok` is taken. Trademarks not checked; aviation companies use the name.
