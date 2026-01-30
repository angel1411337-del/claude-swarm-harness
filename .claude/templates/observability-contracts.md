# Observability Contracts

Contracts for traces, metrics, logs, and alerting. Based on OpenTelemetry standards.

---

## Required Traces

Distributed tracing requirements using OpenTelemetry semantic conventions.

### Trace Spans

| Operation | Span Name | Kind | Required Attributes |
|-----------|-----------|------|---------------------|
| HTTP Request | `HTTP {method} {route}` | SERVER | `http.method`, `http.route`, `http.status_code` |
| Database Query | `{db.system} {db.operation}` | CLIENT | `db.system`, `db.operation`, `db.statement` |
| External API | `HTTP {method}` | CLIENT | `http.method`, `http.url`, `http.status_code` |
| Message Publish | `{messaging.system} send` | PRODUCER | `messaging.system`, `messaging.destination` |
| Message Consume | `{messaging.system} receive` | CONSUMER | `messaging.system`, `messaging.destination` |
| Cache Operation | `{db.system} {db.operation}` | CLIENT | `db.system`, `db.operation`, `db.redis.database_index` |

### Business Operations

| Operation | Span Name | Required Attributes | Optional Attributes |
|-----------|-----------|---------------------|---------------------|
| Create User | `user.create` | `user.id`, `user.email_domain` | `user.referral_source` |
| Place Order | `order.create` | `order.id`, `user.id`, `order.total_cents` | `order.item_count` |
| Process Payment | `payment.process` | `order.id`, `payment.amount_cents`, `payment.provider` | `payment.method` |
| Send Notification | `notification.send` | `notification.type`, `notification.channel` | `user.id` |

### Span Attributes (Custom)

| Attribute | Type | Description | Example |
|-----------|------|-------------|---------|
| `user.id` | string | User identifier | `"550e8400-..."` |
| `order.id` | string | Order identifier | `"order-123"` |
| `order.total_cents` | int | Order total | `4999` |
| `payment.provider` | string | Payment gateway | `"stripe"` |
| `feature.flag` | string | Feature flag name | `"new_checkout"` |

### Trace Context Propagation

- **Format:** W3C Trace Context (`traceparent`, `tracestate`)
- **Required headers:** All HTTP requests must propagate trace context
- **Cross-service:** Trace ID must be preserved across service boundaries

---

## Required Metrics

Metrics requirements using Prometheus conventions.

### Standard Metrics

| Metric Name | Type | Labels | Description |
|-------------|------|--------|-------------|
| `http_requests_total` | Counter | `method`, `path`, `status` | Total HTTP requests |
| `http_request_duration_seconds` | Histogram | `method`, `path` | Request latency |
| `http_request_size_bytes` | Histogram | `method`, `path` | Request body size |
| `http_response_size_bytes` | Histogram | `method`, `path` | Response body size |

### Database Metrics

| Metric Name | Type | Labels | Description |
|-------------|------|--------|-------------|
| `db_connections_active` | Gauge | `pool_name` | Active connections |
| `db_connections_idle` | Gauge | `pool_name` | Idle connections |
| `db_query_duration_seconds` | Histogram | `operation`, `table` | Query latency |
| `db_query_errors_total` | Counter | `operation`, `error_type` | Query failures |

### Business Metrics

| Metric Name | Type | Labels | Description |
|-------------|------|--------|-------------|
| `orders_created_total` | Counter | `currency`, `status` | Orders created |
| `order_value_cents` | Histogram | `currency` | Order value distribution |
| `users_registered_total` | Counter | `source` | User registrations |
| `payments_processed_total` | Counter | `provider`, `status` | Payment attempts |
| `payments_amount_cents` | Counter | `provider`, `currency` | Payment volume |

### SLI Metrics (Service Level Indicators)

| SLI | Metric | Target |
|-----|--------|--------|
| Availability | `http_requests_total{status!~"5.."}` / `http_requests_total` | 99.9% |
| Latency | `http_request_duration_seconds{quantile="0.99"}` | < 200ms |
| Error Rate | `http_requests_total{status=~"5.."}` / `http_requests_total` | < 0.1% |
| Throughput | `rate(http_requests_total[5m])` | > 100 req/s |

### Histogram Buckets

```yaml
# Latency buckets (seconds)
http_request_duration_seconds:
  buckets: [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10]

# Size buckets (bytes)
http_request_size_bytes:
  buckets: [100, 1000, 10000, 100000, 1000000]

# Order value buckets (cents)
order_value_cents:
  buckets: [100, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000]
```

---

## Required Logs

Structured logging requirements.

### Log Format

```json
{
  "timestamp": "2024-01-20T10:30:00.000Z",
  "level": "INFO",
  "message": "Order created",
  "service": "order-service",
  "trace_id": "abc123...",
  "span_id": "def456...",
  "attributes": {
    "order_id": "order-123",
    "user_id": "user-456",
    "total_cents": 4999
  }
}
```

### Required Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `timestamp` | ISO 8601 | Yes | Event timestamp |
| `level` | string | Yes | INFO, WARN, ERROR, DEBUG |
| `message` | string | Yes | Human-readable message |
| `service` | string | Yes | Service name |
| `trace_id` | string | If tracing | Trace ID for correlation |
| `span_id` | string | If tracing | Span ID for correlation |

### Business Events

