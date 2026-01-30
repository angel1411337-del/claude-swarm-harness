# OpenAPI Interface Contracts

Machine-readable interface definitions using OpenAPI 3.0 and JSON Schema.

## When to Use

| Approach | Use Case |
|----------|----------|
| Markdown only (`interfaces.md`) | Simple projects, human documentation |
| OpenAPI + Markdown | APIs with external consumers, auto-generation |
| JSON Schema | Complex domain objects, validation |

---

## Directory Structure

```
interfaces/
├── README.md                    # This file
├── openapi.yaml                 # Full API specification
├── schemas/
│   ├── user.schema.json         # User domain object
│   ├── order.schema.json        # Order domain object
│   └── common.schema.json       # Shared types (Money, Email, etc.)
└── examples/
    ├── user.example.json
    └── order.example.json
```

---

## OpenAPI Template

```yaml
# interfaces/openapi.yaml
openapi: 3.0.3
info:
  title: [Project Name] API
  version: 1.0.0
  description: |
    Internal API contracts for [Project Name].
    
    This specification defines:
    - Request/response schemas
    - Error formats
    - Semantic behaviors (in operation descriptions)

servers:
  - url: http://localhost:8080
    description: Local development
  - url: https://api.staging.example.com
    description: Staging
  - url: https://api.example.com
    description: Production

tags:
  - name: Users
    description: User management operations
  - name: Orders
    description: Order processing operations

paths:
  /api/users:
    post:
      operationId: createUser
      summary: Create a new user
      tags: [Users]
      description: |
        Creates a new user account.
        
        **Semantic Contract:**
        - Email must be unique (409 if duplicate)
        - Returns created user with generated ID
        - Timestamps set automatically
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateUserRequest'
            example:
              email: "user@example.com"
              name: "John Doe"
      responses:
        '201':
          description: User created successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/User'
        '400':
          $ref: '#/components/responses/ValidationError'
        '409':
          description: Email already exists
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Error'
              example:
                code: "DUPLICATE_EMAIL"
                message: "A user with this email already exists"

  /api/users/{userId}:
    get:
      operationId: getUserById
      summary: Get user by ID
      tags: [Users]
      description: |
        Retrieves a user by their unique ID.
        
        **Semantic Contract:**
        - Returns 404 if user not found (not an error object)
        - Soft-deleted users return 404
      parameters:
        - name: userId
          in: path
          required: true
          schema:
            type: string
            format: uuid
          example: "550e8400-e29b-41d4-a716-446655440000"
      responses:
        '200':
          description: User found
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/User'
        '404':
          description: User not found
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Error'

components:
  schemas:
    # ===== Domain Objects =====
    
    User:
      type: object
      description: User domain object
      required:
        - id
        - email
        - createdAt
      properties:
        id:
          type: string
          format: uuid
          description: Unique identifier
          readOnly: true
        email:
          type: string
          format: email
          description: User's email address (unique)
        name:
          type: string
          description: Display name
          maxLength: 255
        createdAt:
          type: string
          format: date-time
          description: Account creation timestamp
          readOnly: true
        updatedAt:
          type: string
          format: date-time
          description: Last update timestamp
          readOnly: true
        isActive:
          type: boolean
          description: Whether account is active
          default: true
    
    Order:
      type: object
      description: Order domain object
      required:
        - id
        - userId
        - status
        - totalCents
        - currency
      properties:
        id:
          type: string
          format: uuid
          readOnly: true
        userId:
          type: string
          format: uuid
          description: Reference to user who placed order
        status:
          $ref: '#/components/schemas/OrderStatus'
        totalCents:
          type: integer
          minimum: 0
          description: Total amount in cents
        currency:
          type: string
          pattern: '^[A-Z]{3}$'
          description: ISO 4217 currency code
          example: "USD"
        items:
          type: array
          items:
            $ref: '#/components/schemas/OrderItem'
        createdAt:
          type: string
          format: date-time
          readOnly: true
    
    OrderItem:
      type: object
      required:
        - productId
        - quantity
        - priceCents
      properties:
        productId:
          type: string
          format: uuid
        quantity:
          type: integer
          minimum: 1
        priceCents:
          type: integer
          minimum: 0
    
    # ===== Enums =====
    
    OrderStatus:
      type: string
      enum:
        - pending
        - confirmed
        - shipped
        - delivered
        - cancelled
      description: |
        Order lifecycle status.
        
        Valid transitions:
        - pending → confirmed → shipped → delivered
        - pending → cancelled
        - confirmed → cancelled (with refund)
    
    # ===== Request Objects =====
    
    CreateUserRequest:
      type: object
      required:
        - email
      properties:
        email:
          type: string
          format: email
        name:
          type: string
          maxLength: 255
    
    CreateOrderRequest:
      type: object
      required:
        - userId
        - items
        - currency
      properties:
        userId:
          type: string
          format: uuid
        items:
          type: array
          minItems: 1
          items:
            $ref: '#/components/schemas/OrderItem'
        currency:
          type: string
          pattern: '^[A-Z]{3}$'
    
    # ===== Error Objects =====
    
    Error:
      type: object
      required:
        - code
        - message
      properties:
        code:
          type: string
          description: Machine-readable error code
        message:
          type: string
          description: Human-readable error message
        details:
          type: object
          additionalProperties: true
          description: Additional error context
    
    ValidationError:
      type: object
      required:
        - code
        - message
        - errors
      properties:
        code:
          type: string
          enum: ["VALIDATION_ERROR"]
        message:
          type: string
        errors:
          type: array
          items:
            type: object
            properties:
              field:
                type: string
              message:
                type: string
              code:
                type: string

  responses:
    ValidationError:
      description: Request validation failed
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ValidationError'
          example:
            code: "VALIDATION_ERROR"
            message: "Request validation failed"
            errors:
              - field: "email"
                message: "Invalid email format"
                code: "INVALID_FORMAT"
```

