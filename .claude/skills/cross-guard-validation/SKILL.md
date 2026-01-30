---
name: cross-guard-validation
description: Use this skill when the user asks to "cross-validate", "peer review", or needs cross-agent validation and verification.
version: 1.0.0
---

Validate consistency across all contract types to catch semantic drift between guards.

## Purpose

Individual guards validate their own contracts:
- `devops-guard` → `ops-contracts.md`
- `dataops-guard` → `data-contracts.md`
- `mlops-guard` → `model-contracts.md`
- `tdd-oop` → `interfaces.md`

But these contracts **reference each other**. This skill validates cross-references.

---

## Cross-Reference Matrix

| Source Contract | References | Validation |
|-----------------|------------|------------|
| `model-contracts.md` input schema | `data-contracts.md` table columns | Column names/types must match |
| `ops-contracts.md` DATABASE_URL | `data-contracts.md` connection | Same database referenced |
| `interfaces.md` Repository methods | `data-contracts.md` table structure | Method returns match schema |
| `data-contracts.md` API schemas | `interfaces.md` DTOs | Field names/types align |
| `model-contracts.md` feature deps | `ops-contracts.md` services | Required services exist |

---

## Validation Rules

### Rule 1: Model Inputs ↔ Data Schemas

```
FOR EACH model in model-contracts.md:
  FOR EACH input_field in model.input_schema:
    IF input_field.source == "database":
      VERIFY data-contracts.md contains matching column:
        - Table exists
        - Column exists
        - Type is compatible
        - Nullability matches (model expects non-null → column NOT NULL)
```

**Example Violation:**

```
model-contracts.md:
  fraud-detector input: { "user_account_age_days": "integer" }
  source: users.account_age_days

data-contracts.md:
  users table: account_created_at (TIMESTAMP)  # Column name mismatch!
```

### Rule 2: Ops Environment ↔ Data Connections

```
FOR EACH env_var in ops-contracts.md WHERE type == "connection_string":
  IF env_var references database:
    VERIFY data-contracts.md documents that database:
      - Database name matches
      - Tables referenced exist
      - Connection requirements align (SSL, pooling)
```

**Example Violation:**

```
ops-contracts.md:
  DATABASE_URL: postgresql://...orders_db

data-contracts.md:
  Documents only: users_db, analytics_db  # Missing orders_db!
```

### Rule 3: Interface Returns ↔ Data Schemas

```
FOR EACH interface in interfaces.md:
  FOR EACH method that returns domain object:
    IF domain object maps to database table:
      VERIFY data-contracts.md schema matches:
        - All returned fields exist in table
        - Types are compatible
        - Nullability preserved
```

**Example Violation:**

```
interfaces.md:
  UserRepository.find_by_id() -> User(id, email, phone)

data-contracts.md:
  users table: id, email  # Missing 'phone' column!
```

### Rule 4: API Schemas ↔ Interface DTOs

```
FOR EACH API endpoint in data-contracts.md:
  FOR EACH request/response schema:
    IF schema maps to interface DTO:
      VERIFY interfaces.md defines matching structure:
        - Field names match
        - Types compatible
        - Required fields align
```

### Rule 5: Model Features ↔ Ops Services

```
FOR EACH model in model-contracts.md:
  FOR EACH feature_dependency:
    VERIFY ops-contracts.md includes required service:
      - Service exists in dependencies
      - Health check defined
      - Startup order respects dependency
```

**Example Violation:**

```
model-contracts.md:
  fraud-detector feature: user_transaction_count_30d
  source: analytics service

ops-contracts.md:
  Dependencies: PostgreSQL, Redis  # Missing analytics service!
```

---

## Execution Process

### Step 1: Parse All Contracts

```python
# Pseudo-code for contract parsing
contracts = {
    "ops": parse_ops_contracts(".claude/docs/ops-contracts.md"),
    "data": parse_data_contracts(".claude/docs/data-contracts.md"),
    "model": parse_model_contracts(".claude/docs/model-contracts.md"),
    "interfaces": parse_interfaces(".claude/docs/interfaces.md"),
}
```

### Step 2: Build Dependency Graph

```python
dependencies = []

# Model → Data dependencies
for model in contracts["model"].models:
    for input_field in model.input_schema:
        if input_field.source:
            dependencies.append({
                "from": f"model:{model.name}.input.{input_field.name}",
                "to": f"data:{input_field.source}",
                "type": "schema_reference"
            })

# Interface → Data dependencies
for interface in contracts["interfaces"].interfaces:
    for method in interface.methods:
        if method.returns_domain_object:
            dependencies.append({
                "from": f"interface:{interface.name}.{method.name}",
                "to": f"data:{method.return_type.table}",
                "type": "schema_reference"
            })

# Ops → Data dependencies
for env_var in contracts["ops"].env_vars:
    if env_var.is_connection_string:
        dependencies.append({
            "from": f"ops:{env_var.name}",
            "to": f"data:{env_var.database}",
            "type": "connection_reference"
        })
```

### Step 3: Validate Each Dependency

```python
violations = []

for dep in dependencies:
    if dep["type"] == "schema_reference":
        source = resolve(dep["from"])
        target = resolve(dep["to"])
        
        if not target.exists():
            violations.append({
                "severity": "ERROR",
                "rule": "missing_reference",
                "message": f"{dep['from']} references {dep['to']} which doesn't exist",
                "fix": f"Add {dep['to']} to data-contracts.md or update {dep['from']}"
            })
        elif not types_compatible(source.type, target.type):
            violations.append({
                "severity": "ERROR",
                "rule": "type_mismatch",
                "message": f"{dep['from']} expects {source.type}, but {dep['to']} is {target.type}",
                "fix": f"Align types between contracts"
            })
```

