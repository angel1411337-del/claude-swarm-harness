---
name: swarm-verify
description: Use this skill when the user asks to "verify work", "check completion", "validate unit", or needs to verify completed work units meet requirements.
version: 1.0.0
---

Final verification and documentation before shipping.

## Arguments

```
$ARGUMENTS = (optional flags)
  quick               # Fast check (tests + lint)
  full                # Comprehensive (default)
  --rlm               # Enhanced: Contract coverage, drift detection, risk assessment
```

---

## Pre-flight Check (Pipeline Enforcement)

Before starting, verify:

1. **Check that units have been integrated** — `git log --oneline -10` should show merge commits from `/swarm-integrate`, or all unit code should be on the current branch
2. **Check `.claude/docs/architecture.md`** — Must exist for verification context

If integration hasn't happened, warn:
> "⚠️ Units may not be integrated yet. Run `/swarm-integrate` first, or confirm you want to verify the current branch as-is."

## ⚠️ GATE 0: Commit Check (MANDATORY)

**Verification with uncommitted work is invalid.**

Before ANY verification steps, check git status:

```bash
git status --short
```

### If Output is Empty
```
# Working tree clean - proceed to verification
```

### If Output Shows Changes
```
 M src/something.py
?? tests/new_test.py
```

**STOP. Do not proceed with verification.**

1. Commit the changes first:
```bash
git add -A
git commit -m "Unit X: [description of work]"
```

2. Verify clean:
```bash
git status --short
# Should output nothing
```

3. Then proceed with verification below.

### Why This Gate Exists

| Scenario | Problem |
|----------|---------|
| Verify passes, no commit | Work is lost if terminal closes |
| Verify passes, human thinks "done" | `/swarm-sync` can't see uncommitted work |
| Verify passes, integration fails | No git history to debug |

**Rule: If `git status` shows anything, you are not ready to verify.**

---

## RLM Enhancement (v3.0)

When `--rlm` flag is provided, verification includes deep codebase analysis:

| Feature | Standard Verify | With --rlm |
|---------|----------------|------------|
| Test results | Pass/fail counts | + Coverage gaps analysis |
| Contract check | Tests pass | + Contract coverage report |
| Documentation | Exists/missing | + Drift detection |
| Risk assessment | None | Automated risk report |
| Diagrams | None | Current architecture visualization |

### When to Use --rlm

- Before production releases
- After major integrations
- For compliance/audit documentation
- When you need visual architecture verification

## MCP Enhancement

When MCP servers are available, verification is automated and comprehensive:

| Gate | Manual | MCP-Enhanced |
|------|--------|--------------|
| Test execution | Run pytest manually | mcp-pytest-runner with structured results |
| Contract enforcement | Parse output manually | Automatic pass/fail with semantic analysis |
| Quality checks | Run linters manually | mcp-server-analyzer integration |
| PR creation | Manual PR | github-mcp auto-creates PR on all gates pass |

## Process

### 1. Run Full Test Suite

#### Option A: MCP-Enhanced (if mcp-pytest-runner available)

```
MCP pytest: run_full_suite({
  paths: {
    unit: "tests/unit/",
    contracts: "tests/contracts/",
    integration: "tests/integration/"
  },
  markers: {
    contracts: ["contract"],
    integration: ["integration"]
  },
  collect_coverage: true,
  fail_fast: false,
  structured_output: true
})
```

Returns structured results:
```json
{
  "suites": {
    "unit": {"passed": 147, "failed": 0, "skipped": 3},
    "contracts": {"passed": 27, "failed": 0, "skipped": 0},
    "integration": {"passed": 23, "failed": 0, "skipped": 0}
  },
  "coverage": {
    "overall": 87,
    "by_module": {
      "src/domain": 95,
      "src/services": 88,
      "src/api": 75
    }
  },
  "contract_validation": {
    "consumers_satisfied": ["unit-5", "unit-6", "unit-7"],
    "providers_compliant": ["unit-4"],
    "semantic_conflicts": []
  }
}
```

