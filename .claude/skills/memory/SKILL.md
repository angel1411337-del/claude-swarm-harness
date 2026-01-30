---
name: memory
description: Use this skill when the user asks to "save memory", "load session", "recall context", "remember this", or needs to persist and recall knowledge across sessions.
version: 1.0.0
---

Persist and recall structured knowledge across sessions.

Uses the same SQLite database (`.swarm/memory.db`) as the RLM/REPL system, so snapshots are queryable from both the `/memory` skill and REPL code via `persist_search()`.

## Arguments

```
$ARGUMENTS = subcommand + optional args
  save [label]          # Snapshot current session knowledge
  load [label|latest]   # Load a previous session snapshot
  search <query>        # Search across all snapshots for relevant context
  list                  # List all stored snapshots
  prune [--before DATE] # Remove old snapshots
```

## Storage Backend

All memory is stored in `.swarm/memory.db` (SQLite) using the `SQLiteMemory` class from `.claude/rlm/persistent_memory.py`.

**Namespaces used:**
- `snapshots` — Session snapshot metadata (label, timestamp, summary, branch)
- `decisions` — Accumulated decision patterns across all sessions
- `learnings` — Accumulated learnings across all sessions
- `errors` — Error patterns and resolutions
- `interfaces` — Interface evolution history

**Keys follow the pattern:** `{date}_{label}` for snapshots, `{date}_{topic}` for patterns.

**This means the REPL can query memory directly:**

```python
# From within RLM REPL
persist_search("unit-1*", namespace="snapshots")
persist_search("*postgres*", namespace="decisions")
persist_search("*circular*", namespace="errors")
```

## Process

### `save [label]`

Capture current session state as a structured snapshot.

#### 1. Gather Session State

Collect from the current session:

- **Decisions made** — read `.claude/docs/decisions.md` for new entries since last snapshot
- **Interfaces defined/changed** — diff `.claude/docs/interfaces.md`
- **Learnings** — read `.claude/docs/learnings.md` for new entries
- **Files changed** — `git diff --name-only` since last snapshot commit
- **Test results** — latest test pass/fail counts if available
- **Blockers encountered** — any issues that slowed work
- **Assumptions made** — from requirements.md or conversation

#### 2. Store Snapshot in SQLite

Run the following Python via the REPL (or via bash `python -c`):

```python
import sys; sys.path.insert(0, '.claude/rlm')
from persistent_memory import SQLiteMemory

mem = SQLiteMemory(".swarm/memory.db")

# Store the snapshot in the "snapshots" namespace
mem.store(
    key="{date}_{label}",
    value={
        "label": "{label}",
        "timestamp": "{ISO-8601}",
        "branch": "{current-branch}",
        "unit": "{unit-name-if-applicable}",
        "summary": "{1-2 sentence summary}",
        "decisions": [...],
        "interfaces_changed": [...],
        "learnings": [...],
        "errors_resolved": [...],
        "files_changed": [...],
        "test_summary": {...},
        "open_items": [...]
    },
    namespace="snapshots",
    metadata={"label": "{label}", "branch": "{branch}", "unit": "{unit}"}
)

# Also store each decision individually in the "decisions" namespace
for decision in decisions:
    mem.store(
        key="{date}_{decision_title_slug}",
        value=decision,
        namespace="decisions"
    )

# Store each learning in the "learnings" namespace
for learning in learnings:
    mem.store(
        key="{date}_{topic_slug}",
        value=learning,
        namespace="learnings"
    )

# Store each error resolution in the "errors" namespace
for error in errors_resolved:
    mem.store(
        key="{date}_{error_slug}",
        value=error,
        namespace="errors"
    )

# Store interface changes in "interfaces" namespace
for iface in interfaces_changed:
    mem.store(
        key="{date}_{interface_name}",
        value=iface,
        namespace="interfaces"
    )

mem.close()
```

The snapshot value should contain:

```json
{
  "label": "{label}",
  "timestamp": "{ISO-8601}",
  "branch": "{current-branch}",
  "unit": "{unit-name-if-applicable}",
  "summary": "{1-2 sentence summary of what happened}",
  "decisions": [
    {
      "title": "Chose PostgreSQL over MongoDB",
      "rationale": "Relational data model, ACID compliance needed",
      "impact": "All repos use SQLAlchemy"
    }
  ],
  "interfaces_changed": [
    {
      "name": "IUserRepository",
      "change": "added find_by_email method",
      "breaking": false
    }
  ],
  "learnings": [
    {
      "topic": "Email validation",
      "insight": "Must handle + aliases in local part",
      "impact": "Updated Email value object regex"
    }
  ],
  "errors_resolved": [
    {
      "error": "Circular import between User and Order",
      "resolution": "Introduced IOrderReference protocol",
      "prevention": "Always depend on interfaces, not implementations"
    }
  ],
  "files_changed": ["src/domain/user.py", "tests/unit/test_user.py"],
  "test_summary": {
    "unit": {"passed": 12, "failed": 0},
    "contract": {"passed": 3, "failed": 0}
  },
  "open_items": [
    "Need to implement delete method on UserRepository",
    "PaymentGateway interface not yet defined"
  ]
}
```

