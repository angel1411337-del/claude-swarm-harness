# Shared Test Fixtures

Reusable test factories and builders used across all test categories.

## Philosophy

- **One source of truth:** A `UserBuilder` used in unit tests is the same one used in contract tests and integration tests
- **Builder pattern:** Fluent interface for constructing test objects with sensible defaults
- **Immutable builds:** Each `.build()` returns a new instance; builders are reusable
- **Minimal coupling:** Builders depend only on domain objects, not on test frameworks

---

## Directory Structure

```
tests/
├── fixtures/
│   ├── __init__.py          # Export all builders
│   ├── builders/
│   │   ├── __init__.py
│   │   ├── user_builder.py
│   │   ├── order_builder.py
│   │   └── ...
│   ├── factories/
│   │   ├── __init__.py
│   │   └── fake_repository.py
│   └── data/
│       └── sample_data.json
├── unit/
├── contracts/
├── integration/
└── conftest.py              # Pytest fixtures using builders
```

---

## Builder Pattern

### Template

```python
# tests/fixtures/builders/user_builder.py

from dataclasses import dataclass, field
from typing import Optional
from uuid import uuid4
from datetime import datetime

from app.domain.user import User
from app.domain.value_objects import UserId, Email

@dataclass
class UserBuilder:
    """
    Builder for User domain objects.
    
    Usage:
        user = UserBuilder().build()  # Default user
        user = UserBuilder().with_email("custom@test.com").build()
        user = UserBuilder().with_id("123").with_email("test@test.com").build()
    """
    
    _id: Optional[str] = None
    _email: Optional[str] = None
    _name: Optional[str] = None
    _created_at: Optional[datetime] = None
    _is_active: bool = True
    
    def with_id(self, id: str) -> "UserBuilder":
        """Set custom user ID."""
        return UserBuilder(
            _id=id,
            _email=self._email,
            _name=self._name,
            _created_at=self._created_at,
            _is_active=self._is_active,
        )
    
    def with_email(self, email: str) -> "UserBuilder":
        """Set custom email."""
        return UserBuilder(
            _id=self._id,
            _email=email,
            _name=self._name,
            _created_at=self._created_at,
            _is_active=self._is_active,
        )
    
    def with_name(self, name: str) -> "UserBuilder":
        """Set custom name."""
        return UserBuilder(
            _id=self._id,
            _email=self._email,
            _name=name,
            _created_at=self._created_at,
            _is_active=self._is_active,
        )
    
    def inactive(self) -> "UserBuilder":
        """Create inactive user."""
        return UserBuilder(
            _id=self._id,
            _email=self._email,
            _name=self._name,
            _created_at=self._created_at,
            _is_active=False,
        )
    
    def created_at(self, dt: datetime) -> "UserBuilder":
        """Set creation timestamp."""
        return UserBuilder(
            _id=self._id,
            _email=self._email,
            _name=self._name,
            _created_at=dt,
            _is_active=self._is_active,
        )
    
    def build(self) -> User:
        """Build the User domain object."""
        return User(
            id=UserId(self._id or str(uuid4())),
            email=Email(self._email or f"user-{uuid4().hex[:8]}@test.com"),
            name=self._name or "Test User",
            created_at=self._created_at or datetime.utcnow(),
            is_active=self._is_active,
        )
    
    def build_dict(self) -> dict:
        """Build as dictionary (useful for API tests)."""
        user = self.build()
        return {
            "id": str(user.id),
            "email": str(user.email),
            "name": user.name,
            "created_at": user.created_at.isoformat(),
            "is_active": user.is_active,
        }
```

---

## Factory Pattern (for Repositories)

```python
# tests/fixtures/factories/fake_repository.py

from typing import Dict, Optional, List
from app.domain.user import User
from app.domain.value_objects import UserId, Email
from app.domain.repositories import UserRepository

class FakeUserRepository(UserRepository):
    """
    In-memory fake repository for testing.
    
    Use this in unit tests and contract tests.
    Integration tests should use the real repository with a test database.
    """
    
    def __init__(self):
        self._users: Dict[str, User] = {}
    
    def save(self, user: User) -> None:
        """Save or update user."""
        self._users[str(user.id)] = user
    
    def find_by_id(self, id: UserId) -> Optional[User]:
        """Find user by ID, returns None if not found."""
        return self._users.get(str(id))
    
    def find_by_email(self, email: Email) -> Optional[User]:
        """Find user by email, returns None if not found."""
        for user in self._users.values():
            if user.email == email:
                return user
        return None
    
    def find_all(self) -> List[User]:
        """Return all users."""
        return list(self._users.values())
    
    def delete(self, id: UserId) -> bool:
        """Delete user, returns True if existed."""
        if str(id) in self._users:
            del self._users[str(id)]
            return True
        return False
    
    # Test helpers (not part of the interface)
    
    def clear(self) -> None:
        """Clear all data (for test cleanup)."""
        self._users.clear()
    
    def seed(self, users: List[User]) -> None:
        """Seed with test data."""
        for user in users:
            self.save(user)
    
    def count(self) -> int:
        """Count users (for assertions)."""
        return len(self._users)
```

