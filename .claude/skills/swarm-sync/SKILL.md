---
name: swarm-sync
description: Use this skill when the user asks to "sync knowledge", "share context", "synchronize agents", or needs to synchronize knowledge across parallel agents.
version: 1.0.0
---

Synchronize knowledge and interfaces across the swarm.

## Arguments

```
$ARGUMENTS = (optional flags)
  status              # Status only (default)
  full                # Full sync with propagation
  --rlm               # Enhanced: Semantic drift detection via RLM Inspector
```

## RLM Enhancement (v3.0)

When `--rlm` flag is provided, sync uses the RLM Inspector agent for deep semantic analysis:

| Feature | Standard Sync | With --rlm |
|---------|--------------|------------|
| Change detection | File-level diffs | Semantic analysis |
| Drift detection | Manual interpretation | Automated drift report |
| Contract validation | Test pass/fail | Behavioral mismatch detection |
| Output | Text summary | Structured report + Mermaid diagrams |
| Interface tracking | Diff interfaces.md | AST-based interface extraction |

### When to Use --rlm

- Complex multi-unit projects (5+ units)
- Before critical integrations
- When suspecting semantic drift (tests pass but behavior differs)
- For comprehensive sync reports with visualizations

## MCP Enhancement

When MCP servers are available, sync operations are significantly enhanced:

| Operation | Manual | MCP-Enhanced |
|-----------|--------|--------------|
| Worktree status | `git worktree list` | Real-time multi-worktree monitoring |
| Conflict detection | Parse git diff output | Semantic conflict analysis |
| Contract test verification | Manual pytest run | Automated cross-unit contract validation |
| Change classification | Human judgment | Automatic breaking/non-breaking detection |

## Process

### 0. Flag Uncommitted Work (CRITICAL)

**First, check every worktree for uncommitted changes:**

```bash
for dir in ../project-unit-*; do
  echo "=== $(basename $dir) ==="
  git -C "$dir" status --short | head -5
done
```

**Any output = problem.** Report it prominently:

```markdown
## ⚠️ UNCOMMITTED WORK DETECTED

| Unit | Uncommitted Files | Risk |
|------|------------------|------|
| unit-4-sqlalchemy | 34 files | HIGH - Work will be lost |
| unit-5-auth-service | 21 files | HIGH - Work will be lost |

**ACTION REQUIRED:** These units must commit before their work is valid.

Units with uncommitted work:
- Cannot be properly synced
- Will lose work if terminal closes
- Are NOT complete despite what agents claim
```

**This warning should appear at the TOP of every sync report if any unit has uncommitted work.**

### 1. Check Swarm Status

#### Option A: MCP-Enhanced (if git-mcp-server available)

```
MCP git: get_all_worktree_status({
  include_uncommitted: true,
  include_unpushed: true,
  include_conflicts: true
})
```

Returns structured data:
```json
{
  "worktrees": [
    {
      "path": "../project-unit-1-models",
      "branch": "unit-1-models",
      "uncommitted_changes": 5,
      "unpushed_commits": 2,
      "conflicts_with": []
    },
    {
      "path": "../project-unit-5-auth",
      "branch": "unit-5-auth-service",
      "uncommitted_changes": 12,
      "unpushed_commits": 0,
      "conflicts_with": ["unit-6-app-service"]
    }
  ]
}
```

#### Option B: Manual (fallback)

```bash
# List all worktrees
git worktree list

# Check each branch status
git fetch --all
git log --oneline --graph --all -20
```

### 2. Run Cross-Unit Contract Tests (MCP)

If mcp-pytest-runner is available, validate contracts across all units:

```
MCP pytest: discover_contract_tests({
  paths: ["../project-unit-*/tests/contracts/"],
  markers: ["contract"]
})
```

Returns:
```json
{
  "tests": [
    {"file": "unit-5/tests/contracts/test_user_repo.py", "count": 10, "consumer": "unit-5"},
    {"file": "unit-6/tests/contracts/test_app_repo.py", "count": 17, "consumer": "unit-6"}
  ],
  "total": 27
}
```

Then run all contract tests:

```
MCP pytest: run_contract_tests({
  paths: ["../project-unit-*/tests/contracts/"],
  collect_coverage: true,
  fail_fast: false
})
```

Returns structured results:
```json
{
  "passed": 25,
  "failed": 2,
  "failures": [
    {
      "test": "test_find_by_id_returns_none",
      "consumer": "unit-5",
      "provider": "unit-4",
      "expected": "None",
      "actual": "NotFoundError raised",
      "semantic_conflict": true
    }
  ]
}
```

### 3. Detect Semantic Conflicts (MCP)

