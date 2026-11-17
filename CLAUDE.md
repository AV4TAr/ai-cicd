# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

Shipyard is an AI-native CI/CD pipeline where humans are "air traffic controllers" (set goals and constraints) and agents autonomously implement, test, and deploy code. Every change flows through a 5-stage pipeline regardless of which agent made it.

## Commands

```bash
# Install (editable, with dev + API deps)
pip install -e ".[dev,api]"

# Run all tests (821 tests)
python3 -m pytest tests/

# Run a single test file / single test
python3 -m pytest tests/test_pipeline.py
python3 -m pytest tests/test_pipeline.py::test_function_name -v

# Lint (ruff: E, F, I, W; line length 100)
python3 -m ruff check src/ tests/

# Human operator CLI
python -m src goal create --title "..." --description "..." --priority high
python -m src status
python -m src approve <run_id>

# Run the server (Command Center UI at http://localhost:8001)
SHIPYARD_DB_PATH=data/shipyard.db python3 -m uvicorn src.api.app:create_app --factory --host 0.0.0.0 --port 8001

# End-to-end pipeline test with a real git repo + real validation (no server needed)
python3 scripts/e2e_test.py

# Agent fleet (server must be running on :8001; opens a tmux session)
./agents/launch.sh            # 5 LLM agents: suricata, lagarto, unicornio, rocky, docu
./agents/launch.sh --test     # test_agent.py instead — no LLM / API key needed
./agents/launch.sh --once     # each agent processes one task and exits

# Single agent
python agents/claude_agent.py suricata --profile agents/profiles/backend.yaml [--once]
python agents/test_agent.py rocky
```

Note: `agents/README.md` refers to `claude_agent3.py`; the actual file is `agents/claude_agent.py`.

### Environment Variables

| Variable | Purpose |
|----------|---------|
| `SHIPYARD_DB_PATH` | SQLite database path (e.g. `data/shipyard.db`). Omit for in-memory. Server-side. |
| `OPENROUTER_API_KEY` | Enables LLM-powered goal decomposition (server) and is required by `agents/claude_agent.py` |
| `OPENSANDBOX_SERVER_URL` | URL of an OpenSandbox server for real sandboxed execution |
| `SHIPYARD_URL` | Agent-side: server base URL (default `http://localhost:8001`) |

## Architecture

### Composition Root

`CLIRuntime.from_defaults()` in `src/cli/runtime.py` is the single place where every component is built and wired together (storage, orchestrator, managers, routers, lease manager, callbacks). The FastAPI app gets a singleton of it via `src/api/dependencies.py`; the CLI uses it directly. If you need to know how modules connect, or want to add a new component, start there. Env vars (`SHIPYARD_DB_PATH`, `OPENROUTER_API_KEY`, `OPENSANDBOX_SERVER_URL`) are read here to swap in backends.

### Pipeline Flow (5 Stages)

Every agent change goes through: **INTENT → SANDBOX → VALIDATION → TRUST_ROUTING → DEPLOY**

- **Intent**: Validate agent's declared scope before any code runs
- **Sandbox**: Ephemeral execution environment (simulated by default; OpenSandbox backend optional)
- **Validation**: Parallel signals in `validation/gate.py`, weighted: static analysis 1.0, behavioral diff 1.5, intent alignment 1.2, resource bounds 1.0, security scan 2.0
- **Trust Routing**: Risk score determines deploy route — auto-deploy / agent-review / human-approval / canary
- **Deploy**: Execute the routed action (merge worktree branch to main when the project has a repo)

Orchestrator: `src/pipeline/orchestrator.py`. Failures at any stage halt the pipeline and return structured feedback (`pipeline/feedback.py`).

### Auto-Cascade Chain

The system runs with zero human intervention for normal-risk work:

1. Activate project → first milestone activates → goal auto-created & activated → tasks decomposed
2. Agents claim tasks (lease-based) → submit → pipeline runs
3. All tasks complete → goal auto-completes → `GoalManager._on_goal_completed` callback → `ProjectManager.on_goal_completed()` checks milestone
4. All goals in milestone done → next milestone auto-activates; all milestones done → project completes

Humans are only pulled in for HIGH/CRITICAL risk (infra files, failing validation, large blast radius).

### Modules (`src/`)