**Contract Test Gate (MCP-Enforced):**
```
MCP pytest: validate_consumer_contracts({
  contract_paths: "tests/contracts/",
  fail_on_semantic_conflict: true
})
```

If any contract test fails:
- MCP returns detailed failure with consumer/provider info
- Identifies semantic mismatch
- Blocks verification with actionable error

#### Option B: Manual (fallback)

```bash
# Unit tests
{test-command}

# Contract tests (REQUIRED - catches semantic drift)
pytest tests/contracts/ -v

# Integration tests
{integration-test-command}

# E2E tests (if applicable)
{e2e-test-command}
```

Report:
```markdown
## Test Results
- Unit: 147/147 passing ✅
- **Contract: 10/10 passing ✅**
- Integration: 23/23 passing ✅
- E2E: 5/5 passing ✅
- Coverage: 87%
```

**Contract tests are a ship-blocking gate.** If any contract test fails, the project is not ready to ship. This indicates semantic drift between units that must be resolved.

### 2. Code Quality Checks

```bash
# Linter
{lint-command}

# Type checker (if applicable)
{type-check-command}

# Security scan (if available)
{security-scan-command}
```

### 3. OOP Compliance Review

Spawn `oop-enforcer` agent to review entire codebase:

For each class:
- Score on SOLID principles
- Identify remaining smells
- Flag any critical issues

Aggregate results:
```markdown
## OOP Compliance

### Class Scores
| Class | SRP | DIP | Encap | Tests | Overall |
|-------|-----|-----|-------|-------|---------|
| User | 5 | 5 | 5 | 5 | 5.0 |
| Order | 4 | 5 | 4 | 5 | 4.5 |
| UserService | 4 | 4 | 4 | 4 | 4.0 |
| ... | ... | ... | ... | ... | ... |

### Average: 4.3/5

### Issues Found
- [MINOR] OrderService has 2 responsibilities (validation + persistence)
- [MINOR] Some value objects could be extracted (address fields)

### Recommendations
1. Consider extracting OrderValidator
2. Create Address value object
```

### 4. Test Quality Review

Spawn `test-architect` agent:

```markdown
## Test Quality

### Coverage by Area
| Area | Coverage | Quality |
|------|----------|---------|
| Domain | 95% | Excellent |
| Services | 88% | Good |
| Controllers | 75% | Adequate |
| Utils | 60% | Needs work |

### Contract Test Coverage
| Interface | Contract Tests | Consumers Covered |
|-----------|----------------|-------------------|
| UserRepository | 5 tests | API, Frontend |
| OrderService | 3 tests | Frontend |
| PaymentGateway | 4 tests | API |

### Missing Critical Tests
- None identified ✅

### Missing Contract Tests
- [ ] All cross-unit interfaces have contract tests
- [ ] All critical semantics documented in contract tests

### Test Smells Found
- 2 slow tests (>1s) - consider mocking
- 1 flaky test candidate - timing dependent
```

### 5. Documentation Verification

Check all docs are complete:

```markdown
## Documentation Status

### Code Documentation
- [ ] All public classes have docstrings
- [ ] Complex methods documented
- [ ] README.md complete

### Project Documentation
- [x] architecture.md - Complete
- [x] interfaces.md - Complete
- [x] decisions.md - X entries
- [x] learnings.md - Y entries
- [ ] API documentation (if applicable)
```

### 6. Optional Guard Verification (if enabled)

Check which guards are enabled by looking for contract docs:

#### DevOps Guard (if `ops-contracts.md` exists)

```bash
# Run infrastructure tests
pytest tests/ops/ -m ops -v
```

Verify:
- [ ] `ops-contracts.md` is complete (no TODOs)
- [ ] All environment variables documented
- [ ] Health endpoints implemented and tested
- [ ] Dockerfile builds successfully
- [ ] CI pipeline defined

#### DataOps Guard (if `data-contracts.md` exists)

```bash
# Run data quality tests
pytest tests/data/ -m data -v
```