```
MCP git: analyze_semantic_conflicts({
  branches: ["unit-5-auth-service", "unit-6-app-service"],
  focus_paths: ["src/domain/", "tests/contracts/"]
})
```

Returns:
```json
{
  "conflicts": [
    {
      "type": "semantic",
      "interface": "IUserRepository.find_by_id",
      "unit_5_expects": "returns None for missing",
      "unit_6_expects": "returns None for missing",
      "aligned": true
    },
    {
      "type": "semantic",
      "interface": "IApplicationRepository.delete",
      "unit_5_expects": "returns bool",
      "unit_6_expects": "raises on not found",
      "aligned": false,
      "severity": "CRITICAL"
    }
  ]
}
```

### 4. Gather Interface Updates

For each worktree/branch:
```bash
# Check for interface changes
git diff main..{branch} -- .claude/docs/interfaces.md
```

Create summary:
```markdown
## Interface Changes

### Unit 1 (unit-1-models)
- Added: `UserRepository` interface
- Added: `User` entity
- Added: `Email` value object

### Unit 2 (unit-2-repos)
- Added: `PostgresUserRepository` implementation
- Extended: `UserRepository` with `find_by_email`

### Unit 3 (unit-3-api)
- Added: `UserController` endpoints
- Added: `UserDTO` response type
```

### 3. Gather Contract Test Changes

For each worktree/branch:
```bash
# Check for new/changed contract tests
git diff main..{branch} -- tests/contracts/
```

**Classify each contract change as BREAKING or NON-BREAKING:**

| Change Type | Classification | Action Required |
|-------------|---------------|-----------------|
| New contract test added | Non-breaking | Provider must pass it |
| Existing contract test modified (stricter) | **BREAKING** | Provider + consumers must align |
| Existing contract test modified (relaxed) | Non-breaking | Verify intentional |
| Contract test deleted | **BREAKING** | Verify no longer needed |

Create summary:
```markdown
## Contract Test Changes

### Unit 3 (unit-3-api) - Consumer of UserRepository
- ✅ NON-BREAKING: Added `test_find_by_id_returns_none_for_missing`
- ✅ NON-BREAKING: Added `test_save_is_idempotent`

### Unit 2 (unit-2-repos) - Provider of UserRepository
- ⚠️ BREAKING: Modified `test_find_by_email_returns_none` - now expects exception
  - **Impacts:** Unit 3, Unit 4
  - **Action Required:** Align on expected behavior

### Contract Conflicts
- ❌ CONFLICT: Unit 3 expects `find_by_id` returns None for missing
              Unit 4 expects `find_by_id` raises NotFoundError
  - **Resolution Required Before Integration**
```

### 4. Gather Decision Updates

```bash
git diff main..{branch} -- .claude/docs/decisions.md
```

Summarize new decisions across all units.

### 4. Gather Learning Updates

```bash
git diff main..{branch} -- .claude/docs/learnings.md
```

Summarize learnings that might affect other units.

### 6. Identify Conflicts

Check for:
- Interface conflicts (same name, different signatures)
- **Contract conflicts (consumers expect different behaviors)**
- Decision conflicts (contradictory choices)
- Naming conflicts (same class name in different units)

**Contract conflict detection:**
```
For each interface with multiple consumers:
  1. Gather all contract tests from all consumers
  2. Check for conflicting assertions:
     - Return type expectations (None vs exception)
     - Side effect expectations (idempotent vs not)
     - Validation expectations (strict vs lenient)
  3. Flag conflicts for human resolution
```

### 6. Propagate Updates (if requested)

If `full` sync requested:

For each worktree that needs updates:
```bash
cd ../project-{unit}
git checkout {source-branch} -- .claude/docs/interfaces.md
# Notify that interfaces updated
```

### 7. Update Status Tracking

Update `.claude/docs/swarm-status.md`:

```markdown
# Swarm Status

## Units

| Unit | Branch | Status | Progress | Last Activity |
|------|--------|--------|----------|---------------|
| 1. Data Models | unit-1-models | In Progress | 60% | 2 min ago |
| 2. Repositories | unit-2-repos | In Progress | 40% | 5 min ago |
| 3. API Layer | unit-3-api | Blocked | 20% | 10 min ago |
| 4. Frontend | unit-4-frontend | Not Started | 0% | - |

## Interface Status

| Interface | Defined By | Status | Consumers |
|-----------|------------|--------|-----------|
| UserRepository | Unit 1 | ✅ Complete | Unit 2, 3 |
| User | Unit 1 | ✅ Complete | Unit 2, 3, 4 |
| UserController | Unit 3 | ⏳ In Progress | Unit 4 |

## Blockers

| Unit | Blocked On | Notes |
|------|------------|-------|
| Unit 3 | UserRepository impl | Waiting for Unit 2 |

## Sync Log

| Time | Action | Notes |
|------|--------|-------|
| [now] | Sync performed | 2 interface updates propagated |
| [earlier] | Swarm spawned | 4 worktrees created |
```

