---
name: auto-pr
description: Use this skill when the user asks to "create PR automatically", "auto pull request", or needs to automatically create a pull request after verification passes.
version: 1.0.0
---

Automatically create pull requests when all verification gates pass.

## Arguments
$ARGUMENTS = branch name to create PR for (e.g., "unit-5-auth-service")

## Prerequisites

- GitHub MCP server configured with valid token
- All contract tests passing
- All quality gates passing
- No merge conflicts with target branch

## Process

### 1. Pre-flight Checks

Before creating PR, verify:

```
MCP pytest: run_tests({
  paths: ["tests/contracts/", "tests/unit/"],
  fail_fast: true
})
```

If tests fail → **ABORT PR creation**, report failures.

### 2. Check for Conflicts

```
MCP git: check_merge_conflicts({
  source: "$ARGUMENTS",
  target: "main"
})
```

If conflicts exist → **ABORT PR creation**, list conflicting files.

### 3. Generate PR Body

Collect information for PR description:

```markdown
## Summary

This PR merges `$ARGUMENTS` into `main`.

## Contract Tests

| Contract | Tests | Status |
|----------|-------|--------|
| IUserRepository | 10 | ✅ Pass |
| IApplicationRepository | 17 | ✅ Pass |

**All consumer contracts satisfied.**

## Changes

### Files Changed
- `src/services/auth_service.py` (new)
- `src/infrastructure/password_hasher.py` (new)
- `src/infrastructure/jwt_handler.py` (new)
- `tests/unit/test_auth_service.py` (new)
- `tests/contracts/test_user_repository_contract.py` (new)

### Interfaces Defined
- `IUserRepository` (consumer contract)
- `AuthService` (public API)

### Decisions Made
- Direct bcrypt over passlib (Python 3.14 compatibility)
- Token type claim in JWT payload

## Verification

- [x] Unit tests passing
- [x] Contract tests passing
- [x] Type checks passing
- [x] OOP compliance > 4.0
```

### 4. Create Pull Request (MCP)

```
MCP github: create_pull_request({
  owner: "{repo-owner}",
  repo: "{repo-name}",
  title: "Merge {$ARGUMENTS}: {unit-description}",
  body: "{generated-pr-body}",
  head: "$ARGUMENTS",
  base: "main",
  draft: false
})
```

Returns:
```json
{
  "number": 42,
  "url": "https://github.com/owner/repo/pull/42",
  "state": "open"
}
```

### 5. Add Labels (MCP)

```
MCP github: add_labels({
  owner: "{repo-owner}",
  repo: "{repo-name}",
  issue_number: 42,
  labels: ["swarm-unit", "contracts-verified", "auto-pr"]
})
```

### 6. Request Review (Optional)

If reviewers configured:

```
MCP github: request_reviewers({
  owner: "{repo-owner}",
  repo: "{repo-name}",
  pull_number: 42,
  reviewers: ["{configured-reviewers}"]
})
```

### 7. Output Result

```markdown
## Pull Request Created ✅

**PR #42:** Merge unit-5-auth-service: Authentication Service

**URL:** https://github.com/owner/repo/pull/42

### Status
- Contract Tests: ✅ All 27 passing
- Quality Gates: ✅ All passing
- Conflicts: ✅ None

### Next Steps
1. Review PR at the link above
2. Approve and merge when ready
3. Run `/swarm-sync` to propagate changes to other units

### Auto-Merge (if enabled)
PR will auto-merge when:
- CI pipeline passes
- Required reviews obtained
- No new conflicts
```

---

## Manual Fallback

If GitHub MCP is unavailable:

```bash
# Create PR via GitHub CLI
gh pr create \
  --title "Merge unit-5-auth-service: Authentication Service" \
  --body-file .claude/docs/pr-body.md \
  --base main \
  --head unit-5-auth-service

# Or create PR via web
echo "Create PR at: https://github.com/{owner}/{repo}/compare/main...unit-5-auth-service"
```

---

## Configuration

### Enable Auto-PR

In `.claude/docs/swarm-config.md`:

```markdown
## Auto-PR Settings

auto_pr_enabled: true
auto_pr_draft: false
auto_pr_labels: ["swarm-unit", "contracts-verified"]
auto_pr_reviewers: ["team-lead", "senior-dev"]
required_checks:
  - contract_tests
  - unit_tests
  - type_check
```

### Disable Auto-PR

Set `auto_pr_enabled: false` to require manual PR creation.

---

## Error Handling

### Contract Tests Failed
```
❌ Cannot create PR: 2 contract tests failing

Failures:
1. test_find_by_id_returns_none (test_user_repository_contract.py)
   - Expected: None
   - Actual: NotFoundError raised

2. test_save_is_idempotent (test_user_repository_contract.py)
   - Expected: No error on second save
   - Actual: DuplicateKeyError

Fix these issues and re-run /auto-pr
```

### Merge Conflicts
```
❌ Cannot create PR: Merge conflicts detected

Conflicting files:
- src/domain/entities/user.py
- src/domain/values/email.py

Resolution:
1. cd ../project-unit-5-auth-service
2. git fetch origin main
3. git merge origin/main
4. Resolve conflicts
5. Re-run /auto-pr
```

### GitHub Token Missing
```
❌ Cannot create PR: GitHub MCP not authenticated

Setup:
1. Create GitHub Personal Access Token with 'repo' scope
2. Set environment variable:
   export GITHUB_TOKEN=ghp_your_token_here
3. Restart Claude Code
4. Re-run /auto-pr
```