Verify:
- [ ] `data-contracts.md` is complete
- [ ] Schema matches documented contracts
- [ ] Data quality rules pass
- [ ] Migration scripts tested
- [ ] No breaking changes without deprecation

#### MLOps Guard (if `model-contracts.md` exists)

```bash
# Run model quality tests
pytest tests/ml/ -m ml -v
```

Verify:
- [ ] `model-contracts.md` is complete
- [ ] `evals.md` is complete
- [ ] All models meet quality thresholds
- [ ] No regression from previous versions
- [ ] Latency requirements met
- [ ] Rollback plan documented

### 7. Generate Final Documentation

If not already done:

**README.md:**
```markdown
# {Project Name}

## Overview
{From architecture.md}

## Setup
```bash
{setup commands}
```

## Running
```bash
{run commands}
```

## Testing
```bash
{test commands}
```

## Architecture
See `.claude/docs/architecture.md`

## Contributing
See `.claude/docs/decisions.md` for design decisions.
```

**CHANGELOG.md:**
```markdown
# Changelog

## [1.0.0] - {date}

### Added
- {Feature 1}
- {Feature 2}
- ...

### Architecture
- {Key design decision 1}
- {Key design decision 2}
```

### 8. Final CLAUDE.md Update

Consolidate all learnings:

```markdown
## Final Conventions
{All conventions discovered during development}

## Known Limitations
{Anything that didn't get done or has caveats}

## Future Improvements
{Ideas for v2}

## Learnings Summary
{Key insights from the project}
```

### 9. Output Verification Report

```markdown
## Verification Complete ✅

### Quality Metrics
| Metric | Value | Status |
|--------|-------|--------|
| Test Coverage | 87% | ✅ Good |
| Unit Tests | 147/147 | ✅ All pass |
| **Contract Tests** | **10/10** | **✅ All pass** |
| Integration Tests | 23/23 | ✅ All pass |
| Lint Errors | 0 | ✅ Clean |
| Type Errors | 0 | ✅ Clean |
| OOP Score | 4.3/5 | ✅ Good |
| Security Issues | 0 critical | ✅ Clean |

### Contract Test Summary
| Interface | Tests | Status |
|-----------|-------|--------|
| UserRepository | 5 | ✅ Pass |
| OrderService | 3 | ✅ Pass |
| PaymentGateway | 2 | ✅ Pass |

### Optional Guard Results (if enabled)

#### DevOps Guard
| Check | Status |
|-------|--------|
| ops-contracts.md complete | ✅ |
| Health endpoints implemented | ✅ |
| Infrastructure tests | ✅ 5/5 pass |
| Dockerfile builds | ✅ |

#### DataOps Guard
| Check | Status |
|-------|--------|
| data-contracts.md complete | ✅ |
| Schema matches contracts | ✅ |
| Data quality tests | ✅ 8/8 pass |
| Migration scripts tested | ✅ |

#### MLOps Guard
| Check | Status |
|-------|--------|
| model-contracts.md complete | ✅ |
| evals.md complete | ✅ |
| Model quality thresholds | ✅ All met |
| Model tests | ✅ 12/12 pass |
| No regression from previous | ✅ |

### Documentation
| Doc | Status |
|-----|--------|
| README.md | ✅ Complete |
| architecture.md | ✅ Complete |
| interfaces.md | ✅ Complete |
| decisions.md | ✅ 12 entries |
| learnings.md | ✅ 8 entries |
| CHANGELOG.md | ✅ Generated |

### Files Changed
- Source: 45 files
- Tests: 32 files (including contract tests)
- Docs: 8 files

### Ship Readiness Checklist
- [x] All unit tests passing
- [x] **All contract tests passing** (no semantic drift)
- [x] All integration tests passing
- [x] OOP compliance > 4.0
- [x] Documentation complete
- [x] **Optional guards passing** (if enabled)

### Ready to Ship
The project has passed all verification checks.

Next steps:
1. Final review of README.md
2. Tag release: `git tag -a v1.0.0 -m "Initial release"`
3. Push: `git push origin main --tags`
```