### 9. Output Sync Report

```markdown
## Swarm Sync Report

### Overall Progress
[==========----------] 50% (2/4 units complete)

### Unit Status
| Unit | Status | Changes Since Last Sync |
|------|--------|------------------------|
| 1 | ✅ Complete | +3 interfaces |
| 2 | 🔄 In Progress | +2 interfaces |
| 3 | ⏸️ Blocked | Waiting on Unit 2 |
| 4 | ⬜ Not Started | - |

### Interface Updates
- `UserRepository` now includes `find_by_email` (Unit 2)
- `UserDTO` defined (Unit 3)

### Contract Test Changes
| Change | Type | Impact |
|--------|------|--------|
| +`test_find_by_id_returns_none` (Unit 3) | ✅ Non-breaking | Unit 1 must pass |
| +`test_save_is_idempotent` (Unit 3) | ✅ Non-breaking | Unit 1 must pass |
| ~`test_validation_rejects_empty` (Unit 4) | ⚠️ BREAKING | Unit 2 behavior change |

### Contract Conflicts
| Interface | Conflict | Units | Resolution |
|-----------|----------|-------|------------|
| UserRepository.find_by_id | None vs Exception for missing | 3 vs 4 | **NEEDS HUMAN DECISION** |

### Decisions Made
- Using PostgreSQL for persistence (Unit 2)
- REST over GraphQL for API (Unit 3)

### Learnings
- Email validation regex needs to handle + aliases (Unit 1)

### ⚠️ Action Required
1. **RESOLVE CONTRACT CONFLICT:** Units 3 and 4 disagree on `find_by_id` behavior
   - Option A: Return None (Unit 3's expectation)
   - Option B: Raise NotFoundError (Unit 4's expectation)
   - **Human must decide before integration**

### Recommended Actions
1. Unit 3 can unblock - UserRepository is now complete
2. Unit 4 can start - API interfaces are being defined
3. **Run contract tests after propagating interface updates**

### Commands to Propagate

To update Unit 3 with new interfaces:
```bash
cd ../project-unit-3-api
git checkout unit-2-repos -- .claude/docs/interfaces.md
# Then run: pytest tests/contracts/ -v
```

To update Unit 4:
```bash
cd ../project-unit-4-frontend
git checkout unit-3-api -- .claude/docs/interfaces.md
# Then run: pytest tests/contracts/ -v
```
```

### 10. Save Sync Snapshot

Save a memory snapshot after each sync to track swarm evolution:
- Run `/memory save sync-{N}` (where N is the sync number)
- Captures: current unit statuses, interface changes, contract conflicts, decisions propagated
- Enables future sessions to understand what happened between syncs

### 11. Notify If Critical

If conflicts or blockers found:
- Highlight in red/warning
- Suggest resolution steps
- Recommend which unit should pause for sync

**Contract conflict severity:**
- ⚠️ BREAKING changes: Notify all affected units immediately
- ❌ SEMANTIC CONFLICTS: **STOP** - Human must resolve before integration
- Recommend adding resolution to `decisions.md` once resolved

---

## RLM Enhanced Sync (`--rlm`)

When invoked with `--rlm`, spawns the RLM Inspector agent for deep analysis.

### Enhanced Process

#### 1. Semantic Change Detection

Instead of file diffs, analyzes actual code changes:

```
RLM: analyze_changes_across_worktrees({
  worktrees: ["unit-1", "unit-2", "unit-3"],
  focus: ["interfaces", "contracts", "public_methods"],
  detect_semantic_drift: true
})
```

**Output:**

```markdown
## Semantic Changes Detected

### Unit 1 (unit-1-models)
- `UserRepository.find_by_id()`
  - **Return type changed:** `User` → `Optional[User]`
  - **Behavior changed:** Now returns None instead of raising NotFoundError
  - **Impact:** Consumers expecting exception will break

### Unit 2 (unit-2-api)
- `UserController.get_user()`
  - **New parameter:** `include_deleted: bool = False`
  - **Non-breaking:** Default preserves existing behavior
```

#### 2. Contract Behavioral Analysis

Goes beyond pass/fail to analyze what contracts actually test:

```
RLM: analyze_contract_behaviors({
  contract_paths: ["../project-unit-*/tests/contracts/"],
  extract_expectations: true,
  detect_conflicts: true
})
```

