# Resilience Contracts

Define expected behavior under failure conditions. Failure modes are designed, not discovered in production.

---

## Failure Mode Definitions

### Database Unavailable

| Aspect | Contract |
|--------|----------|
| **Detection** | Connection timeout > 5s OR 3 consecutive failures |
| **Response** | Return 503 Service Unavailable within 5s |
| **Circuit Breaker** | Opens after 3 failures in 30s window |
| **Recovery** | Half-open after 30s, closes after 3 successes |
| **Degradation** | Serve cached data if available (stale-while-revalidate) |
| **Logging** | ERROR: `database_unavailable`, include retry count |
| **Alerting** | Page on-call after 1 minute |

```python
# Expected behavior test
def test_database_unavailable_returns_503_within_timeout():
    """System returns 503 within 5 seconds when database is down."""
    with database_unavailable():
        start = time.time()
        response = client.get("/api/users/123")
        elapsed = time.time() - start
        
        assert response.status_code == 503
        assert elapsed < 5.0
        assert "database" in response.json()["error"].lower()
```

### External API Timeout

| Aspect | Contract |
|--------|----------|
| **Detection** | Response time > configured timeout (default 10s) |
| **Response** | Operation-specific fallback or 504 Gateway Timeout |
| **Retry** | Exponential backoff: 1s, 2s, 4s (max 3 retries) |
| **Circuit Breaker** | Opens after 5 timeouts in 60s window |
| **Fallback** | Use cached value, default value, or graceful degradation |
| **Logging** | WARN: `external_api_timeout`, include service name |

```python
# Expected behavior test
def test_payment_gateway_timeout_retries_with_backoff():
    """Payment gateway timeout triggers exponential backoff retry."""
    retry_times = []
    
    with payment_gateway_timeout(record_calls=retry_times):
        with pytest.raises(PaymentGatewayUnavailable):
            payment_service.process(order)
    
    assert len(retry_times) == 4  # Initial + 3 retries
    assert retry_times[1] - retry_times[0] >= 1.0  # 1s backoff
    assert retry_times[2] - retry_times[1] >= 2.0  # 2s backoff
    assert retry_times[3] - retry_times[2] >= 4.0  # 4s backoff
```

### Cache Unavailable

| Aspect | Contract |
|--------|----------|
| **Detection** | Redis connection failed |
| **Response** | Bypass cache, hit database directly |
| **Performance Impact** | Latency may increase 2-5x |
| **Degradation** | Full functionality maintained, just slower |
| **Logging** | WARN: `cache_unavailable`, every 60s (not per-request) |
| **Recovery** | Automatic reconnection with backoff |

```python
# Expected behavior test
def test_cache_unavailable_falls_back_to_database():
    """When cache is down, requests succeed via database."""
    with cache_unavailable():
        # Should still work, just slower
        response = client.get("/api/users/123")
        assert response.status_code == 200
```

### Message Queue Unavailable

| Aspect | Contract |
|--------|----------|
| **Detection** | Publish timeout > 5s OR connection lost |
| **Response** | Store message locally for retry |
| **Local Storage** | SQLite or filesystem queue (max 10,000 messages) |
| **Retry** | Background job retries every 30s |
| **Data Loss** | Zero message loss for up to 24h outage |
| **Alerting** | WARN after 5 min, CRITICAL after 30 min |

```python
# Expected behavior test
def test_queue_unavailable_stores_locally():
    """Messages are stored locally when queue is unavailable."""
    with queue_unavailable():
        order_service.create_order(order)
        
        # Order created successfully
        assert order_repo.find_by_id(order.id) is not None
        
        # Message stored for retry
        assert local_queue.count() == 1
    
    # When queue recovers, message is delivered
    with queue_available():
        retry_pending_messages()
        assert local_queue.count() == 0
```

### Downstream Service Unavailable

| Aspect | Contract |
|--------|----------|
| **Detection** | 5xx responses OR connection refused |
| **Circuit Breaker** | Opens after 10 failures in 60s |
| **Fallback** | Service-specific (cached data, defaults, or error) |
| **User Impact** | Graceful degradation preferred over hard failure |
| **Recovery** | Half-open after 60s |

---

## Circuit Breaker Configuration

```yaml
circuit_breakers:
  database:
    failure_threshold: 3
    success_threshold: 3
    timeout: 30s
    half_open_requests: 1
    
  payment_gateway:
    failure_threshold: 5
    success_threshold: 5
    timeout: 60s
    half_open_requests: 3
    
  notification_service:
    failure_threshold: 10
    success_threshold: 5
    timeout: 120s
    half_open_requests: 5
```

### Circuit Breaker States

```
         ┌─────────────────────────────────────────────────────────┐
         │                                                         │
         │    ┌──────────┐   failures >= threshold   ┌──────────┐ │
         │    │  CLOSED  │ ───────────────────────► │   OPEN   │ │
         │    │ (normal) │                           │ (failing)│ │
         │    └────▲─────┘                           └────┬─────┘ │
         │         │                                      │       │
         │         │ successes >= threshold        timeout│       │
         │         │                                      │       │
         │    ┌────┴─────┐                           ┌────▼─────┐ │
         │    │HALF-OPEN │ ◄────────────────────────│ HALF-OPEN│ │
         │    │(testing) │   success                │ (testing)│ │
         │    └──────────┘                           └──────────┘ │
         │         │                                              │
         │         │ failure                                      │
         │         └──────────────────────────────────────────────┘
         │                          (back to OPEN)
         │
         └─────────────────────────────────────────────────────────
```

