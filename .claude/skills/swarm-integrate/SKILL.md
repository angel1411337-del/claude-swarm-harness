---
name: swarm-integrate
description: Use this skill when the user asks to "integrate units", "merge work", "combine completed units", or needs to integrate completed parallel work units.
version: 1.0.0
---

Merge all unit branches and resolve integration issues.

## Arguments
$ARGUMENTS = (optional) "dry-run" to preview without merging

## Pre-flight Check (Pipeline Enforcement)

Before starting, verify:

1. **Check `.claude/docs/swarm-status.md`** — Must exist (from `/swarm-spawn`)
2. **Check for unit branches** — `git branch` must show `unit-*` branches with commits
3. **Check for uncommitted work** — All unit worktrees must have clean git status

If unit branches don't exist or have no commits, warn:
> "⚠️ No unit work found. Agents haven't completed their work yet. Check unit worktree status."

## MCP Enhancement

When MCP servers are available, integration becomes automated and safer:

| Operation | Manual | MCP-Enhanced |
|-----------|--------|--------------|
| Conflict detection | `git merge --no-commit` | git-mcp: semantic conflict analysis |
| Contract validation | Run pytest manually | pytest-mcp: automated cross-unit validation |
| Merge execution | Manual git commands | git-mcp: atomic merges with rollback |
| PR creation | GitHub web UI | github-mcp: auto-create PR with contract status |
| CI triggering | Manual or webhook | github-mcp: trigger Actions, monitor status |

### Automated Integration Flow (MCP)

```
1. git-mcp: Analyze all branches for conflicts
2. git-mcp: Determine optimal merge order from dependencies
3. For each unit in order:
   a. git-mcp: Merge branch
   b. pytest-mcp: Run contract tests
   c. If fail: git-mcp: Rollback, report semantic conflict
4. pytest-mcp: Run full test suite
5. github-mcp: Create PR with contract test summary
6. github-mcp: Trigger CI workflow
7. github-mcp: Monitor CI status
```

## Process

### 1. Pre-Integration Check

#### Option A: MCP-Enhanced (if git-mcp-server available)

```
MCP git: pre_integration_analysis({
  main_branch: "main",
  feature_branches: ["unit-1-*", "unit-2-*", ...],
  check_conflicts: true,
  check_uncommitted: true,
  suggest_merge_order: true
})
```

Returns:
```json
{
  "branches_ready": ["unit-1-value-objects", "unit-5-auth-service", "unit-6-app-service"],
  "branches_not_ready": [],
  "uncommitted_changes": [],
  "potential_conflicts": [
    {
      "files": ["src/domain/exceptions.py"],
      "branches": ["unit-5-auth-service", "unit-6-app-service"],
      "severity": "LOW",
      "auto_resolvable": true
    }
  ],
  "suggested_merge_order": [
    "unit-1-value-objects",
    "unit-2-entities", 
    "unit-3-repo-interfaces",
    "unit-4-sqlalchemy",
    "unit-5-auth-service",
    "unit-6-app-service"
  ]
}
```

#### Option B: Manual (fallback)

```bash
# Ensure we're in main project (not a worktree)
git rev-parse --is-inside-work-tree

# Ensure on main branch
git checkout main

# Fetch all branches
git fetch --all
```

### 2. Analyze Dependency Order

Read `.claude/docs/tasks.md` to determine merge order:
- Units with no dependencies first
- Then units that depend on those
- Continue until all merged

Example order:
```
1. unit-1-models (no deps)
2. unit-2-repos (deps: 1)
3. unit-3-api (deps: 1, 2)
4. unit-4-frontend (deps: 3)
```

### 3. Dry Run Analysis (if requested)

For each branch in order:
```bash
git merge --no-commit --no-ff {branch}
git diff --stat
git merge --abort
```