**Output:**

```markdown
## Contract Behavioral Analysis

### Interface: UserRepository.find_by_id

| Consumer | Expects on "not found" | Test File |
|----------|----------------------|-----------|
| Unit 3 (api) | Returns `None` | test_user_repo.py:23 |
| Unit 4 (worker) | Raises `NotFoundError` | test_user_repo.py:45 |

**⚠️ SEMANTIC CONFLICT DETECTED**

Consumers disagree on expected behavior for missing users.
This will cause runtime errors even though both contract test suites pass independently.

**Resolution Required:**
1. Align on single behavior (None OR exception)
2. Update contracts in disagreeing unit
3. Re-run all contract tests
```

#### 3. Interface Drift Detection

Compares documented interfaces to actual implementations:

```
RLM: detect_interface_drift({
  interface_doc: ".claude/docs/interfaces.md",
  implementations: ["../project-unit-*/src/"]
})
```

**Output:**

```markdown
## Interface Drift Report

### UserRepository

| Method | Documented | Unit 1 | Unit 2 | Status |
|--------|------------|--------|--------|--------|
| find_by_id | ✅ | ✅ | ✅ | ✅ Aligned |
| save | ✅ | ✅ | ✅ | ✅ Aligned |
| delete | ✅ | ✅ | ❌ Missing | ⚠️ DRIFT |
| find_by_email | ❌ Not documented | ✅ | ✅ | ⚠️ DRIFT |

**Actions Required:**
1. Add `find_by_email` to interfaces.md
2. Implement `delete` in Unit 2 or remove from interface
```

#### 4. Generate Visual Diff

Uses Mermaid Chart MCP to visualize changes:

```markdown
## Visual Change Summary

### Before Sync
https://mermaidchart.com/d/before-xyz

### After Proposed Changes
https://mermaidchart.com/d/after-xyz

### Drift Highlighted
https://mermaidchart.com/d/drift-compare
```

### RLM Sync Report Format

```markdown
## Swarm Sync Report (RLM Enhanced)

### Sync Summary
| Metric | Value |
|--------|-------|
| Units analyzed | 4 |
| Semantic changes | 7 |
| Contract conflicts | 1 ❌ |
| Interface drifts | 2 ⚠️ |
| Documentation gaps | 3 |

### Critical Issues (Blocks Integration)

#### ❌ Semantic Conflict: UserRepository.find_by_id

**The Problem:**
Units 3 and 4 have incompatible expectations for the same interface method.

**Evidence:**
- Unit 3 expects: `None` on not found [test_user_repo.py:23]
- Unit 4 expects: `NotFoundError` on not found [test_user_repo.py:45]

**Why This Matters:**
Both contract test suites pass independently, but one will fail at runtime when integrated.

**Resolution Options:**
1. **Return None (Unit 3's way):** Update Unit 4's contracts
2. **Raise Exception (Unit 4's way):** Update Unit 3's contracts

**Human Decision Required**

---

### Warnings (Should Fix)

#### ⚠️ Interface Drift: find_by_email

Method exists in code but not documented in interfaces.md.

**Files:**
- `unit-1/src/repos/user.py:67` - Implementation exists
- `unit-2/src/repos/user.py:72` - Implementation exists
- `.claude/docs/interfaces.md` - Not documented

**Action:** Add to interfaces.md or remove from implementations

---

### Information (No Action Required)

- Unit 1: 3 files changed (non-breaking)
- Unit 2: 5 files changed (non-breaking)
- Unit 3: Blocked on Unit 2 completion

---

### Generated Diagrams

1. **Current State:** https://mermaidchart.com/d/current-state
2. **Contract Map:** https://mermaidchart.com/d/contracts
3. **Drift Visualization:** https://mermaidchart.com/d/drift

---

### Recommended Sync Order

1. ❌ **STOP:** Resolve UserRepository.find_by_id conflict
2. Then: Propagate interfaces from Unit 1 → Units 2, 3, 4
3. Then: Run all contract tests to verify alignment
4. Then: Proceed with integration
```

### Comparison: Standard vs RLM Sync

| Aspect | Standard Sync | RLM Sync |
|--------|--------------|----------|
| **Output** | "3 files changed" | "Return type changed from X to Y" |
| **Conflicts** | Git merge conflicts | Semantic + behavioral conflicts |
| **Contracts** | Pass/fail | Expectation analysis |
| **Diagrams** | None | Auto-generated Mermaid |
| **Time** | ~10 seconds | ~60 seconds |
| **Use when** | Quick status check | Before critical integration |