---

## Retry Policies

### Idempotent Operations

| Operation | Max Retries | Backoff | Jitter |
|-----------|-------------|---------|--------|
| GET requests | 3 | Exponential (1s, 2s, 4s) | ±500ms |
| Database reads | 3 | Linear (100ms) | ±50ms |
| Cache operations | 2 | None (immediate) | None |

### Non-Idempotent Operations

| Operation | Max Retries | Strategy |
|-----------|-------------|----------|
| POST (create) | 0 | No retry (use idempotency key) |
| Payments | 0 | No retry (manual resolution) |
| Notifications | 3 | Idempotency key required |

### Idempotency Keys

```python
# Idempotency key format
idempotency_key = f"{user_id}:{operation}:{unique_reference}:{timestamp_hour}"

# Example: Order creation
idempotency_key = f"{user.id}:create_order:{cart_id}:{datetime.utcnow().strftime('%Y%m%d%H')}"
```

---

## Timeout Configuration

| Operation | Timeout | Rationale |
|-----------|---------|-----------|
| HTTP request (total) | 30s | User patience limit |
| Database query | 5s | Long queries should be async |
| External API | 10s | Varies by service SLA |
| Cache operation | 100ms | Should be fast or skip |
| Message publish | 5s | Queue backpressure |
| DNS resolution | 2s | Infrastructure issue |
| TLS handshake | 5s | Network issues |

---

## Graceful Degradation Modes

### Feature Degradation Matrix

| Feature | Full Mode | Degraded Mode | Offline Mode |
|---------|-----------|---------------|--------------|
| Search | Real-time | Cached results | "Search unavailable" |
| Recommendations | ML model | Popular items | Hide section |
| User profile | Full data | Cached data | Basic info only |
| Order history | All orders | Last 10 orders | "Temporarily unavailable" |
| Payments | All methods | Card only | Queue for later |

### Degradation Triggers

```yaml
degradation:
  search:
    trigger: "search_service_circuit_open"
    fallback: "cached_popular_searches"
    user_message: "Showing cached results"
    
  recommendations:
    trigger: "ml_service_latency > 500ms"
    fallback: "popular_items"
    user_message: null  # Silent degradation
    
  payments:
    trigger: "payment_gateway_error_rate > 50%"
    fallback: "alternative_gateway"
    user_message: "Processing may take longer than usual"
```

---

## Testing Resilience

### Chaos Engineering Scenarios

```python
# tests/resilience/test_chaos.py

@pytest.mark.chaos
class TestResilienceContracts:
    """
    Chaos engineering tests to verify resilience contracts.
    Run with: pytest tests/resilience/ -m chaos --chaos-enabled
    """
    
    def test_survives_database_latency_spike(self, chaos_client):
        """System handles sudden database latency increase."""
        with chaos_client.inject_latency("database", latency_ms=2000):
            # Some requests should succeed (circuit open)
            # Others should fail fast
            responses = [client.get("/api/users") for _ in range(10)]
            
            success_count = sum(1 for r in responses if r.status_code == 200)
            fast_fail_count = sum(1 for r in responses if r.status_code == 503)
            
            # At least some should succeed, others fail fast
            assert success_count >= 3
            assert fast_fail_count >= 3
            
            # No response should take more than 5s
            assert all(r.elapsed.total_seconds() < 5 for r in responses)
    
    def test_recovers_after_dependency_restored(self, chaos_client):
        """System recovers when dependency comes back online."""
        # Inject failure
        with chaos_client.kill_service("payment-gateway"):
            response = client.post("/api/orders", json=order_data)
            assert response.status_code == 503
        
        # Wait for circuit half-open
        time.sleep(30)
        
        # Should recover
        response = client.post("/api/orders", json=order_data)
        assert response.status_code == 201
    
    def test_handles_cascading_failure(self, chaos_client):
        """Failure in one service doesn't cascade to others."""
        with chaos_client.kill_service("recommendation-service"):
            # Recommendations fail
            rec_response = client.get("/api/recommendations")
            assert rec_response.status_code == 503
            
            # But orders still work
            order_response = client.post("/api/orders", json=order_data)
            assert order_response.status_code == 201
```

---

## Incident Response Playbook Links

| Failure Mode | Runbook |
|--------------|---------|
| Database unavailable | `/runbooks/database-outage.md` |
| Payment gateway down | `/runbooks/payment-failures.md` |
| High latency | `/runbooks/latency-investigation.md` |
| Memory pressure | `/runbooks/memory-issues.md` |
| Disk full | `/runbooks/disk-space.md` |

---

## Cross-References

| Contract | Resilience Impact |
|----------|------------------|
| `ops-contracts.md` | Health check configuration, resource limits |
| `observability-contracts.md` | Circuit breaker metrics, error logging |
| `interfaces.md` | Timeout behaviors in interface contracts |