| Module | Role |
|--------|------|
| `goals/` | Human expresses WHAT to build; `manager.py` handles lifecycle, `decomposer.py` breaks goals into agent tasks |
| `projects/` | Project → Milestone → Goal hierarchy with auto-cascade; `planner.py` auto-generates milestones |
| `constraints/` | Inviolable architectural rules (the "constitution"); loaded from `configs/constraints.yaml` |
| `routing/` | Selects best agent via weighted scoring (capability 0.35, language 0.20, framework 0.15, trust 0.20, load 0.10); hospital model where the generic agent is the ER fallback |
| `intent/` | Agent declares what it plans to change; validated against scope constraints before execution |
| `sandbox/` | Ephemeral execution environment (simulated + OpenSandbox backend) |
| `validation/` | `gate.py` orchestrates signal runners; `real_runners.py` has ruff/bandit/resource-bounds; `signals.py` has behavioral diff (worktree test diff) and simulated runners |
| `trust/` | `scorer.py` computes risk from file sensitivity, blast radius, agent trust, validation confidence; `tracker.py` maintains per-domain agent profiles |
| `coordination/` | Code-area claims (locks), semantic merge checking, deploy queue |
| `leases/` | Time-bound task claims with heartbeat renewal; background asyncio sweep in `api/app.py` lifespan auto-resets expired leases to PENDING; also tracks agent phase |
| `worktrees/` | Git worktree + branch per task (`task/<id8>-<slug>`); real test execution via subprocess; merge `--no-ff` on approval; uses the worktree's `.venv/bin/python` if present |
| `pipeline/` | End-to-end orchestrator; `feedback.py` formats machine-readable feedback for agents |
| `sdk/` | Server side of the agent protocol: `routes.py` (`/api/agents/sdk/*`), `protocol.py`, `agent_client.py`. Task dependency enforcement (`depends_on`) lives in `list_available_tasks()` |
| `api/` | FastAPI backend + Command Center SPA (`static/index.html`, single file). Config editor, kill switch, WebSocket broadcasts |
| `cli/` | Human operator interface via argparse in `app.py`; `runtime.py` is the composition root |
| `storage/` | Repository pattern with memory + SQLite backends; JSON-blob rows with indexed columns |
| `llm/` | OpenRouter client, LLM goal decomposer, intent alignment checker, semantic merge analyzer |
| `notifications/` | Event dispatcher with webhook + Slack channels, HMAC signing |

### Outside `src/`

- `agents/` — the agent fleet: `claude_agent.py` (LLM via OpenRouter, YAML `profiles/`), `test_agent.py` (fake diff, no LLM), `launch.sh` (tmux launcher). See `agents/README.md` for profile schema and capability keywords.
- `sdk/python/`, `sdk/typescript/` — client SDKs agents use to talk to the server (auto-heartbeat, workspace file ops, phase tracking). Distinct from `src/sdk/`, which is the server side.
- `scripts/e2e_test.py` — full pipeline against a generated git repo in `data/test-repo/`.
- `todolist/` — a small standalone FastAPI sample app (agent-generated demo), unrelated to the pipeline itself.
- `docs/` — `vision.md`, `architecture.md`, `human-workflow.md`, `agent-sdk-guide.md`, `todo.md`. Keep these updated when changing behavior.
- `docs/cavok/` — the current direction: **Cavok**, a standalone PR risk scorer, then Shipyard v2 as a control plane on GitHub + CI. Start with `plan.md`; concept docs cover the risk model, evidence ladder, familiarity and calibration.

### Key Design Patterns

- **Pydantic v2 models** throughout for type safety and serialization
- **SQLite is the source of truth; in-memory dicts are a write-through cache.** Managers (`goals`, `projects`, `trust/tracker`, `intent/registry`) query the repo first when one is configured and refresh the cache on read. Memory-only mode (no `SHIPYARD_DB_PATH`) skips the repo.
- **Lease-based concurrency** — agents heartbeat to hold task claims; expired leases auto-reset the task
- **Git worktree isolation** — each task gets its own branch; approved changes merge to main and push to origin
- **Structured feedback** — every failure returns data agents can parse, not human-readable strings
- **Trust is domain-specific** — trusted for frontend ≠ trusted for auth. Baseline trust is 0.5, so new agents land on `agent_review` (not human approval) for normal code
- **Callbacks over imports for cascade** — `goal_manager._on_goal_completed = project_manager.on_goal_completed` is set in the composition root, not inside either module

### Configuration

- `configs/default.yaml` — risk thresholds, signal weights, trust parameters, sandbox limits, lease timings
- `configs/constraints.yaml` — 13 architectural constraints with severity levels (MUST/SHOULD/PREFER)
- Both are editable at runtime through the Command Center config editor (`api/routes/config.py`)

### What's Real vs. Simulated

Real: static analysis (ruff), security scan (bandit), behavioral diff (runs tests in the worktree before/after), resource bounds; git worktree workflow with real merges; lease-based claims; agent phase tracking and kill switch; SQLite persistence; LLM goal decomposition; webhook notifications.

Simulated / not wired by default: sandbox execution (set `OPENSANDBOX_SERVER_URL` for real); post-deploy monitoring (anomaly logic exists, no real metrics). The LLM intent-alignment runner exists (`validation/signals.py`, `llm/alignment.py`) but `from_defaults()` currently wires only the four other runners into the gate.

## Code Conventions

- Python >=3.11, line length 100 (ruff)
- One test file per module in `tests/`
- Enums for all state machines: `GoalStatus`, `TaskStatus`, `PipelineStatus`, `RiskLevel`, `DeployRoute`
- Risk scoring weights and thresholds live in `configs/default.yaml`, not hardcoded

## Gotchas

- Don't edit the SQLite file directly while the server is running — it has corrupted the DB before
- `SHIPYARD_DB_PATH` must be set for persistence; without it the server is in-memory and loses everything on restart
- `data/` and `.claude/worktrees/` are gitignored; the e2e test repo is generated under `data/test-repo/`
