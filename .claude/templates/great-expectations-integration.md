# Great Expectations Integration

Industry-standard data quality framework integration for DataOps guard.

## Overview

[Great Expectations](https://greatexpectations.io/) is the standard for data validation. It replaces custom data quality assertions with a battle-tested, well-documented framework.

---

## When to Use

| Scenario | Great Expectations | Custom Assertions |
|----------|-------------------|-------------------|
| Production data pipelines | ✅ Recommended | ❌ Avoid |
| ETL/ELT validation | ✅ Recommended | ❌ Avoid |
| Simple unit tests | ⚠️ Overkill | ✅ Fine |
| One-off analysis | ⚠️ Overkill | ✅ Fine |
| CI/CD data validation | ✅ Recommended | ❌ Avoid |

---

## Project Structure

```
project/
├── great_expectations/
│   ├── great_expectations.yml    # GE config
│   ├── expectations/
│   │   ├── users_suite.json      # User table expectations
│   │   └── orders_suite.json     # Order table expectations
│   ├── checkpoints/
│   │   └── data_quality_checkpoint.yml
│   └── plugins/
│       └── custom_expectations.py
├── tests/
│   └── data/
│       └── test_ge_integration.py
└── .claude/
    └── docs/
        └── data-contracts.md      # References GE suites
```

---

## Setup

```bash
# Install Great Expectations
pip install great_expectations

# Initialize in project
great_expectations init

# Connect to data source
great_expectations datasource new
```

---

## Mapping Data Contracts to Expectations

### From data-contracts.md

```markdown
## Users Table

| Column | Type | Nullable | Constraints |
|--------|------|----------|-------------|
| id | UUID | No | PK |
| email | VARCHAR(255) | No | UNIQUE |
| created_at | TIMESTAMP | No | DEFAULT NOW() |
```

### To Great Expectations Suite

```python
# great_expectations/expectations/users_suite.py

from great_expectations.core import ExpectationConfiguration

users_expectations = [
    # Schema expectations
    ExpectationConfiguration(
        expectation_type="expect_table_columns_to_match_set",
        kwargs={
            "column_set": ["id", "email", "created_at", "updated_at", "deleted_at"],
            "exact_match": False  # Allow additional columns
        }
    ),
    
    # NOT NULL constraints
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_not_be_null",
        kwargs={"column": "id"}
    ),
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_not_be_null",
        kwargs={"column": "email"}
    ),
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_not_be_null",
        kwargs={"column": "created_at"}
    ),
    
    # Type expectations
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_match_regex",
        kwargs={
            "column": "id",
            "regex": r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
        }
    ),
    
    # UNIQUE constraints
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_unique",
        kwargs={"column": "id"}
    ),
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_be_unique",
        kwargs={"column": "email"}
    ),
    
    # Business rules
    ExpectationConfiguration(
        expectation_type="expect_column_values_to_match_regex",
        kwargs={
            "column": "email",
            "regex": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        }
    ),
]
```

---

## Common Expectation Patterns

### Completeness (Fill Rate)

```python
# Column must be 100% filled
expect_column_values_to_not_be_null(column="email")

# Column must be at least 95% filled
expect_column_values_to_not_be_null(
    column="name",
    mostly=0.95  # Allow up to 5% nulls
)
```

### Uniqueness

```python
# Single column unique
expect_column_values_to_be_unique(column="email")

# Composite key unique
expect_compound_columns_to_be_unique(
    column_list=["user_id", "order_date"]
)
```

### Referential Integrity

```python
# Foreign key validation (requires cross-table validation)
expect_column_values_to_be_in_set(
    column="user_id",
    value_set=valid_user_ids  # From reference table
)

# Or use custom expectation for FK
expect_column_pair_values_to_be_in_set(
    column_A="user_id",
    column_B="user_id",
    value_pairs_set=valid_user_pairs
)
```

### Range/Value Constraints

```python
# Numeric range
expect_column_values_to_be_between(
    column="total_cents",
    min_value=0,
    max_value=100000000  # $1M max
)

# Enum values
expect_column_values_to_be_in_set(
    column="status",
    value_set=["pending", "confirmed", "shipped", "delivered", "cancelled"]
)

# Date range
expect_column_values_to_be_between(
    column="created_at",
    min_value="2020-01-01",
    max_value=datetime.utcnow().isoformat()
)
```

### Freshness

```python
# Data must be recent
expect_column_max_to_be_between(
    column="updated_at",
    min_value=(datetime.utcnow() - timedelta(hours=24)).isoformat(),
    max_value=datetime.utcnow().isoformat()
)
```

### Statistical Expectations

```python
# Mean value check
expect_column_mean_to_be_between(
    column="order_value",
    min_value=50,
    max_value=500
)

# Distribution check
expect_column_quantile_values_to_be_between(
    column="order_value",
    quantile_ranges={
        "quantiles": [0.25, 0.5, 0.75],
        "value_ranges": [[10, 50], [30, 100], [50, 200]]
    }
)
```

---

## Checkpoint Configuration

```yaml
# great_expectations/checkpoints/data_quality_checkpoint.yml
name: data_quality_checkpoint
config_version: 1.0
class_name: Checkpoint
run_name_template: "%Y%m%d-%H%M%S-data-quality"
validations:
  - batch_request:
      datasource_name: production_db
      data_connector_name: default_inferred_data_connector_name
      data_asset_name: users
    expectation_suite_name: users_suite
  - batch_request:
      datasource_name: production_db
      data_connector_name: default_inferred_data_connector_name
      data_asset_name: orders
    expectation_suite_name: orders_suite
action_list:
  - name: store_validation_result
    action:
      class_name: StoreValidationResultAction
  - name: update_data_docs
    action:
      class_name: UpdateDataDocsAction
  - name: send_slack_notification
    action:
      class_name: SlackNotificationAction
      slack_webhook: ${SLACK_WEBHOOK}
      notify_on: failure
```

---

## CI/CD Integration

```yaml
# .github/workflows/data-quality.yml
name: Data Quality Check

on:
  schedule:
    - cron: '0 * * * *'  # Hourly
  workflow_dispatch:

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: pip install great_expectations
      
      - name: Run data quality checkpoint
        env:
          DATABASE_URL: ${{ secrets.DATABASE_URL }}
        run: |
          great_expectations checkpoint run data_quality_checkpoint
      
      - name: Upload Data Docs
        if: always()
        uses: actions/upload-artifact@v3
        with:
          name: data-docs
          path: great_expectations/uncommitted/data_docs/
```

---

## Pytest Integration

```python
# tests/data/test_ge_integration.py

import pytest
import great_expectations as gx

class TestDataQualityWithGE:
    """
    Data quality tests using Great Expectations.
    Run with: pytest tests/data/ -m data
    """
    
    @pytest.fixture(scope="module")
    def ge_context(self):
        """Load GE context."""
        return gx.get_context()
    
    @pytest.fixture(scope="module")
    def users_validator(self, ge_context):
        """Create validator for users table."""
        batch_request = {
            "datasource_name": "production_db",
            "data_connector_name": "default_inferred_data_connector_name",
            "data_asset_name": "users",
        }
        return ge_context.get_validator(
            batch_request=batch_request,
            expectation_suite_name="users_suite"
        )
    
    @pytest.mark.data
    def test_users_table_valid(self, users_validator):
        """Users table passes all expectations."""
        results = users_validator.validate()
        
        assert results.success, f"Validation failed: {results.statistics}"
    
    @pytest.mark.data
    def test_checkpoint_passes(self, ge_context):
        """Full data quality checkpoint passes."""
        result = ge_context.run_checkpoint(
            checkpoint_name="data_quality_checkpoint"
        )
        
        assert result.success, "Data quality checkpoint failed"
```

---

## Custom Expectations

```python
# great_expectations/plugins/custom_expectations.py

from great_expectations.expectations.expectation import ColumnMapExpectation
from great_expectations.expectations.metrics import ColumnMapMetricProvider

class ExpectColumnValuesToBeValidUUID(ColumnMapExpectation):
    """Expect column values to be valid UUIDs."""
    
    map_metric = "column_values.uuid_valid"
    success_keys = ("mostly",)
    
    @classmethod
    @renderer(renderer_type="renderer.prescriptive")
    def _prescriptive_renderer(cls, configuration, result=None):
        return f"Values in column {configuration.kwargs['column']} must be valid UUIDs"

class ColumnValuesUUIDValid(ColumnMapMetricProvider):
    """Metric for UUID validation."""
    
    condition_metric_name = "column_values.uuid_valid"
    
    @condition_value
    def _value(cls, column, **kwargs):
        import re
        uuid_pattern = re.compile(
            r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
            re.IGNORECASE
        )
        return column.apply(lambda x: bool(uuid_pattern.match(str(x))))
```

---

## Data Docs

Great Expectations generates beautiful HTML documentation automatically:

```bash
# Generate and open Data Docs
great_expectations docs build
```

Reference Data Docs from `data-contracts.md`:

```markdown
## Users Table

**Great Expectations Suite:** `users_suite`
**Data Docs:** [View Validation History](/great_expectations/uncommitted/data_docs/index.html#users)

| Expectation | Description | Status |
|-------------|-------------|--------|
| Not null: id | ID must be present | ✅ Passing |
| Unique: email | Emails must be unique | ✅ Passing |
| Regex: email | Valid email format | ✅ Passing |
```

---

## Migration from Custom Assertions

### Before (Custom)

```python
def test_email_completeness(self, db_connection):
    result = db_connection.execute("""
        SELECT COUNT(*) as total, COUNT(email) as with_email
        FROM users
    """).fetchone()
    fill_rate = result['with_email'] / result['total']
    assert fill_rate == 1.0
```

### After (Great Expectations)

```python
validator.expect_column_values_to_not_be_null(column="email")
```

Benefits:
- Standardized API
- Automatic documentation
- Built-in reporting
- Integration ecosystem
- Community-maintained expectations

---

## Cross-Reference with Data Contracts

Update `.claude/docs/data-contracts.md` to reference GE suites:

```markdown
## Schema Contracts

### Users Table

**Great Expectations Suite:** `users_suite`

| Column | Type | Nullable | GE Expectation |
|--------|------|----------|----------------|
| id | UUID | No | `expect_column_values_to_not_be_null` + `expect_column_values_to_be_unique` |
| email | VARCHAR | No | `expect_column_values_to_match_regex` |

**Data Quality Rules:**
- See `great_expectations/expectations/users_suite.json` for full expectation list
- Run `great_expectations checkpoint run data_quality_checkpoint` to validate
```