---

## RLM Enhanced Verification (`--rlm`)

When invoked with `--rlm`, spawns the RLM Inspector agent for comprehensive analysis.

### Enhanced Verification Process

#### 1. Contract Coverage Analysis

Goes beyond "tests pass" to analyze contract completeness:

```
RLM: analyze_contract_coverage({
  interfaces_doc: ".claude/docs/interfaces.md",
  contract_tests: "tests/contracts/",
  implementations: "src/"
})
```

**Output:**

```markdown
## Contract Coverage Report

### Coverage by Interface

| Interface | Methods | Covered | Coverage | Status |
|-----------|---------|---------|----------|--------|
| UserRepository | 5 | 5 | 100% | ✅ Full |
| OrderService | 4 | 3 | 75% | ⚠️ Partial |
| PaymentGateway | 3 | 0 | 0% | ❌ None |

### Missing Contracts

#### OrderService.cancel_order()
- **Risk:** HIGH (payment reversal logic)
- **Consumers:** API Layer, Background Worker
- **Recommendation:** Add contract test before ship

#### PaymentGateway (entire interface)
- **Risk:** CRITICAL (financial transactions)
- **Consumers:** OrderService
- **Recommendation:** BLOCKING - Add contracts before ship

### Contract Quality

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| Interface coverage | 67% | 100% | ❌ Below target |
| Method coverage | 73% | 90% | ⚠️ Below target |
| Critical path coverage | 80% | 100% | ⚠️ Below target |
```

#### 2. Documentation Drift Detection

Compares docs to actual code:

```
RLM: detect_documentation_drift({
  docs: [
    ".claude/docs/architecture.md",
    ".claude/docs/interfaces.md",
    ".claude/docs/decisions.md",
    "README.md"
  ],
  code: "src/"
})
```

**Output:**

```markdown
## Documentation Drift Report

### architecture.md

| Section | Documented | Actual | Status |
|---------|------------|--------|--------|
| Services | 3 services | 4 services | ⚠️ DRIFT |
| Databases | PostgreSQL | PostgreSQL | ✅ Match |
| External APIs | 2 integrations | 2 integrations | ✅ Match |

**Drift Details:**
- Line 45: Documents 3 services, but `PaymentGateway` service exists undocumented
- Recommendation: Add PaymentGateway to architecture diagram

### interfaces.md

| Interface | Documented Methods | Actual Methods | Status |
|-----------|-------------------|----------------|--------|
| UserRepository | 3 | 5 | ⚠️ DRIFT (+2) |
| OrderService | 4 | 4 | ✅ Match |

**Drift Details:**
- UserRepository: `find_by_email()` and `find_all()` not documented

### decisions.md
✅ No drift detected (decisions match implementation)
```

#### 3. Risk Assessment

Analyzes codebase for potential issues:

```
RLM: assess_risks({
  check: [
    "uncovered_critical_paths",
    "undocumented_interfaces",
    "missing_contracts",
    "complexity_hotspots",
    "dependency_risks"
  ]
})
```

**Output:**

```markdown
## Risk Assessment

### Critical Risks (Block Ship)

#### ❌ PaymentGateway has no contract tests
- **Impact:** Payment processing could silently break
- **Probability:** HIGH (no behavioral guarantees)
- **Recommendation:** Add contract tests before shipping

### High Risks (Should Fix)

#### ⚠️ OrderService.cancel_order() untested
- **Impact:** Refund logic could fail
- **Probability:** MEDIUM
- **Recommendation:** Add contract test

#### ⚠️ 2 undocumented methods in UserRepository
- **Impact:** Future developers may break behavior
- **Probability:** LOW
- **Recommendation:** Document in interfaces.md

### Medium Risks (Track)

#### Complexity hotspot: OrderService
- **Cyclomatic complexity:** 15 (threshold: 10)
- **Recommendation:** Consider splitting into OrderProcessor + OrderValidator

### Low Risks (Informational)

- 3 TODO comments in codebase
- 2 deprecated method usages
```