#### 3. Output

```
Session snapshot saved: {label}
  File: .claude/memory/sessions/{date}_{label}.json
  Decisions captured:  {N}
  Learnings captured:  {N}
  Errors cataloged:    {N}
  Files changed:       {N}
  Open items:          {N}
```

---

### `load [label|latest]`

Restore context from a previous session.

#### 1. Find Snapshot

```python
import sys; sys.path.insert(0, '.claude/rlm')
from persistent_memory import SQLiteMemory

mem = SQLiteMemory(".swarm/memory.db")

# If latest: get most recent snapshot
snapshots = mem.search("*", namespace="snapshots", limit=1)

# If label: search by label pattern
snapshots = mem.search("*{label}*", namespace="snapshots", limit=1)

snapshot = snapshots[0].value if snapshots else None
```

#### 2. Present Context

Output the snapshot as a structured briefing:

```markdown
## Session Context: {label}

**Date:** {timestamp}
**Branch:** {branch}
**Summary:** {summary}

### Decisions in Effect
{List all decisions from the "decisions" namespace}

### Current Interfaces
{List all interfaces from the "interfaces" namespace}

### Known Issues / Open Items
{List from snapshot open_items}

### Relevant Error Patterns
{Search "errors" namespace for related patterns}

### Relevant Learnings
{Search "learnings" namespace for related insights}
```

#### 3. Check for Stale Context

Compare snapshot timestamp to current file states:
- If `.claude/docs/interfaces.md` has changed since snapshot → warn
- If constitution.md has changed since snapshot → warn
- If branch has diverged significantly → warn

---

### `search <query>`

Search across all namespaces for relevant knowledge.

#### 1. Search Strategy

```python
import sys; sys.path.insert(0, '.claude/rlm')
from persistent_memory import SQLiteMemory

mem = SQLiteMemory(".swarm/memory.db")

# Search across all namespaces
results = {
    "snapshots": mem.search("*{query}*", namespace="snapshots"),
    "decisions": mem.search("*{query}*", namespace="decisions"),
    "learnings": mem.search("*{query}*", namespace="learnings"),
    "errors": mem.search("*{query}*", namespace="errors"),
    "interfaces": mem.search("*{query}*", namespace="interfaces"),
}
```

Note: SQLiteMemory searches by key pattern. For full-text search across values, retrieve all items and filter:

```python
# Full-text search across stored values
all_decisions = mem.list_all(namespace="decisions")
matches = [d for d in all_decisions if query.lower() in str(d.value).lower()]
```

#### 2. Output

```markdown
## Memory Search: "{query}"

### Results ({N} matches across {M} namespaces)

#### Decisions
- "Chose PostgreSQL over MongoDB" — Relational data model needed

#### Learnings
- "PostgreSQL connection pooling" — Must configure pool size

#### Errors
- "Circular import between User and Order" — Resolved with IOrderReference
```

---

### `list`

List all stored snapshots.

```python
mem = SQLiteMemory(".swarm/memory.db")
snapshots = mem.list_all(namespace="snapshots")
decisions = mem.list_all(namespace="decisions")
errors = mem.list_all(namespace="errors")
interfaces = mem.list_all(namespace="interfaces")
stats = mem.get_stats()
```

```markdown
## Stored Sessions

| # | Key | Label | Branch | Summary |
|---|-----|-------|--------|---------|
{for each snapshot}

Patterns accumulated: {len(decisions)} decisions, {len(errors)} errors, {len(interfaces)} interface changes
DB size: {stats['db_size_bytes']} bytes
```

---

### `prune [--before DATE]`

Remove old snapshots while preserving accumulated patterns.

1. Snapshots older than DATE are deleted from the `snapshots` namespace
2. Pattern entries in `decisions`, `learnings`, `errors`, `interfaces` namespaces are preserved
3. Run `mem.cleanup_expired()` to remove any TTL-expired entries

---

## Auto-Save Integration

Other skills should call `/memory save` at key points:

| Skill | When to Save | Suggested Label |
|-------|-------------|-----------------|
| `/swarm-kickoff` | After plan approval | `{unit-name}-kickoff` |
| `/swarm-sync` | After each sync | `sync-{N}` |
| `/swarm-verify` | After verification | `verify-{date}` |
| `/clarify` | After requirements clarified | `clarify-{feature}` |
| `/constitution` | After constitution established | `constitution` |

This is recommended but not enforced — agents can save manually at any time.
