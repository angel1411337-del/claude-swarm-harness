---
name: swarm-spawn
description: Use this skill when the user asks to "spawn agents", "create parallel agents", "start multiple agents", or needs to spawn parallel agent workers.
version: 1.0.0
---

Create git worktrees for each work unit and provide launch instructions.

## Arguments
$ARGUMENTS = (optional) specific units to spawn, e.g., "1,2,3" or "all"

## Pre-flight Check (Pipeline Enforcement)

Before starting, verify prerequisite artifacts exist:

1. **Check `.claude/docs/architecture.md`** — Must exist with components defined (not just the template). If missing or template-only, warn:
   > "⚠️ No architecture found. Run `/swarm-architect` first (or `/swarm` for the full pipeline)."
2. **Check `.claude/docs/tasks.md`** — Must exist with work units defined. If missing or template-only, warn:
   > "⚠️ No work units defined. Run `/swarm-architect` first."

**If either is missing, do not proceed.** These are hard prerequisites — there is nothing to spawn without them.

## Process

### 1. Read Work Units

Parse `.claude/docs/tasks.md` to get:
- Unit numbers and names
- Branch names

### 2. Commit Current State

```bash
git add -A
git commit -m "Architecture complete - ready for swarm"
```

### 3. Create Worktrees

#### Option A: MCP-Enhanced (if git-mcp-server available)

Use the git MCP server for robust worktree creation:

```
MCP git: For each unit:
  1. create_branch("unit-{N}-{sanitized-name}")
  2. create_worktree("../{project}-unit-{N}-{name}", "unit-{N}-{name}")
  3. verify_worktree_status()
```

Benefits:
- Validates branch doesn't already exist
- Atomic operations with rollback
- Structured error handling

#### Option B: Manual (fallback)

For each unit:
```bash
# Sanitize unit name for branch
BRANCH="unit-{N}-{sanitized-name}"

# Create worktree in parent directory
git worktree add ../{project}-{branch} -b {branch}
```

Example output:
```
Creating worktrees...
✓ ../myproject-unit-1-models (branch: unit-1-models)
✓ ../myproject-unit-2-repos (branch: unit-2-repos)
✓ ../myproject-unit-3-api (branch: unit-3-api)
✓ ../myproject-unit-4-frontend (branch: unit-4-frontend)
```

### 4. Initialize Worktree Monitoring (MCP)

If git-mcp-server is available, set up continuous monitoring:

```
MCP git: setup_worktree_monitor({
  worktrees: [list of paths],
  watch_patterns: ["src/**", "tests/**", ".claude/docs/**"],
  conflict_detection: true,
  notification_callback: "swarm_conflict_alert"
})
```

This enables automatic conflict detection during parallel development.

### 4. Generate Launch Commands

Create terminal commands for each worktree:

```bash
# Unit 1: Data Models
cd ../myproject-unit-1-models && claude

# Unit 2: Repositories
cd ../myproject-unit-2-repos && claude

# Unit 3: API Layer
cd ../myproject-unit-3-api && claude

# Unit 4: Frontend
cd ../myproject-unit-4-frontend && claude
```

### 5. Classify Unit Complexity

For each unit, assess complexity to determine the appropriate model tier:

| Signal | Simple | Medium | Complex |
|--------|--------|--------|---------|
| Files to create/modify | 1-3 | 4-8 | 9+ |
| External dependencies | 0 | 1-2 | 3+ |
| Interface contracts | 0-1 | 2-3 | 4+ |
| Cross-unit dependencies | 0 | 1-2 | 3+ |
| Domain complexity | CRUD, data types | Business logic | Algorithms, state machines |

**Model assignment:**
- **Simple** → `haiku` — value objects, simple entities, basic CRUD
- **Medium** → `sonnet` — services with business logic, repositories with queries
- **Complex** → `opus` — orchestration, complex algorithms, security-critical code

Include the recommended model in the kickoff prompt so agents spawn with the right tier.

### 6. Generate Kickoff Prompts

For each unit, generate the exact prompt to use:

```markdown
## Unit 1: Data Models

**Directory:** `../myproject-unit-1-models`
**Branch:** `unit-1-models`
**Agent:** `data-models`
**Complexity:** Simple → model: haiku

**Kickoff prompt:**
```
/swarm-kickoff unit-1-models

Load the data-models agent. Your task:
- Implement core domain entities
- Use TDD - write tests first
- Follow OOP principles in CLAUDE.md
- Document decisions in .claude/docs/decisions.md
- Define interfaces in .claude/docs/interfaces.md
```

---

## Unit 2: Repositories
[etc...]
```

### 6. Create Status Tracking

Create `.claude/docs/swarm-status.md`:
```markdown
# Swarm Status

## Units

| Unit | Branch | Status | Started | Completed |
|------|--------|--------|---------|-----------|
| 1. Data Models | unit-1-models | Not Started | - | - |
| 2. Repositories | unit-2-repos | Not Started | - | - |
| 3. API Layer | unit-3-api | Not Started | - | - |
| 4. Frontend | unit-4-frontend | Not Started | - | - |

## Sync Log

| Time | Action | Notes |
|------|--------|-------|
| [timestamp] | Swarm spawned | N worktrees created |

## Blockers

[None yet]
```

### 7. Output Instructions

```markdown
## Swarm Ready

### Worktrees Created
| Unit | Directory | Branch |
|------|-----------|--------|
| 1. Data Models | ../myproject-unit-1-models | unit-1-models |
| 2. Repositories | ../myproject-unit-2-repos | unit-2-repos |
| 3. API Layer | ../myproject-unit-3-api | unit-3-api |
| 4. Frontend | ../myproject-unit-4-frontend | unit-4-frontend |

### Launch Commands

Open separate terminals and run:

**Terminal 1:**
```bash
cd ../myproject-unit-1-models && claude
# Then: /swarm-kickoff unit-1-models
```

**Terminal 2:**
```bash
cd ../myproject-unit-2-repos && claude
# Then: /swarm-kickoff unit-2-repos
```

[etc...]

### For Web Sessions (claude.ai/code)

You can also run additional sessions on the web:
1. Go to claude.ai/code
2. Open the worktree directory
3. Run `/swarm-kickoff {unit-name}`

### Dependency Order

Based on your architecture, start units in this order:
1. ✅ Unit 1 (no dependencies) - START NOW
2. ⏳ Unit 2 (depends on Unit 1 interfaces) - START NOW (will stub)
3. ⏳ Unit 3 (depends on Units 1,2) - START NOW (will stub)
4. ⏳ Unit 4 (depends on Unit 3) - START NOW (will stub)

Note: All units can start immediately. If a dependency isn't ready, 
implement against the interface contract and stub the implementation.

### Sync Protocol

Every 1-2 hours, run `/swarm-sync` from the main project directory
to propagate interface changes and track progress.
```
