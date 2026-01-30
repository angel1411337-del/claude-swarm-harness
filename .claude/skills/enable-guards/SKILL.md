---
name: enable-guards
description: Use this skill when the user asks to "enable guards", "setup quality gates", "add code quality checks", or needs to configure guard rails for code quality.
version: 1.0.0
---

Enable optional guard agents for DevOps, DataOps, or MLOps contracts.

## Arguments
$ARGUMENTS = guard type(s) to enable: "devops", "dataops", "mlops", or "all"

## Process

### 1. Parse Arguments

Determine which guards to enable:
- `devops` → Infrastructure, CI/CD, deployment contracts
- `dataops` → Schema, data quality, pipeline contracts  
- `mlops` → Model, evaluation, inference contracts
- `all` → Enable all guards

### 2. Create Contract Documents

#### If DevOps enabled:

Create `.claude/docs/ops-contracts.md`:
```markdown
# Operational Contracts

## Environment Variables

| Variable | Required | Default | Description | Sensitive |
|----------|----------|---------|-------------|-----------|
| DATABASE_URL | Yes | - | Database connection | Yes |
| PORT | No | 8080 | Server port | No |

## Ports & Networking

| Service | Port | Protocol | Exposed |
|---------|------|----------|---------|
| API | 8080 | HTTP | Yes |

## Health Checks

| Endpoint | Method | Expected | Timeout |
|----------|--------|----------|---------|
| /health | GET | 200 OK | 5s |
| /ready | GET | 200 OK | 5s |

## Dependencies

| Dependency | Type | Required | Health Check |
|------------|------|----------|--------------|

## Startup Order

1. [Define startup order]

## Rollback Criteria

- [Define rollback triggers]
```

Create `tests/ops/` directory with sample test file.

#### If DataOps enabled:

Create `.claude/docs/data-contracts.md`:
```markdown
# Data Contracts

## Schema Contracts

### [Table Name]

**Owner:** [service]
**Consumers:** [services]

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|

**Invariants:**
- [Define invariants]

**Breaking Change Policy:**
- Column removal: 30-day deprecation
- Type change: Migration required

## Data Quality Rules

### Freshness

| Dataset | Max Staleness | Check Frequency |
|---------|---------------|-----------------|

### Completeness

| Table | Column | Min Fill Rate |
|-------|--------|---------------|

### Uniqueness

| Table | Columns | Must Be Unique |
|-------|---------|----------------|

### Referential Integrity

| Child Table | Child Column | Parent Table | Parent Column |
|-------------|--------------|--------------|---------------|
```

Create `tests/data/` directory with sample test file.

#### If MLOps enabled:

Create `.claude/docs/model-contracts.md`:
```markdown
# Model Contracts

## Model Registry

| Model | Version | Status | Owner | Last Updated |
|-------|---------|--------|-------|--------------|

## Model: [model-name]

### Input Schema

```json
{
  "field": "type (required/optional)"
}
```

### Output Schema

```json
{
  "field": "type"
}
```

### Performance Requirements

| Metric | Requirement | Current |
|--------|-------------|---------|
| Latency P50 | < Xms | - |
| Latency P99 | < Xms | - |

### Quality Thresholds (Promotion Gates)

| Metric | Minimum | Target | Current |
|--------|---------|--------|---------|

### Rollback Criteria

- [Define rollback triggers]
```

Create `.claude/docs/evals.md`:
```markdown
# Model Evaluations

## Evaluation Datasets

| Dataset | Size | Last Updated | Purpose |
|---------|------|--------------|---------|

## Evaluation Schedule

| Model | Frequency | Trigger |
|-------|-----------|---------|

## Promotion Workflow

Training → Validation → Staging → Shadow → Canary → Production

### Gate Criteria

| Gate | Criteria |
|------|----------|
| Validation | Metrics meet minimum on val set |
| Staging | Metrics meet minimum on test set |
| Shadow | No distribution shift vs production |
| Canary | No business KPI degradation |
```

Create `tests/ml/` directory with sample test file.

### 3. Update CLAUDE.md

Add enabled guards section:

```markdown
## Enabled Guards

- [x] DevOps Guard - ops-contracts.md
- [x] DataOps Guard - data-contracts.md  
- [x] MLOps Guard - model-contracts.md, evals.md
```

### 4. Update swarm-verify Integration

Document that verify should run guard-specific tests:

```markdown
## Guard Verification Commands

DevOps: `pytest tests/ops/ -m ops`
DataOps: `pytest tests/data/ -m data`
MLOps: `pytest tests/ml/ -m ml`
```

### 5. Output Summary

```markdown
## Guards Enabled

### DevOps Guard ✅
- Created: .claude/docs/ops-contracts.md
- Created: tests/ops/
- Agent: .claude/agents/devops-guard.md
- Verify: `pytest tests/ops/ -m ops`

### DataOps Guard ✅
- Created: .claude/docs/data-contracts.md
- Created: tests/data/
- Agent: .claude/agents/dataops-guard.md
- Verify: `pytest tests/data/ -m data`

### MLOps Guard ✅
- Created: .claude/docs/model-contracts.md
- Created: .claude/docs/evals.md
- Created: tests/ml/
- Agent: .claude/agents/mlops-guard.md
- Verify: `pytest tests/ml/ -m ml`

### Next Steps

1. Fill in contract documents with your specific requirements
2. Load guard agents when working on related units:
   - `/swarm-kickoff unit-1 --load devops-guard`
3. Contract tests will run during `/swarm-verify`
```

---

## Guard Integration Points

### In `/swarm-kickoff`

When guards are enabled, plans should include:

```markdown
### DevOps Contracts (if enabled)
- Environment variables needed: [list]
- Health endpoints: [list]

### Data Contracts (if enabled)
- Tables owned: [list]
- Schema changes: [list]

### Model Contracts (if enabled)
- Models used: [list]
- Quality thresholds: [list]
```

### In `/swarm-verify`

When guards are enabled, add verification gates:

```markdown
## DevOps Verification (if enabled)
- [ ] ops-contracts.md complete
- [ ] Infrastructure tests pass

## DataOps Verification (if enabled)
- [ ] data-contracts.md complete
- [ ] Data quality tests pass

## MLOps Verification (if enabled)
- [ ] model-contracts.md complete
- [ ] Model quality tests pass
- [ ] evals.md complete
```
