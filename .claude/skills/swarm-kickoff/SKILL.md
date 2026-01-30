---
name: swarm-kickoff
description: Use this skill when the user asks to "start swarm", "kickoff swarm", "begin parallel work", or needs to initiate parallel agent execution.
version: 1.0.0
---

Start work on a specific unit within the swarm.

## Arguments
$ARGUMENTS = unit identifier (e.g., "unit-1-models" or "1")

## MCP Enhancement

When MCP servers are available, kickoff includes automated pre-flight checks:

| Check | Manual | MCP-Enhanced |
|-------|--------|--------------|
| Dependencies defined | Read interfaces.md | MCP git: check if interface files exist |
| Contract tests exist | Browse tests/contracts/ | MCP pytest: discover_contract_tests() |
| No blocking conflicts | Check with main project | MCP git: analyze_conflicts() |
| Test environment ready | Run pytest manually | MCP pytest: verify_environment() |

### Pre-Flight Validation (MCP)

```
MCP git: validate_worktree_status({
  check_uncommitted: true,
  check_conflicts: true
})

MCP pytest: verify_environment({
  required_packages: ["pytest", "pytest-cov"],
  config_file: "pyproject.toml"
})

MCP pytest: discover_contract_tests({
  paths: ["tests/contracts/"],
  consumer_id: "{unit-id}"
})
```

## Process

### 1. Load Context