---

## JSON Schema for Domain Objects

```json
// interfaces/schemas/user.schema.json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://example.com/schemas/user.json",
  "title": "User",
  "description": "User domain object schema",
  "type": "object",
  "required": ["id", "email", "createdAt"],
  "properties": {
    "id": {
      "type": "string",
      "format": "uuid",
      "description": "Unique identifier"
    },
    "email": {
      "$ref": "common.json#/$defs/Email"
    },
    "name": {
      "type": "string",
      "maxLength": 255
    },
    "createdAt": {
      "type": "string",
      "format": "date-time"
    },
    "updatedAt": {
      "type": "string",
      "format": "date-time"
    },
    "isActive": {
      "type": "boolean",
      "default": true
    }
  },
  "additionalProperties": false
}
```

```json
// interfaces/schemas/common.schema.json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://example.com/schemas/common.json",
  "title": "Common Types",
  "description": "Shared type definitions",
  "$defs": {
    "Email": {
      "type": "string",
      "format": "email",
      "pattern": "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$",
      "description": "Valid email address"
    },
    "Money": {
      "type": "object",
      "required": ["amountCents", "currency"],
      "properties": {
        "amountCents": {
          "type": "integer",
          "minimum": 0,
          "description": "Amount in smallest currency unit"
        },
        "currency": {
          "type": "string",
          "pattern": "^[A-Z]{3}$",
          "description": "ISO 4217 currency code"
        }
      },
      "additionalProperties": false
    },
    "UserId": {
      "type": "string",
      "format": "uuid",
      "description": "User identifier"
    },
    "OrderId": {
      "type": "string",
      "format": "uuid",
      "description": "Order identifier"
    },
    "Timestamp": {
      "type": "string",
      "format": "date-time",
      "description": "ISO 8601 timestamp"
    }
  }
}
```

