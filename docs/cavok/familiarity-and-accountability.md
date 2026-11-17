# Familiarity and Accountability

## Humans are accountable

The person who opens a pull request is responsible for it, whether they typed every line or an agent did. The human decided what to build, shaped the plan and chose to push it.

This sets the unit the scorer works with:

| | Legacy Shipyard | Scorer |
|---|---|---|
| Who is tracked | The agent (`agent_id`) | The human author |
| Trust is per | Agent, overall | Author × area of the codebase |
| Agent use is | The identity | A property of the change |

When Shipyard's control plane launches agents with no human author on the PR, the accountable person is whoever launched the goal or approved the plan.

## Agent-assisted is a signal

Whether an agent wrote a change is recorded when it can be known: a declaration in the PR template, a `Co-Authored-By` trailer, a bot author. It enters the model as one signal among many.

The model must not depend on it. Agent use cannot be detected reliably, and treating undeclared changes as human-written would reward not declaring.

## Familiarity is a fact, not a judgment

Familiarity measures how much merged and reviewed work an author has in the area a change touches, weighted toward recent work.

"This author has no merged PRs and no reviews in `payments/`" is a measurable, true statement. It says nothing about how good the engineer is. It says this change needs a reviewer who does have that history.

Someone who has never worked in a domain cannot be scored as familiar with it, however capable their agent. That is the scientific position and the model holds to it. What changes is the consequence.

| | A people-scoring tool | The scorer |
|---|---|---|
| States | "This engineer is low-trust" | "The author has no history in this area" |
| Consequence | Penalise the person | Compensate: route to a domain reviewer, ask for a plan |
| Scope | The person, everywhere | This change, in this area |

## How it is computed

For each author and area, from history available at the time of the PR:

- merged PRs touching the area
- reviews given on PRs touching the area
- recency: older work counts less
- recent bounces in the area

Areas come from the policy file and CODEOWNERS, with directory structure as the fallback.

## Rules that keep this from becoming surveillance

1. **No rankings.** There is no view that compares people.
2. **Facts about the change.** The PR comment states what is true of this change and its context, not a rating of the author.
3. **Data stays local.** History is computed from the repo and stays in the repo or the team's own runner.
4. **Open formula.** The policy and model are readable by everyone they apply to.
5. **Familiarity grows with ordinary work.** Merged PRs and reviews in an area raise it. Nobody needs to petition for trust.

## What this buys reviewers

Suggested reviewers are picked the same way: the people with the most recent history in the touched area. The scorer routes the change to someone who can judge it, which is the thing an author new to the area cannot do alone.