Report:
```markdown
## Dry Run Results

### Unit 1: models
- Files added: 12
- Files modified: 2
- Conflicts: 0

### Unit 2: repos
- Files added: 8
- Files modified: 4 (interfaces.md, decisions.md)
- Conflicts: 0

### Unit 3: api
- Files added: 15
- Files modified: 3
- Potential conflicts: interfaces.md (different additions)

### Unit 4: frontend
- Files added: 20
- Files modified: 2
- Conflicts: 0

### Overall Assessment
- Total files: 55 added, 11 modified
- Expected conflicts: 1 (interfaces.md - auto-resolvable)
- Estimated integration time: 30 minutes
```

### 4. Execute Merges (if not dry-run)

**Two-stage integration pattern:**
- Stage 1: Merge core dependencies + midway smoke test
- Stage 2: Merge remaining units

For each branch in dependency order:

```bash
echo "Merging {branch}..."

# Attempt merge
git merge {branch} -m "Integrate {unit-name}"

# If conflict:
# - Analyze conflict
# - Resolve automatically if possible
# - Report if manual resolution needed

# Run tests (MUST include contract tests)
{test-command}
pytest tests/contracts/ -v  # Contract tests

# If tests pass, continue
# If tests fail, report and pause
```

### 5. Midway Smoke Integration

**After merging the first 1-2 core dependencies, perform a smoke check.**

Purpose: Catch semantic mismatches early, before all units are merged.

```markdown
## Midway Smoke Check (after Unit 1 + Unit 2 merged)

### Run:
1. Unit tests: `pytest tests/unit/`
2. Contract tests: `pytest tests/contracts/`
3. Quick integration smoke: `pytest tests/integration/ -m smoke`

### Check:
- [ ] Core interfaces work together
- [ ] No semantic mismatches in contract tests
- [ ] Basic data flow works (create → read → update)

### If failures:
- STOP integration
- Identify which unit's implementation is wrong
- Fix before continuing to remaining units
- Document in decisions.md

### If passing:
- Continue to Stage 2 (remaining units)
```

Example timing:
```
Stage 1:
  Merge Unit 1 (models) → tests pass
  Merge Unit 2 (repos) → tests pass
  ** MIDWAY SMOKE ** → catch issues NOW

Stage 2:
  Merge Unit 3 (api) → tests pass
  Merge Unit 4 (frontend) → tests pass
```

### 6. Conflict Resolution

For each conflict:

#### Auto-Resolvable Conflicts
- interfaces.md with different additions → Combine both
- decisions.md with different entries → Combine both
- learnings.md with different entries → Combine both

#### Manual Resolution Required
- Same file modified differently → Analyze and merge
- Conflicting implementations → Investigate and report

Resolution report:
```markdown
## Conflict: src/services/user_service.py

**Unit 1 version:**
```python
def get_user(self, id: UserId) -> User:
    return self.repo.find_by_id(id)
```

**Unit 3 version:**
```python
def get_user(self, id: str) -> UserDTO:
    user = self.repo.find_by_id(UserId(id))
    return UserDTO.from_entity(user)
```

**Analysis:**
Unit 3 has the correct implementation (converts to DTO at service boundary).
Unit 1 version is likely a stub.

**Resolution:**
Keeping Unit 3 version.
```

### 7. Integration Testing

After all merges:

```bash
# Run full test suite
{test-command}

# Run ALL contract tests (critical!)
pytest tests/contracts/ -v --tb=short

# Run linter
{lint-command}

# Check for import errors
{check-imports-command}
```

**Contract test failures at this stage indicate semantic drift that wasn't caught earlier.**

If contract tests fail:
1. Identify which consumer's expectations aren't met
2. Check if provider implementation matches interfaces.md
3. Determine correct behavior (may need human decision)
4. Fix implementation or update contract (with justification in decisions.md)

### 8. Fix Integration Issues

Common issues and fixes:

| Issue | Cause | Fix |
|-------|-------|-----|
| Import error | Missing module | Check path, add __init__.py |
| Type mismatch | Interface drift | Update to match contract |
| Missing dependency | Not injected | Wire up in composition root |
| Test failure | Stub vs real impl | Update test or impl |
| **Contract test failure** | **Semantic mismatch** | **Align behavior or update contract** |
| **Multiple contract conflicts** | **Consumers disagree** | **Human decision required** |

For each issue:
1. Identify root cause
2. Determine which unit's implementation is correct
3. Fix the other
4. Re-run tests **including contract tests**
5. Document in decisions.md if significant

**Semantic mismatch resolution:**
```markdown
## Semantic Mismatch: UserRepository.find_by_id

**Contract tests say:**
- Unit 3 expects: returns None for missing
- Unit 4 expects: raises NotFoundError for missing

**Provider implements:**
- Returns None for missing

**Resolution:**
Option A: Keep provider behavior, update Unit 4's expectations
Option B: Change provider to raise, update Unit 3's expectations

**Decision:** [Chosen option + rationale]
**Updated:** interfaces.md, contract tests, implementation
```

### 8. Post-Integration Cleanup

```bash
# Remove worktrees
git worktree list
git worktree remove ../project-unit-1-models
git worktree remove ../project-unit-2-repos
# ... etc

# Optionally delete branches
git branch -d unit-1-models unit-2-repos unit-3-api unit-4-frontend
```

### 10. Output Integration Report

```markdown
## Integration Complete

### Merge Summary
| Unit | Status | Conflicts | Unit Tests | Contract Tests |
|------|--------|-----------|------------|----------------|
| 1. models | ✅ Merged | 0 | ✅ Pass | N/A (provider) |
| 2. repos | ✅ Merged | 0 | ✅ Pass | ✅ 3/3 pass |
| 3. api | ✅ Merged | 1 (resolved) | ✅ Pass | ✅ 5/5 pass |
| 4. frontend | ✅ Merged | 0 | ✅ Pass | ✅ 2/2 pass |

### Midway Smoke Result
- Performed after: Unit 1 + Unit 2
- Status: ✅ Passed
- Issues caught early: 0

### Conflicts Resolved
1. interfaces.md - Combined additions from all units

### Semantic Mismatches Resolved
1. `find_by_id` return behavior - Aligned on returning None (documented in decisions.md)

### Integration Issues Fixed
1. UserService return type mismatch - Updated to use DTO
2. Missing repository injection in API - Added to composition root

### Test Results
- Unit tests: 147 passing
- **Contract tests: 10 passing**
- Integration tests: 23 passing
- E2E tests: 5 passing
- Coverage: 87%

### Documentation Updated
- [x] architecture.md - Final state
- [x] interfaces.md - Combined from all units
- [x] decisions.md - Combined from all units + semantic resolutions
- [x] learnings.md - Combined from all units

### Worktrees Removed
- ../project-unit-1-models
- ../project-unit-2-repos
- ../project-unit-3-api
- ../project-unit-4-frontend

### Next Steps
1. Run `/swarm-verify` for final verification
2. Run `/review-oop all` for OOP compliance check
3. Update README.md with setup instructions
4. Create PR or tag release
```

### 11. Auto-PR Creation (MCP)

If GitHub MCP is available and all gates pass, automatically create PR:

```
MCP github: create_pull_request({
  owner: "{repo-owner}",
  repo: "{repo-name}",
  title: "Integration: All {N} units merged - Contracts Verified",
  body: "{integration-report-as-markdown}",
  head: "main",
  base: "production",
  draft: false,
  labels: ["integration", "contracts-verified", "swarm-complete"]
})
```

The PR body includes:
- Full integration report
- Contract test summary with pass/fail status
- Semantic mismatches resolved
- All decisions made during integration

```markdown
## Auto-PR Created ✅

**PR #42:** Integration: All 13 units merged - Contracts Verified

**URL:** https://github.com/owner/repo/pull/42

### Contract Test Summary
- Total: 27 contract tests
- Passed: 27 ✅
- Failed: 0

### Semantic Conflicts Resolved
- 0 conflicts (all units aligned)

### CI Status
- Workflow triggered: ✅
- Monitoring: https://github.com/owner/repo/actions/runs/12345
```