---

## Pytest Integration

```python
# tests/conftest.py

import pytest
from tests.fixtures.builders import UserBuilder, OrderBuilder
from tests.fixtures.factories import FakeUserRepository, FakeOrderRepository

# ============ Builders ============

@pytest.fixture
def user_builder():
    """Fresh UserBuilder for each test."""
    return UserBuilder()

@pytest.fixture
def order_builder():
    """Fresh OrderBuilder for each test."""
    return OrderBuilder()

# ============ Common Objects ============

@pytest.fixture
def default_user(user_builder):
    """A default valid user."""
    return user_builder.build()

@pytest.fixture
def inactive_user(user_builder):
    """An inactive user."""
    return user_builder.inactive().build()

# ============ Repositories ============

@pytest.fixture
def user_repo():
    """Fresh in-memory user repository."""
    return FakeUserRepository()

@pytest.fixture
def seeded_user_repo(user_repo, user_builder):
    """Repository pre-seeded with test users."""
    users = [
        user_builder.with_id("1").with_email("alice@test.com").build(),
        user_builder.with_id("2").with_email("bob@test.com").build(),
        user_builder.with_id("3").with_email("charlie@test.com").inactive().build(),
    ]
    user_repo.seed(users)
    return user_repo

# ============ Marker-specific fixtures ============

@pytest.fixture
def integration_db(request):
    """
    Real database for integration tests.
    Only available when running with -m integration.
    """
    if "integration" not in [m.name for m in request.node.iter_markers()]:
        pytest.skip("Integration tests require -m integration")
    
    # Setup test database
    from app.db import create_test_database, drop_test_database
    db = create_test_database()
    yield db
    drop_test_database()
```

---

## Usage Examples

### Unit Tests

```python
# tests/unit/test_user_service.py

class TestUserService:
    def test_create_user_assigns_id(self, user_repo, user_builder):
        service = UserService(user_repo)
        user = user_builder.with_email("new@test.com").build()
        
        created = service.create(user)
        
        assert created.id is not None
        assert user_repo.count() == 1
    
    def test_cannot_create_duplicate_email(self, seeded_user_repo, user_builder):
        service = UserService(seeded_user_repo)
        duplicate = user_builder.with_email("alice@test.com").build()
        
        with pytest.raises(DuplicateEmailError):
            service.create(duplicate)
```

### Contract Tests

```python
# tests/contracts/test_user_repository_contract.py

class TestUserRepositoryContract:
    """
    Contract tests for UserRepository interface.
    Written by: API unit (consumer)
    Tested against: FakeUserRepository and real PostgresUserRepository
    """
    
    @pytest.fixture(params=["fake", "postgres"])
    def repo(self, request, user_builder):
        if request.param == "fake":
            return FakeUserRepository()
        else:
            # Skip if not running integration tests
            pytest.importorskip("psycopg2")
            from app.infrastructure import PostgresUserRepository
            return PostgresUserRepository(test_connection())
    
    def test_find_by_id_returns_none_for_missing(self, repo):
        """CRITICAL: Returns None, not exception."""
        result = repo.find_by_id(UserId("nonexistent"))
        assert result is None
    
    def test_save_is_idempotent(self, repo, user_builder):
        """CRITICAL: Saving twice doesn't create duplicates."""
        user = user_builder.with_id("123").build()
        
        repo.save(user)
        repo.save(user)
        
        assert repo.find_by_id(UserId("123")) == user
```

### Integration Tests

```python
# tests/integration/test_user_api.py

@pytest.mark.integration
class TestUserAPI:
    def test_create_user_endpoint(self, client, user_builder):
        payload = user_builder.with_email("api@test.com").build_dict()
        
        response = client.post("/api/users", json=payload)
        
        assert response.status_code == 201
        assert response.json()["email"] == "api@test.com"
```

---

## Best Practices

1. **Builders are immutable:** Each method returns a new builder, originals unchanged
2. **Sensible defaults:** `UserBuilder().build()` should always produce a valid object
3. **Unique defaults:** Default emails/IDs should be unique (use uuid) to avoid collisions
4. **Minimal interface:** Only add builder methods for commonly varied attributes
5. **Test isolation:** Each test gets fresh builders/repos via fixtures
6. **Document semantics:** Contract tests should document critical behaviors in docstrings

---

## Adding New Builders

1. Create `tests/fixtures/builders/{entity}_builder.py`
2. Follow the immutable builder pattern above
3. Add `build()` and optionally `build_dict()` methods
4. Export from `tests/fixtures/builders/__init__.py`
5. Add pytest fixture in `tests/conftest.py`
6. Use in tests!