| Event | Level | Required Fields | Description |
|-------|-------|-----------------|-------------|
| Order created | INFO | `order_id`, `user_id`, `total_cents` | New order placed |
| Order failed | ERROR | `order_id`, `user_id`, `error_code`, `reason` | Order processing failed |
| Payment success | INFO | `order_id`, `payment_id`, `amount_cents`, `provider` | Payment completed |
| Payment failed | ERROR | `order_id`, `error_code`, `provider`, `reason` | Payment rejected |
| User registered | INFO | `user_id`, `source` | New user signup |
| User login | INFO | `user_id`, `method` | Successful login |
| Auth failed | WARN | `email_domain`, `reason`, `ip_address` | Failed auth attempt |

### Security Events

| Event | Level | Required Fields |
|-------|-------|-----------------|
| Privilege escalation attempt | ERROR | `user_id`, `attempted_action`, `ip_address` |
| Rate limit exceeded | WARN | `user_id`, `endpoint`, `limit`, `ip_address` |
| Suspicious activity | WARN | `user_id`, `activity_type`, `details` |
| Data export requested | INFO | `user_id`, `data_types`, `format` |

### Log Levels

| Level | Use Case | Retention |
|-------|----------|-----------|
| DEBUG | Development debugging | 1 day |
| INFO | Business events, audit trail | 30 days |
| WARN | Recoverable issues, degradation | 90 days |
| ERROR | Failures requiring attention | 1 year |

---

## Alerting Contracts

### Critical Alerts (Page On-Call)

| Alert | Condition | Duration | Severity |
|-------|-----------|----------|----------|
| Service Down | `up == 0` | 1 min | Critical |
| High Error Rate | `error_rate > 5%` | 5 min | Critical |
| High Latency | `p99_latency > 2s` | 5 min | Critical |
| Database Down | `db_up == 0` | 1 min | Critical |
| Payment Failures | `payment_error_rate > 10%` | 2 min | Critical |

### Warning Alerts (Notify Slack)

| Alert | Condition | Duration | Severity |
|-------|-----------|----------|----------|
| Elevated Error Rate | `error_rate > 1%` | 10 min | Warning |
| Elevated Latency | `p99_latency > 500ms` | 10 min | Warning |
| Low Disk Space | `disk_free < 20%` | 15 min | Warning |
| Connection Pool Saturation | `pool_usage > 80%` | 5 min | Warning |
| Queue Backlog | `queue_depth > 1000` | 10 min | Warning |

### Alert Format

```yaml
# Example Prometheus alert rule
groups:
  - name: slo-alerts
    rules:
      - alert: HighErrorRate
        expr: |
          (
            sum(rate(http_requests_total{status=~"5.."}[5m]))
            /
            sum(rate(http_requests_total[5m]))
          ) > 0.05
        for: 5m
        labels:
          severity: critical
          team: platform
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value | humanizePercentage }} over last 5 minutes"
          runbook: "https://wiki.example.com/runbooks/high-error-rate"
```

---

## Dashboards

### Required Dashboards

| Dashboard | Purpose | Key Panels |
|-----------|---------|------------|
| Service Overview | Real-time health | Request rate, error rate, latency, saturation |
| Business Metrics | Business KPIs | Orders, revenue, users, conversions |
| Infrastructure | System health | CPU, memory, disk, network |
| Database | DB performance | Connections, query latency, slow queries |
| Alerts | Alert history | Active alerts, recent incidents, trends |

### SLO Dashboard Panels

```
┌─────────────────────────────────────────────────────────────┐
│                    Service Level Objectives                  │
├─────────────────┬─────────────────┬─────────────────────────┤
│  Availability   │     Latency     │      Error Budget       │
│    99.95%       │   P99: 145ms    │  ████████░░ 80% left   │
│  Target: 99.9%  │  Target: 200ms  │   4.32 hours remaining │
├─────────────────┴─────────────────┴─────────────────────────┤
│                    Request Rate (7 days)                     │
│  ▁▂▃▄▅▆▇█▇▆▅▄▃▂▁▂▃▄▅▆▇█▇▆▅▄▃▂▁▂▃▄▅▆▇█▇▆▅▄▃▂▁               │
└─────────────────────────────────────────────────────────────┘
```

---

## Implementation Checklist

### Tracing

- [ ] OpenTelemetry SDK integrated
- [ ] All HTTP requests create spans
- [ ] Database queries create spans
- [ ] External API calls create spans
- [ ] Trace context propagated across services
- [ ] Custom business spans implemented
- [ ] Sampling configured appropriately

### Metrics

- [ ] Prometheus client integrated
- [ ] HTTP metrics exposed at `/metrics`
- [ ] Database pool metrics implemented
- [ ] Business metrics implemented
- [ ] Histogram buckets configured
- [ ] Metric cardinality controlled

### Logging

- [ ] Structured JSON logging configured
- [ ] Log levels used appropriately
- [ ] Trace IDs included in logs
- [ ] PII scrubbing implemented
- [ ] Log rotation configured
- [ ] Logs shipped to aggregator

### Alerting

- [ ] Critical alerts defined
- [ ] Warning alerts defined
- [ ] Alert routing configured
- [ ] Runbooks linked to alerts
- [ ] On-call rotation set up
- [ ] Alert fatigue reviewed

---

## Cross-References

| Contract | Observability Impact |
|----------|---------------------|
| `ops-contracts.md` | Health endpoints, port for metrics |
| `data-contracts.md` | Database metrics, query tracing |
| `model-contracts.md` | ML inference latency, prediction metrics |
| `interfaces.md` | API endpoint tracing, request metrics |
