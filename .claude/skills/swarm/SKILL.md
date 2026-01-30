---
name: swarm
description: Use this skill when the user asks to "start the swarm workflow", "run swarm", "swarm pipeline", "full workflow", or needs to execute the complete TDD-OOP swarm pipeline in enforced order.
version: 1.0.0
---

Master orchestrator that enforces the swarm pipeline in strict order. Each step must be completed (or explicitly skipped by the user) before proceeding.

## Arguments

```
$ARGUMENTS = (optional)
  <requirements>     # Raw requirements text to feed into the pipeline
  interactive        # Guided Q&A mode at each step
  resume             # Resume from the last completed step
```

## Pipeline

```
Step 1: /swarm-init        → Project structure
Step 2: /constitution      → Governing principles
Step 3: /clarify           → Requirement disambiguation
Step 4: /swarm-architect   → Architecture + work units
Step 5: /swarm-spawn       → Worktrees + complexity classification
Step 6: /swarm-kickoff     → Per-unit agent launch (manual)
Step 7: /swarm-sync        → Periodic synchronization (manual)
Step 8: /swarm-integrate   → Merge completed units
Step 9: /swarm-verify      → Final verification
Step 10: /auto-pr          → Ship it
```

## Process

### 0. Check Pipeline State

Before doing anything, check which steps have already been completed by looking for their artifacts:

| Step | Artifact | How to Check |
|------|----------|-------------|
| 1. init | `tests/` dir, `.claude/docs/` dir | Directory exists |
| 2. constitution | `.claude/docs/constitution.md` | File exists and non-empty |
| 3. clarify | `.claude/docs/requirements.md` | File exists and non-empty |
| 4. architect | `.claude/docs/architecture.md` with content beyond template | File has components/units defined |
| 5. spawn | `.claude/docs/swarm-status.md` | File exists |
| 6. kickoff | Per-unit: commits on unit branches | `git branch` shows unit branches |
| 7. sync | Sync entries in swarm-status.md | Sync log has entries |
| 8. integrate | All unit branches merged | `git log` shows merge commits |
| 9. verify | Verification report exists | Tests all pass |
| 10. auto-pr | PR created | `gh pr list` shows PR |

Display current state:

```markdown
## Pipeline Status

| # | Step | Status | Artifact |
|---|------|--------|----------|
| 1 | /swarm-init | ✅ Complete | tests/, .claude/docs/ exist |
| 2 | /constitution | ⬜ Not started | .claude/docs/constitution.md missing |
| 3 | /clarify | ⬜ Not started | .claude/docs/requirements.md missing |
| 4 | /swarm-architect | ⬜ Blocked | Waiting on steps 2, 3 |
| ... | ... | ... | ... |
```

### 1. Execute Current Step

Identify the **first incomplete step** and present it to the user:

```markdown
## Next Step: /constitution (Step 2 of 10)

This step establishes non-negotiable governing principles for the project.

Options:
1. **Run it** — Execute /constitution now
2. **Skip it** — Mark as unnecessary and proceed to step 3
3. **Already done** — I've already handled this, check for artifacts
```

Use `AskUserQuestion` with these options:

```
question: "Step 2: /constitution — Establish governing principles. How do you want to proceed?"
options:
  - "Run /constitution now (Recommended)"
  - "Skip — not needed for this project"
  - "Already done — check for artifacts"
  - "Stop here — I'll continue later"
```

### 2. Execute or Skip

**If "Run":**
- Invoke the skill (e.g., `/constitution interactive`)
- Wait for the skill to complete
- Verify artifact was created
- **Commit gate** (see below)
- Save memory snapshot: `/memory save pipeline-step-2`
- Proceed to next step

**If "Skip":**
- Confirm with user: "Are you sure? This means [consequence of skipping]."
- If confirmed, record skip in `.claude/docs/pipeline-state.md`
- Proceed to next step

**If "Already done":**
- Check for the artifact
- If found: mark complete, proceed
- If not found: inform user, ask again

