# Architecture

This document follows the [C4 Model](https://c4model.com/) for visualizing software architecture.

---

## Level 1: System Context

*Who uses the system and what external systems does it interact with?*

### Users/Actors

| Actor | Description | Interaction |
|-------|-------------|-------------|
| [User Type] | [Who they are] | [How they interact] |

### External Systems

| System | Description | Integration Type | Data Exchanged |
|--------|-------------|------------------|----------------|
| [System] | [What it does] | [API/Event/File] | [What data] |

### Context Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     [System Name]                            │
│                                                              │
│  ┌─────────┐    ┌─────────────────────┐    ┌─────────────┐  │
│  │  User   │───►│   [Our System]      │◄───│ External    │  │
│  │  Type   │    │                     │    │ System      │  │
│  └─────────┘    └─────────────────────┘    └─────────────┘  │
│                           │                                  │
│                           ▼                                  │
│                    ┌─────────────┐                           │
│                    │  Database   │                           │
│                    └─────────────┘                           │
└─────────────────────────────────────────────────────────────┘
```

---

## Level 2: Container Diagram

*What are the deployable units (applications, databases, message queues)?*

### Containers

| Container | Technology | Purpose | Scaling |
|-----------|------------|---------|---------|
| [API Server] | [Python/FastAPI] | [Handles HTTP requests] | [Horizontal] |
| [Database] | [PostgreSQL] | [Primary data store] | [Vertical + Read replicas] |
| [Cache] | [Redis] | [Session/query cache] | [Cluster] |
| [Queue] | [RabbitMQ] | [Async job processing] | [Cluster] |

### Container Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         [System Name]                            │
│                                                                  │
│   ┌──────────────┐         ┌──────────────┐                     │
│   │   Web App    │────────►│   API        │                     │
│   │   (React)    │         │   (FastAPI)  │                     │
│   └──────────────┘         └──────┬───────┘                     │
│                                   │                              │
│                    ┌──────────────┼──────────────┐               │
│                    │              │              │               │
│                    ▼              ▼              ▼               │
│             ┌──────────┐  ┌──────────┐  ┌──────────────┐        │
│             │ Postgres │  │  Redis   │  │ Message Queue│        │
│             │    DB    │  │  Cache   │  │  (RabbitMQ)  │        │
│             └──────────┘  └──────────┘  └──────────────┘        │
│                                                  │               │
│                                                  ▼               │
│                                         ┌──────────────┐        │
│                                         │   Workers    │        │
│                                         │  (Celery)    │        │
│                                         └──────────────┘        │
└─────────────────────────────────────────────────────────────────┘
```

### Communication Patterns

| From | To | Protocol | Pattern | Notes |
|------|----|----------|---------|-------|
| Web App | API | HTTPS | Request/Response | REST API |
| API | Database | TCP | Connection Pool | Max 20 connections |
| API | Queue | AMQP | Publish | Fire-and-forget |
| Workers | Queue | AMQP | Subscribe | Acknowledge after processing |

---

## Level 3: Component Diagram

*What are the major structural building blocks within each container?*

### API Server Components

| Component | Responsibility | Dependencies |
|-----------|----------------|--------------|
| [Router] | HTTP routing, request validation | - |
| [Auth] | Authentication, authorization | Redis |
| [UserService] | User business logic | UserRepository |
| [OrderService] | Order business logic | OrderRepository, PaymentGateway |
| [UserRepository] | User data access | Database |
| [OrderRepository] | Order data access | Database |

### Component Diagram (API Server)

```
┌─────────────────────────────────────────────────────────────┐
│                        API Server                            │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │                      Router                          │    │
│  └─────────────────────────────────────────────────────┘    │
│           │                    │                │            │
│           ▼                    ▼                ▼            │
│  ┌──────────────┐    ┌──────────────┐   ┌──────────────┐    │
│  │  UserService │    │ OrderService │   │   Auth       │    │
│  └──────┬───────┘    └──────┬───────┘   └──────┬───────┘    │
│         │                   │                   │            │
│         ▼                   ▼                   ▼            │
│  ┌──────────────┐    ┌──────────────┐   ┌──────────────┐    │
│  │    User      │    │    Order     │   │    Redis     │    │
│  │  Repository  │    │  Repository  │   │    Cache     │    │
│  └──────────────┘    └──────────────┘   └──────────────┘    │
│         │                   │                                │
│         └─────────┬─────────┘                                │
│                   ▼                                          │
│           ┌──────────────┐                                   │
│           │   Database   │                                   │
│           └──────────────┘                                   │
└─────────────────────────────────────────────────────────────┘
```

---

## Level 4: Code (Interface Definitions)

*Detailed interface contracts - see `.claude/docs/interfaces.md`*

For each component, interfaces are defined in:
- **Protocol definitions:** `.claude/docs/interfaces.md`
- **OpenAPI specs:** `interfaces/*.yaml` (if enabled)
- **Contract tests:** `tests/contracts/`

### Interface Summary

| Interface | Provider | Consumers | Contract Tests |
|-----------|----------|-----------|----------------|
| `UserRepository` | data-models unit | api-layer unit | `test_user_repository_contract.py` |
| `OrderRepository` | data-models unit | api-layer unit | `test_order_repository_contract.py` |
| `PaymentGateway` | external | order-service | `test_payment_gateway_contract.py` |

→ See `interfaces.md` for full Protocol definitions
→ See `tests/contracts/` for contract test implementations

---

## Technology Stack

| Layer | Technology | Version | Notes |
|-------|------------|---------|-------|
| Language | Python | 3.11+ | Type hints required |
| Web Framework | FastAPI | 0.100+ | Async-first |
| ORM | SQLAlchemy | 2.0+ | Async support |
| Database | PostgreSQL | 15+ | Primary datastore |
| Cache | Redis | 7+ | Sessions, query cache |
| Queue | RabbitMQ | 3.12+ | Async jobs |
| Containerization | Docker | 24+ | Multi-stage builds |
| Orchestration | Kubernetes | 1.28+ | Production deployment |

---

## Quality Attributes

| Attribute | Requirement | Approach |
|-----------|-------------|----------|
| **Performance** | P99 < 200ms | Connection pooling, caching, async I/O |
| **Scalability** | 10K concurrent users | Horizontal scaling, stateless services |
| **Availability** | 99.9% uptime | Multi-AZ deployment, health checks |
| **Security** | OWASP Top 10 compliant | Input validation, parameterized queries |
| **Maintainability** | < 1 day to onboard | Clean architecture, comprehensive docs |

---

## Cross-References

| Document | Purpose |
|----------|---------|
| `decisions.md` | Why we chose this architecture |
| `interfaces.md` | Detailed interface contracts |
| `ops-contracts.md` | Deployment and infrastructure contracts |
| `data-contracts.md` | Schema and data quality contracts |
| `tasks.md` | Work unit assignments |
