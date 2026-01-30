---
name: mcp-integration
description: Use this skill when the user asks to "integrate MCP", "setup MCP server", "configure MCP", or needs to integrate Model Context Protocol servers.
version: 1.0.0
---

Intelligent MCP server usage for swarm coordination. This skill detects available MCP servers and uses them automatically, falling back to manual commands when unavailable.

## Detection

Before using MCP tools, check availability:

```bash
# Check if MCP is disabled
if [ "$SWARM_MCP_DISABLED" = "true" ]; then
  echo "MCP disabled by environment variable"
  # Use manual fallback
fi

# Check if mcp.json exists
if [ -f ".claude/mcp.json" ]; then
  echo "MCP configuration found"
fi
```

## Server-Specific Detection

### Git MCP (@cyanheads/git-mcp-server)

**Detection:**
```bash
npm list -g @cyanheads/git-mcp-server &> /dev/null && echo "Available"
```

**When Available - Use MCP:**
```
MCP git_status: {"path": "{worktree_path}"}
MCP git_worktree: {"action": "add", "path": "{path}", "branch": "{branch}"}
MCP git_diff: {"source": "{branch1}", "target": "{branch2}"}
MCP git_merge: {"branch": "{branch}", "message": "{message}"}
```

**Fallback - Use Bash:**
```bash
git status --short
git worktree add {path} -b {branch}
git diff {branch1}..{branch2}
git merge {branch} -m "{message}"
```

---

### Pytest MCP (mcp-pytest-runner)

**Detection:**
```bash
command -v uvx &> /dev/null && echo "Available"
```

**When Available - Use MCP:**
```
MCP discover_tests: {"path": "tests/contracts/"}
MCP run_tests: {"path": "tests/contracts/", "markers": "contract", "verbose": true}
```

Returns structured JSON:
```json
{
  "summary": {"passed": 27, "failed": 0},
  "tests": [{"node_id": "...", "outcome": "passed"}]
}
```

**Fallback - Use Bash:**
```bash
pytest --collect-only tests/contracts/
pytest tests/contracts/ -v --tb=short
```

Parse output manually for pass/fail counts.

---

### GitHub MCP (@github/mcp-server)

**Detection:**
```bash
npm list -g @github/mcp-server &> /dev/null && [ -n "$GITHUB_TOKEN" ] && echo "Available"
```

**When Available - Use MCP:**
```
MCP create_pull_request: {
  "owner": "{owner}",
  "repo": "{repo}",
  "title": "{title}",
  "body": "{body}",
  "head": "{head_branch}",
  "base": "{base_branch}"
}

MCP create_issue: {
  "owner": "{owner}",
  "repo": "{repo}",
  "title": "{title}",
  "body": "{body}",
  "labels": ["contract-failure"]
}
```

**Fallback - Use GitHub CLI:**
```bash
gh pr create --title "{title}" --body "{body}" --head {head} --base {base}
gh issue create --title "{title}" --body "{body}" --label "contract-failure"
```

Or manual: "Create PR manually at https://github.com/{owner}/{repo}/compare/{base}...{head}"

---

## Integration Patterns

### Pattern 1: Worktree Operations (/swarm-spawn)

```
IF git-mcp available:
  FOR EACH unit in units:
    MCP git_worktree: {"action": "add", "path": "../{project}-unit-{n}", "branch": "unit-{n}"}
    
    IF error:
      REPORT: "Failed to create worktree for Unit {n}: {error}"
      
ELSE:
  FOR EACH unit in units:
    git worktree add ../{project}-unit-{n} -b unit-{n}
```

### Pattern 2: Conflict Detection (/swarm-sync)