**If "Stop":**
- Save current pipeline state to `.claude/docs/pipeline-state.md`
- Save memory snapshot: `/memory save pipeline-checkpoint`
- Output resume instructions

### 3. Repeat Until Pipeline Complete

After each step completes, loop back to step 1 (identify next incomplete step).

### 4. Pipeline State File

Maintain `.claude/docs/pipeline-state.md`:

```markdown
# Pipeline State

## Current Run
**Started:** {timestamp}
**Current Step:** {N}
**Mode:** {interactive | automated}

## Steps

| # | Step | Status | Completed At | Notes |
|---|------|--------|-------------|-------|
| 1 | /swarm-init | ✅ Complete | 2026-01-30 10:00 | — |
| 2 | /constitution | ⏭️ Skipped | 2026-01-30 10:05 | User: "not needed for prototype" |
| 3 | /clarify | ✅ Complete | 2026-01-30 10:15 | 8 FRs, 3 NFRs clarified |
| 4 | /swarm-architect | ✅ Complete | 2026-01-30 10:45 | 4 units defined |
| 5 | /swarm-spawn | 🔄 In Progress | — | — |
| 6 | /swarm-kickoff | ⬜ Blocked | — | Waiting on step 5 |
| ... | ... | ... | ... | ... |

## Skip Justifications
- Step 2 (/constitution): "Prototype project, will add constraints later"
```

### 5. Skip Consequences

When a user wants to skip a step, warn them of the specific consequence:

| Step | Skip Consequence |
|------|-----------------|
| 1. init | No project structure — all subsequent steps will fail |
| 2. constitution | No governing principles — agents may make inconsistent decisions |
| 3. clarify | Ambiguous requirements — architecture may need rework |
| 4. architect | No architecture — cannot spawn units |
| 5. spawn | No worktrees — cannot kickoff agents |
| 6. kickoff | No agent work — nothing to integrate |
| 7. sync | Possible drift between units — integration may be harder |
| 8. integrate | Units stay separate — cannot verify as whole |
| 9. verify | Unverified code — shipping blind |
| 10. auto-pr | No PR — must create manually |

**Steps 1, 4, 5 cannot be skipped** — they produce artifacts required by downstream steps.

### 6. Resume Mode

When invoked with `resume`:
1. Read `.claude/docs/pipeline-state.md`
2. Load memory: `/memory load pipeline-checkpoint`
3. Display pipeline status
4. Continue from first incomplete step

---

## Commit Gate (After Every Step)

After every pipeline step completes, **always** run:

```bash
git status --short
```

If there is any output, commit immediately:

```bash
git add <specific files created/modified by this step>
git commit -m "[step-name]: <description of what was produced>"
```

**Do not proceed to the next step with uncommitted changes.** This is non-negotiable.

Example commit messages per step:
- `[init]: Initialize project structure`
- `[constitution]: Establish governing principles`
- `[clarify]: Clarify requirements - 8 FRs, 3 NFRs`
- `[architect]: Design architecture - 4 work units`
- `[spawn]: Create worktrees for 4 units`
- `[sync-1]: Sync #1 - 2 interface updates propagated`
- `[integrate]: Merge units 1-4`
- `[verify]: Verification complete - all gates pass`

---

## Guard Rails

### Enforced in CLAUDE.md

The following rule is added to CLAUDE.md to prevent out-of-order execution even when `/swarm` isn't used:

> **Pipeline Order Enforcement:** When any swarm skill is invoked directly (e.g., `/swarm-architect`), check that prerequisite steps have been completed by verifying their artifacts exist. If prerequisites are missing, warn the user and suggest running `/swarm` instead. Do not block — the user may have valid reasons — but always warn.

### Artifact Verification

Each skill should check for its prerequisites at the start:

```markdown
## Pre-flight Check

Missing prerequisites:
- ⚠️ `.claude/docs/constitution.md` not found (from /constitution)
- ⚠️ `.claude/docs/requirements.md` not found (from /clarify)

These steps are recommended before /swarm-architect.
Run `/swarm` to execute the full pipeline in order.

Proceed anyway? [y/N]
```