---

## Auto-Generating Contract Tests

With OpenAPI specs, you can generate contract test skeletons:

```python
# scripts/generate_contract_tests.py

import yaml
from pathlib import Path

def generate_contract_tests(openapi_path: str, output_path: str):
    """Generate pytest contract tests from OpenAPI spec."""
    
    with open(openapi_path) as f:
        spec = yaml.safe_load(f)
    
    tests = []
    
    for path, methods in spec["paths"].items():
        for method, operation in methods.items():
            if method in ["get", "post", "put", "delete", "patch"]:
                test = generate_operation_test(path, method, operation)
                tests.append(test)
    
    write_test_file(output_path, tests)

def generate_operation_test(path: str, method: str, operation: dict) -> str:
    """Generate test for a single operation."""
    
    operation_id = operation.get("operationId", f"{method}_{path}")
    description = operation.get("description", "")
    
    # Extract semantic contracts from description
    semantic_notes = extract_semantic_contracts(description)
    
    return f'''
class Test{operation_id.title().replace("_", "")}Contract:
    """
    Contract tests for {method.upper()} {path}
    
    Semantic contracts:
{chr(10).join(f"    - {note}" for note in semantic_notes)}
    """
    
    @pytest.mark.contract
    def test_returns_expected_status_codes(self, client):
        """Verify documented status codes are returned."""
        # TODO: Implement based on responses in spec
        pass
    
    @pytest.mark.contract
    def test_response_matches_schema(self, client):
        """Verify response matches documented schema."""
        # TODO: Implement schema validation
        pass
'''
```

---

## Validation Integration

```python
# tests/contracts/test_openapi_compliance.py

import pytest
from jsonschema import validate, ValidationError
from openapi_spec_validator import validate_spec
import yaml

class TestOpenAPICompliance:
    """Validate that implementation matches OpenAPI spec."""
    
    @pytest.fixture
    def spec(self):
        with open("interfaces/openapi.yaml") as f:
            return yaml.safe_load(f)
    
    @pytest.mark.contract
    def test_openapi_spec_is_valid(self, spec):
        """Spec itself must be valid OpenAPI 3.0."""
        validate_spec(spec)
    
    @pytest.mark.contract
    def test_create_user_response_matches_schema(self, client, spec):
        """POST /api/users response matches User schema."""
        response = client.post("/api/users", json={
            "email": "test@example.com",
            "name": "Test User"
        })
        
        user_schema = spec["components"]["schemas"]["User"]
        
        # Should not raise ValidationError
        validate(response.json(), user_schema)
    
    @pytest.mark.contract
    def test_validation_error_format(self, client, spec):
        """400 errors match ValidationError schema."""
        response = client.post("/api/users", json={
            "email": "not-an-email"
        })
        
        assert response.status_code == 400
        
        error_schema = spec["components"]["schemas"]["ValidationError"]
        validate(response.json(), error_schema)
```

---

## Keeping Markdown and OpenAPI in Sync

If using both:

```markdown
<!-- .claude/docs/interfaces.md -->

# Interface Contracts

> **Note:** Machine-readable versions available in `interfaces/openapi.yaml`

## UserRepository

**OpenAPI ref:** `#/components/schemas/User`

```python
class UserRepository(Protocol):
    def find_by_id(self, id: UserId) -> Optional[User]:
        """Find user by ID. Returns None if not found."""
        ...
```

**Semantic contracts:** (also documented in OpenAPI `description`)
- Returns `None` for missing users, not exception
- Soft-deleted users return `None`
```

---

## Tools

| Tool | Purpose |
|------|---------|
| `openapi-spec-validator` | Validate spec syntax |
| `jsonschema` | Validate JSON against schemas |
| `datamodel-code-generator` | Generate Python models from schemas |
| `openapi-generator` | Generate client SDKs |
| `spectral` | Lint OpenAPI specs |