Read and internalize:
- `.claude/CLAUDE.md` (global conventions, OOP rules)
- `.claude/docs/constitution.md` (governing principles, if exists)
- `.claude/docs/requirements.md` (clarified requirements, if exists)
- `.claude/docs/architecture.md` (system design)
- `.claude/docs/interfaces.md` (contracts)
- `.claude/docs/tasks.md` (find YOUR unit's details)

**Load persistent memory** (if `.claude/memory/index.json` exists):
- Search memory for this unit's name to find prior session context
- Load the most recent relevant snapshot
- Surface previous decisions, learnings, and error patterns that apply
- Check for open items from prior sessions on this unit

### 2. Identify Your Unit

From tasks.md, extract:
- Unit name and purpose
- Files/directories you own
- Interfaces you depend on
- Interfaces you must provide
- Assigned agent type

### 3. Load Domain Agent

Based on assigned agent:
- `data-models` → Load `.claude/agents/data-models.md`
- `api-layer` → Load `.claude/agents/api-layer.md`
- `frontend` → Load `.claude/agents/frontend.md`
- `tdd-oop` → Already loaded (core engine)

Always load `.claude/agents/tdd-oop.md` as the primary engine.

### 4. Check Dependencies

For each interface you depend on:
- If defined in interfaces.md → Use it
- If not yet defined → Flag as blocker or stub

**Check for existing contract tests:**
- Look in `tests/contracts/` for tests other consumers have written
- If you're a provider: you must pass all existing contract tests
- If you're a consumer: check if your needs differ from existing contracts

### 5. Enter Plan Mode

Create implementation plan:

```markdown
## Unit: [Name]

### Scope
[What this unit does]

### Dependencies
- [Interface X] - Status: Defined/Stubbed/Blocked
- [Interface Y] - Status: Defined/Stubbed/Blocked

### Contract Test Plan
**As Consumer (interfaces I depend on):**
- [Interface X] - Contract tests to write: [list key behaviors I need]
- [Interface Y] - Contract tests to write: [list key behaviors I need]

**As Provider (interfaces I expose):**
- [Interface A] - Existing contract tests to pass: [list or "none yet"]
- [Interface B] - Existing contract tests to pass: [list or "none yet"]

### Implementation Order
1. [First class/test to write]
2. [Second class/test]
3. [...]

### Interfaces to Provide
- [Interface A] - Will define after implementing
- [Interface B] - Will define after implementing

### Estimated Time
[X hours]
```

### 6. Get Approval

Output the plan and wait for human approval:

"Here's my plan for this unit. Does this look right before I start?"

### 7. Save Kickoff Snapshot

Save a memory snapshot capturing the plan and loaded context:
- Run `/memory save {unit-name}-kickoff`
- This preserves the plan, loaded interfaces, and any prior context for session recovery

### 8. Begin TDD Loop

Once approved:

1. **Enable auto-accept mode** (if human approves)

2. **If consuming interfaces: Write contract tests FIRST**
   ```
   a. For each interface you depend on
   b. Write contract tests specifying the behavior you NEED
   c. These go in tests/contracts/test_{interface}_contract.py
   d. Document critical semantics (None vs exception, idempotency, etc.)
   ```

3. **For each component:**
   ```
   a. Write test (design the interface)
   b. Show what the test reveals about design
   c. Make test compile (skeleton)
   d. Make test pass (implementation)
   e. Refactor if patterns emerge
   f. Commit with clear message
   ```

4. **If providing interfaces: Run consumer contract tests**
   ```
   a. Check tests/contracts/ for tests against your interface
   b. Run them against your implementation
   c. If they fail: your implementation doesn't match consumer needs
   d. Resolve before proceeding (fix impl or discuss contract change)
   ```

5. **Document as you go:**
   - Decisions → `.claude/docs/decisions.md`
   - New interfaces → `.claude/docs/interfaces.md`
   - Conventions discovered → `.claude/CLAUDE.md`

6. **When blocked:**
   - If waiting on another unit's interface, create a stub
   - Document the stub in interfaces.md
   - Note the dependency for integration phase

7. **If contract tests conflict:**
   - STOP. This means consumers disagree on expected behavior.
   - Document the conflict in decisions.md
   - Flag for human resolution before continuing

### 9. Unit Completion Checklist

Before declaring unit complete:

- [ ] All planned components implemented
- [ ] All unit tests passing
- [ ] **Contract tests written for interfaces I consume**
- [ ] **All consumer contract tests passing (for interfaces I provide)**
- [ ] Interfaces documented in interfaces.md
- [ ] Decisions documented in decisions.md
- [ ] Code reviewed with `/review-oop`
- [ ] Tests reviewed with test-architect subagent
- [ ] No TODO comments left unexplained
- [ ] **COMMITTED TO GIT** ← This is not optional

---

## ⚠️ COMPLETION GATE: Work is NOT Complete Until Committed

**You cannot report "done" with uncommitted changes.**

### The Test

```bash
git status --short
```

| Output | Status | Action |
|--------|--------|--------|
| (empty) | ✅ Ready to report complete | Proceed |
| Any files listed | ❌ NOT complete | Commit first |

### If Changes Exist

```bash
# 1. Stage and commit
git add -A
git commit -m "Unit X: [what was done]"

# 2. Verify clean
git status --short
# Must be empty

# 3. NOW you can report complete
```

### Why This Is Non-Negotiable

| Without Commit | With Commit |
|----------------|-------------|
| `/swarm-sync` can't see your work | Sync tracks your progress |
| Work lost if terminal closes | Work is permanent |
| Integration will fail | Integration has real code |
| You lied about being "done" | You actually delivered |

**If `git status` shows changes, the unit is NOT complete. Period.**

---

### 10. End Session Protocol

```
Unit [N] Complete

## Summary
- Classes created: [list]
- Tests created: [list]
- Contract tests written: [list - as consumer]
- Contract tests passing: [list - as provider]
- Interfaces provided: [list]
- Decisions made: [count]

## Blockers/Notes for Integration
- [Any stubs that need real implementations]
- [Any assumptions made]
- [Any contract test conflicts to resolve]

## Commit
```bash
git add -A
git commit -m "Complete unit-N: [description]"
```

Ready for integration via `/swarm-integrate`
```

**Save completion snapshot:** Run `/memory save {unit-name}-complete` to persist all decisions, learnings, and interface changes from this session.