---

## MCP Commands Reference

### Git MCP
```
MCP git: worktree_list()
MCP git: branch_merge(source, target)
MCP git: conflict_analyze(branch1, branch2)
MCP git: rollback_merge()
```

### Pytest MCP
```
MCP pytest: run_tests(paths, markers, fail_fast)
MCP pytest: run_contracts(paths)
MCP pytest: get_coverage()
```

### GitHub MCP
```
MCP github: create_pull_request(owner, repo, title, body, head, base)
MCP github: add_labels(owner, repo, issue_number, labels)
MCP github: trigger_workflow(owner, repo, workflow_id)
MCP github: get_workflow_status(owner, repo, run_id)
```

### 9. Create Pull Request (MCP)

If github-mcp-server is available, automatically create a PR:

```
MCP github: create_pull_request({
  owner: "{repo-owner}",
  repo: "{repo-name}",
  head: "integration-{timestamp}",
  base: "main",
  title: "Integration: {project-name} - {unit-count} units merged",
  body: generate_pr_body(),
  draft: false
})
```

**PR Body Template:**
```markdown
## Integration Summary

### Units Merged
| Unit | Branch | Contract Tests | Status |
|------|--------|---------------|--------|
| 1. Value Objects | unit-1-value-objects | N/A | ✅ Merged |
| 5. Auth Service | unit-5-auth-service | 10/10 pass | ✅ Merged |
| 6. App Service | unit-6-app-service | 17/17 pass | ✅ Merged |

### Contract Test Results
- **Total contracts:** 27
- **Passed:** 27
- **Failed:** 0
- **Semantic conflicts resolved:** 0

### Test Results
- Unit tests: 147/147 ✅
- Contract tests: 27/27 ✅
- Integration tests: 23/23 ✅
- Coverage: 87%

### Decisions Made During Integration
- [List from decisions.md]

### Reviewers
- Auto-assigned based on CODEOWNERS

---
*Generated by TDD-OOP Swarm Framework*
```

### 10. Trigger CI Workflow (MCP)

```
MCP github: trigger_workflow({
  owner: "{repo-owner}",
  repo: "{repo-name}",
  workflow_id: "ci.yml",
  ref: "integration-{timestamp}",
  inputs: {
    run_contract_tests: true,
    run_integration_tests: true,
    coverage_threshold: 80
  }
})
```

Monitor workflow status:
```
MCP github: get_workflow_run_status({
  owner: "{repo-owner}",
  repo: "{repo-name}",
  run_id: "{run-id}"
})
```

Returns:
```json
{
  "status": "in_progress",
  "conclusion": null,
  "jobs": [
    {"name": "unit-tests", "status": "completed", "conclusion": "success"},
    {"name": "contract-tests", "status": "completed", "conclusion": "success"},
    {"name": "integration-tests", "status": "in_progress", "conclusion": null}
  ]
}
```

### 11. Post-Integration Actions (MCP)

If all CI checks pass:
```
MCP github: add_labels({
  owner: "{repo-owner}",
  repo: "{repo-name}",
  issue_number: "{pr-number}",
  labels: ["ready-for-review", "contracts-verified", "integration-complete"]
})

MCP github: request_reviewers({
  owner: "{repo-owner}",
  repo: "{repo-name}",
  pull_number: "{pr-number}",
  reviewers: ["tech-lead", "senior-dev"]
})
```

If CI checks fail:
```
MCP github: create_issue({
  owner: "{repo-owner}",
  repo: "{repo-name}",
  title: "Integration CI Failure: {failure-summary}",
  body: "## CI Failure\n\n{detailed-failure-info}\n\n### Contract Test Failures\n{contract-failures}",
  labels: ["bug", "integration", "ci-failure"]
})
```