#### 4. Generate Architecture Visualization

Creates current-state architecture diagrams:

```markdown
## Generated Architecture Diagrams

### C4 Context (System Level)
https://mermaidchart.com/d/c4-context-xyz

### C4 Container (Services)
https://mermaidchart.com/d/c4-container-xyz

### C4 Component (Per Module)
- Domain: https://mermaidchart.com/d/domain-xyz
- Services: https://mermaidchart.com/d/services-xyz
- API: https://mermaidchart.com/d/api-xyz

### Dependency Graph
https://mermaidchart.com/d/dependencies-xyz

### Contract Map
https://mermaidchart.com/d/contracts-xyz
```

### RLM Verify Report Format

```markdown
## Verification Complete (RLM Enhanced)

### Executive Summary

| Category | Status | Details |
|----------|--------|---------|
| Tests | ✅ Pass | 197/197 passing |
| Contract Coverage | ⚠️ Partial | 73% (target: 90%) |
| Documentation | ⚠️ Drift | 3 items out of sync |
| OOP Compliance | ✅ Pass | 4.3/5 |
| Risk Assessment | ❌ Critical | 1 critical, 2 high risks |

### Ship Decision

**❌ NOT READY TO SHIP**

**Blocking Issues:**
1. PaymentGateway has no contract tests (CRITICAL)

**Should Fix Before Ship:**
1. OrderService.cancel_order() needs contract test
2. Update interfaces.md with undocumented methods
3. Update architecture.md with PaymentGateway

---

### Detailed Reports

#### Test Results
| Suite | Passed | Failed | Skipped |
|-------|--------|--------|---------|
| Unit | 147 | 0 | 3 |
| Contract | 27 | 0 | 0 |
| Integration | 23 | 0 | 0 |

#### Contract Coverage
| Interface | Coverage | Status |
|-----------|----------|--------|
| UserRepository | 100% | ✅ |
| OrderService | 75% | ⚠️ |
| PaymentGateway | 0% | ❌ BLOCKING |

#### Documentation Status
| Document | Status | Issues |
|----------|--------|--------|
| architecture.md | ⚠️ Drift | Missing PaymentGateway |
| interfaces.md | ⚠️ Drift | 2 undocumented methods |
| decisions.md | ✅ Current | - |
| README.md | ✅ Current | - |

#### Risk Summary
| Level | Count | Action |
|-------|-------|--------|
| Critical | 1 | Block ship |
| High | 2 | Should fix |
| Medium | 1 | Track |
| Low | 2 | Informational |

---

### Architecture Diagrams

1. **System Context:** https://mermaidchart.com/d/context
2. **Container View:** https://mermaidchart.com/d/containers
3. **Contract Map:** https://mermaidchart.com/d/contracts
4. **Risk Heatmap:** https://mermaidchart.com/d/risks

---

### Recommended Actions

1. **BLOCKING:** Add PaymentGateway contract tests
   ```bash
   # Create contract test file
   touch tests/contracts/test_payment_gateway.py
   # Add tests for: charge(), refund(), get_status()
   ```

2. **HIGH:** Add OrderService.cancel_order() contract test

3. **MEDIUM:** Update documentation
   - Add find_by_email, find_all to interfaces.md
   - Add PaymentGateway to architecture.md

---

### After Fixes, Re-run:
```bash
/swarm-verify --rlm
```

Expected result: All checks pass, ready to ship.
```

### Comparison: Standard vs RLM Verify

| Aspect | Standard Verify | RLM Verify |
|--------|----------------|------------|
| **Test reporting** | Pass/fail counts | + Coverage analysis |
| **Contract check** | Did tests pass? | What's NOT tested? |
| **Documentation** | Does it exist? | Does it match code? |
| **Risk assessment** | None | Automated risk report |
| **Diagrams** | None | Auto-generated architecture |
| **Ship decision** | Implied | Explicit with blockers |
| **Time** | ~30 seconds | ~2 minutes |
| **Use when** | Quick check | Pre-production release |