```
IF git-mcp available:
  worktrees = MCP git_worktree: {"action": "list"}
  
  FOR EACH worktree in worktrees:
    status = MCP git_status: {"path": worktree.path}
    
    IF status.staged OR status.unstaged:
      changes.append({worktree, status})
      
  # Detect semantic conflicts
  FOR EACH pair in active_worktrees:
    diff = MCP git_diff: {"source": pair[0], "target": pair[1]}
    
    IF diff contains same file:
      ANALYZE for semantic conflict
      
ELSE:
  # Manual worktree iteration
  for dir in ../*-unit-*; do
    git -C "$dir" status --short
  done
```

### Pattern 3: Contract Test Enforcement (/swarm-verify)

```
IF pytest-mcp available:
  # Discovery
  tests = MCP discover_tests: {"path": "tests/contracts/", "pattern": "test_*.py"}
  
  REPORT: "Found {tests.count} contract tests"
  
  # Execution
  results = MCP run_tests: {"markers": "contract", "verbose": true}
  
  IF results.summary.failed > 0:
    # Structured failure handling
    FOR EACH failure in results.tests WHERE outcome = "failed":
      EXTRACT consumer, provider from test markers
      
      IF github-mcp available:
        MCP create_issue: {
          "title": "Contract Failure: {test_name}",
          "body": "Consumer: {consumer}\nProvider: {provider}\nError: {failure.message}",
          "labels": ["contract-failure", consumer, provider]
        }
        
    BLOCK: "Contract tests failed. Fix before proceeding."
    
  ELSE:
    REPORT: "All {results.summary.passed} contract tests passing ✅"
    
ELSE:
  # Manual pytest
  pytest tests/contracts/ -v --tb=short
  # Parse output for pass/fail
```

### Pattern 4: Auto-PR Creation (/swarm-integrate)

```
IF github-mcp available AND all gates passed:
  # Build PR body from swarm status
  body = generate_pr_summary(units, contracts, oop_scores)
  
  pr = MCP create_pull_request: {
    "title": "Integration: {batch_description}",
    "body": body,
    "head": "integration-{batch}",
    "base": "main",
    "labels": ["contracts-verified", "oop-compliant"]
  }
  
  REPORT: "PR created: {pr.url}"
  
ELIF gh available:
  gh pr create --title "..." --body "..." --head integration-{batch} --base main
  
ELSE:
  REPORT: "Create PR manually at https://github.com/{owner}/{repo}/compare/main...integration-{batch}"
```

---

## Structured Results Handling

### MCP Returns JSON

When MCP is available, always expect structured JSON:

```json
{
  "success": true,
  "data": { ... },
  "metadata": {
    "duration": 1.23,
    "timestamp": "2025-01-28T12:00:00Z"
  }
}
```

### Error Handling

MCP errors are also structured:

```json
{
  "success": false,
  "error": {
    "code": "BRANCH_EXISTS",
    "message": "Branch 'unit-5' already exists",
    "context": {
      "branch": "unit-5",
      "existing_worktree": "../project-unit-5"
    }
  }
}
```

Use this structure for actionable error messages.

---

## Best Practices

### 1. Always Check Availability First
Don't assume MCP is available. Check before each operation.

### 2. Graceful Degradation
Every MCP operation must have a bash fallback.

### 3. Preserve Structured Data
When MCP returns JSON, use it for richer reporting.

### 4. Log MCP Usage
```
[MCP:git] git_status on ../project-unit-5
[MCP:pytest] run_tests with marker=contract
[FALLBACK:bash] git status --short (git-mcp unavailable)
```

### 5. Timeout Handling
MCP operations have timeouts. Handle gracefully:
```
IF MCP timeout:
  WARN: "MCP operation timed out, falling back to bash"
  USE fallback
```

---

## Environment Variables

| Variable | Effect |
|----------|--------|
| `SWARM_MCP_DISABLED=true` | Force manual mode |
| `GITHUB_TOKEN` | Enable GitHub MCP |
| `MCP_LOG_LEVEL=debug` | Verbose MCP logging |
| `MCP_TIMEOUT=60000` | Timeout in ms |