### Step 4: Report Results

```markdown
## Cross-Guard Validation Results

### Summary
- ✅ 12 cross-references validated
- ❌ 2 violations found

### Violations

#### ERROR: Missing Reference
- **Source:** model:fraud-detector.input.user_account_age_days
- **Target:** data:users.account_age_days
- **Issue:** Column doesn't exist in data-contracts.md
- **Fix:** Add `account_age_days` column to users table in data-contracts.md

#### ERROR: Type Mismatch
- **Source:** interface:OrderRepository.find_by_id() returns Order.total
- **Target:** data:orders.total_cents (BIGINT)
- **Issue:** Interface returns `Decimal`, data contract defines `BIGINT`
- **Fix:** Update interface to use `int` or add Money value object mapping

### Cross-Reference Graph

```
model-contracts.md ──────► data-contracts.md
       │                         ▲
       │                         │
       ▼                         │
ops-contracts.md ◄─────── interfaces.md
```
```

---

## Integration with Swarm Commands

### In `/swarm-sync`

Add cross-guard validation after individual contract checks:

```markdown
## Sync Validation

### Individual Guards
- [ ] ops-contracts.md valid
- [ ] data-contracts.md valid
- [ ] model-contracts.md valid
- [ ] interfaces.md valid

### Cross-Guard Validation
- [ ] Model inputs match data schemas
- [ ] Ops connections match data sources
- [ ] Interface returns match data schemas
- [ ] API schemas match interface DTOs
- [ ] Model features have required services
```

### In `/swarm-verify`

Add as a gate before integration:

```markdown
## Integration Gates

### Standard Gates
- [ ] All unit tests pass
- [ ] All contract tests pass
- [ ] Code coverage >= threshold

### Cross-Guard Gate (NEW)
- [ ] Cross-guard validation passes
  - No missing references
  - No type mismatches
  - No orphaned contracts
```

---

## MCP Integration

If MCP servers are available, automate cross-guard validation:

```python
# With pytest-mcp
results = MCP_pytest.run_tests({
    "markers": "cross_guard",
    "verbose": True
})

if results.summary.failed > 0:
    # With github-mcp
    MCP_github.create_issue({
        "title": "Cross-Guard Contract Violation",
        "body": format_violations(results),
        "labels": ["contracts", "cross-guard", "blocking"]
    })
```

---

## Test Implementation

```python
# tests/contracts/test_cross_guard.py

import pytest
from pathlib import Path
import yaml

class TestCrossGuardContracts:
    """
    Cross-guard validation tests.
    Run with: pytest tests/contracts/ -m cross_guard
    """
    
    @pytest.fixture
    def contracts(self):
        """Load all contract documents."""
        docs_path = Path(".claude/docs")
        return {
            "ops": self._parse_ops(docs_path / "ops-contracts.md"),
            "data": self._parse_data(docs_path / "data-contracts.md"),
            "model": self._parse_model(docs_path / "model-contracts.md"),
            "interfaces": self._parse_interfaces(docs_path / "interfaces.md"),
        }
    
    @pytest.mark.cross_guard
    def test_model_inputs_reference_valid_data_columns(self, contracts):
        """Model input schemas must reference existing data columns."""
        if not contracts["model"]:
            pytest.skip("No model contracts defined")
        
        for model in contracts["model"]["models"]:
            for field in model.get("input_schema", {}).items():
                if "source" in field[1]:
                    table, column = field[1]["source"].split(".")
                    assert table in contracts["data"]["tables"], \
                        f"Model {model['name']} references unknown table: {table}"
                    assert column in contracts["data"]["tables"][table]["columns"], \
                        f"Model {model['name']} references unknown column: {table}.{column}"
    
    @pytest.mark.cross_guard
    def test_ops_connections_reference_documented_databases(self, contracts):
        """Ops connection strings must reference documented databases."""
        if not contracts["ops"]:
            pytest.skip("No ops contracts defined")
        
        for env_var in contracts["ops"].get("env_vars", []):
            if env_var.get("type") == "connection_string":
                db_name = self._extract_db_name(env_var["example"])
                assert db_name in contracts["data"].get("databases", []), \
                    f"Ops env var {env_var['name']} references undocumented database: {db_name}"
    
    @pytest.mark.cross_guard
    def test_model_features_have_required_services(self, contracts):
        """Model feature dependencies must have corresponding ops services."""
        if not contracts["model"]:
            pytest.skip("No model contracts defined")
        
        ops_services = {s["name"] for s in contracts["ops"].get("dependencies", [])}
        
        for model in contracts["model"]["models"]:
            for feature in model.get("feature_dependencies", []):
                if feature.get("service"):
                    assert feature["service"] in ops_services, \
                        f"Model {model['name']} requires service not in ops: {feature['service']}"
```

---

## When to Run

| Trigger | Action |
|---------|--------|
| Any contract file changed | Run cross-guard validation |
| `/swarm-sync` | Include in sync checks |
| `/swarm-verify` | Block if violations |
| Pre-commit hook | Warn on violations |
| CI pipeline | Fail build on violations |

---

## Severity Levels

| Severity | Description | Action |
|----------|-------------|--------|
| **ERROR** | Missing reference or type mismatch | Block integration |
| **WARNING** | Deprecated reference still in use | Warn, allow integration |
| **INFO** | Suggestion for improvement | Log only |
