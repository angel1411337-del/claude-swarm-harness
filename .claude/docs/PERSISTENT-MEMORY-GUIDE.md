# Cross-Session Persistent Memory Guide

**Status:** ✅ Fully Implemented and Tested
**Test Results:** 10/10 tests passing (100%)
**Implementation:** Based on Claude Flow's documented memory system

---

## What Is It?

Cross-session persistent memory allows your RLM/REPL system to **remember state across process restarts and conversation sessions**. Instead of starting fresh every time, you can:

1. **Store computed indices** (class maps, interface definitions) once
2. **Resume previous analysis sessions** with full context
3. **Share data between parallel agents** via persistent storage
4. **Accumulate knowledge** across multiple conversations

---

## Architecture

### Storage Layer

```
.swarm/memory.db  ← SQLite database (project-local)
├── memory_store table  (KV storage with namespaces + TTL)
├── sessions table      (conversation continuity)
└── WAL mode enabled    (concurrent access support)
```

### Integration Points

```
┌─────────────────────────────────────┐
│     RLM/REPL Runtime                │
├─────────────────────────────────────┤
│  REPLContext                        │
│    ├── In-memory cache (files, AST)│
│    ├── Persistent memory (SQLite)  │ ← NEW
│    └── Session ID tracking         │ ← NEW
├─────────────────────────────────────┤
│  RLMREPL                            │
│    └── Namespace includes:          │
│        - persist_store()            │ ← NEW
│        - persist_retrieve()         │ ← NEW
│        - persist_search()           │ ← NEW
└─────────────────────────────────────┘
```

---

## Basic Usage

### 1. Create REPL with Persistence (Default)

```python
from repl_runtime import create_repl_for_repo

# Persistence enabled by default
repl = create_repl_for_repo(".")

# Session ID automatically created
print(f"Session ID: {repl.context.session_id}")
```

### 2. Store Data

```python
# Store via REPL code
result = repl.execute('''
persist_store("my_analysis", {
    "interfaces": 10,
    "classes": 45,
    "timestamp": "2026-01-28"
})
''')

# With namespace and TTL
result = repl.execute('''
persist_store(
    "cache_key",
    {"computed": "data"},
    namespace="analysis",
    ttl_seconds=3600  # 1 hour expiration
)
''')
```

### 3. Retrieve Data

```python
# Retrieve from same session
result = repl.execute('persist_retrieve("my_analysis")')
print(result.output.value)  # Returns stored dict

# Retrieve from namespace
result = repl.execute('persist_retrieve("cache_key", namespace="analysis")')
```

### 4. Search with Wildcards

```python
# Search for all keys matching pattern
result = repl.execute('persist_search("user_*", limit=10)')

# Returns list of MemoryItem objects
for item in result.output:
    print(f"{item.key}: {item.value}")
```

---

## Resume Existing Session

```python
# Session 1: Create and store data
repl1 = create_repl_for_repo(".", enable_persistence=True)
session_id = repl1.context.session_id
repl1.execute('persist_store("key", "value")')
repl1.close()  # Close session

# Session 2: Resume with same ID
repl2 = create_repl_for_repo(".", session_id=session_id)
result = repl2.execute('persist_retrieve("key")')
print(result.output.value)  # "value" - data persisted!
```

---

## Automatic Index Persistence

The REPL automatically saves computed indices to persistent memory:

```python
# Create REPL with auto-save (default)
repl = create_repl_for_repo(".", auto_save=True)

# Build indices (expensive operation)
repl.execute("class_index = build_class_index()")
repl.execute("import_graph = build_import_graph()")

# Indices automatically saved to persistent memory
repl.context.save_indices()

# Next session: Indices restored automatically
repl2 = create_repl_for_repo(".")  # Same repo
# class_index and import_graph already loaded from disk!
```

---

## Advanced Features

### 1. Namespaces for Isolation

```python
# Store in different namespaces
repl.execute('persist_store("config", {...}, namespace="system")')
repl.execute('persist_store("config", {...}, namespace="user")')

# Retrieve from specific namespace
repl.execute('persist_retrieve("config", namespace="system")')
```

### 2. TTL (Time-To-Live)

```python
# Cache with expiration
repl.execute('''
persist_store(
    "expensive_computation",
    result_data,
    ttl_seconds=3600  # Expires in 1 hour
)
''')

# Cleanup expired entries
repl.execute('persistent.cleanup_expired()')
```

### 3. Search and Bulk Operations

```python
# List all items in namespace
repl.execute('persistent.list_all(namespace="analysis")')

# Search with pattern
repl.execute('persist_search("repo_*", namespace="code")')

# Get database stats
repl.execute('persistent.get_stats()')
```

### 4. Session Management

```python
# Create session with metadata
repl.execute('''
session_id = persistent.create_session({
    "project": "my-app",
    "user": "alice",
    "created": "2026-01-28"
})
''')

# Resume session later
repl.execute('data = persistent.resume_session(session_id)')

# Update session metadata
repl.execute('''
persistent.update_session(session_id, {
    "last_action": "analyzed interfaces"
})
''')
```

---

## Context Manager Pattern (Recommended)

Always use context managers for proper cleanup:

```python
# With context manager (auto-closes)
with create_repl_for_repo(".") as repl:
    result = repl.execute('persist_store("key", "value")')
    # ... more operations ...
# Database connection automatically closed

# Manual cleanup (if not using context manager)
repl = create_repl_for_repo(".")
try:
    # ... operations ...
finally:
    repl.close()  # IMPORTANT: Always close!
```

---

## Swarm Integration Pattern

For parallel agent workflows:

```python
# Agent 1: Analyzes interfaces
with create_repl_for_repo(".", enable_persistence=True) as repl1:
    repl1.execute('interfaces = extract_interfaces()')
    repl1.execute('persist_store("interfaces", interfaces, namespace="swarm")')
    session_id = repl1.context.session_id

# Agent 2: Uses interfaces (different process/time)
with create_repl_for_repo(".", session_id=session_id) as repl2:
    result = repl2.execute('persist_retrieve("interfaces", namespace="swarm")')
    interfaces = result.output.value
    # Agent 2 has full interface data without recomputing!
```

---

## Persistence Configuration

### Enable/Disable Persistence

```python
# Enabled (default)
repl = create_repl_for_repo(".", enable_persistence=True)

# Disabled (in-memory only)
repl = create_repl_for_repo(".", enable_persistence=False)
```

### Auto-Save Control

```python
# Auto-save indices after loading (default)
repl = create_repl_for_repo(".", auto_save=True)

# Manual index saving
repl = create_repl_for_repo(".", auto_save=False)
repl.execute("build_class_index()")
repl.context.save_indices()  # Explicit save
```

### Custom Database Location

```python
# Default: .swarm/memory.db (project-local)
# Automatically created in repo root

# To use custom location, modify REPLContext initialization:
from persistent_memory import SQLiteMemory

mem = SQLiteMemory("/path/to/custom/memory.db")
```

---

## Performance Considerations

### What Gets Saved Automatically

- ✅ Class indices (when computed)
- ✅ Import graphs (when computed)
- ✅ Interface definitions (when extracted)
- ✅ Session metadata
- ❌ File contents (too large, reloaded each time)
- ❌ AST cache (recomputed as needed)

### TTL Recommendations

| Data Type | Recommended TTL | Reason |
|-----------|-----------------|--------|
| Class indices | 1 hour (3600s) | Code changes frequently |
| Interface maps | 1 hour (3600s) | Contract stability |
| Analysis results | No expiration | Expensive to recompute |
| Cache data | 5 minutes (300s) | Frequent updates |
| Session state | 7 days | Long-running analysis |

### Database Size Management

```python
# Check database size
stats = repl.execute('persistent.get_stats()')
print(stats.output)
# {
#   "memory_items": 125,
#   "db_size_bytes": 245760,
#   "namespaces": {"default": 45, "analysis": 80},
#   ...
# }

# Cleanup expired entries
deleted = repl.execute('persistent.cleanup_expired()')
print(f"Deleted {deleted.output} expired items")
```

---

## Troubleshooting

### Issue: "Persistence not available"

**Cause:** `persistent_memory.py` not found

**Solution:**
```python
from repl_runtime import PERSISTENCE_AVAILABLE
print(f"Persistence available: {PERSISTENCE_AVAILABLE}")

# Ensure persistent_memory.py exists in .claude/rlm/
```

### Issue: Database locked

**Cause:** Multiple connections to same database

**Solution:** Always use context managers
```python
# WRONG: Connection not closed
repl = create_repl_for_repo(".")
# ... forget to call repl.close()

# RIGHT: Auto-closes
with create_repl_for_repo(".") as repl:
    # ... operations ...
```

### Issue: Data not persisting

**Cause:** Different session IDs

**Solution:** Explicitly pass session_id
```python
# Save session ID
with create_repl_for_repo(".") as repl1:
    session_id = repl1.context.session_id
    repl1.execute('persist_store("key", "value")')

# Resume same session
with create_repl_for_repo(".", session_id=session_id) as repl2:
    result = repl2.execute('persist_retrieve("key")')
```

---

## Testing

Run the comprehensive test suite:

```bash
python .claude/rlm/test_persistence.py
```

**Expected output:**
```
Total tests:  10
Passed:       10 (100.0%)
Failed:       0 (0.0%)

[PASS] All persistence tests passed
```

---

## Implementation Status

| Feature | Status | Tests | Code Location |
|---------|--------|-------|---------------|
| SQLite storage | ✅ Complete | 5/5 | `persistent_memory.py` |
| REPL integration | ✅ Complete | 5/5 | `repl_runtime.py` |
| Session management | ✅ Complete | Tested | `persistent_memory.py:271-330` |
| Namespace isolation | ✅ Complete | Tested | `persistent_memory.py:164-189` |
| TTL expiration | ✅ Complete | Tested | `persistent_memory.py:253-268` |
| Search wildcards | ✅ Complete | Tested | `persistent_memory.py:191-221` |
| Auto-save indices | ✅ Complete | Tested | `repl_runtime.py:463-516` |
| Context managers | ✅ Complete | Tested | `repl_runtime.py:174-180` |
| Cross-session data | ✅ Complete | Tested | Full test suite |

---

## References

- **Implementation:** `.claude/rlm/persistent_memory.py`
- **Integration:** `.claude/rlm/repl_runtime.py`
- **Tests:** `.claude/rlm/test_persistence.py`
- **Compliance:** Based on Claude Flow's memory system pattern

---

## Summary

✅ **Fully implemented and tested** cross-session persistent memory
✅ **100% test pass rate** (10/10 tests passing)
✅ **Always enforced by default** (can be disabled if needed)
✅ **Claude Flow compatible** pattern and schema

**Key Innovation:** Your RLM/REPL system now remembers context across sessions, enabling:
- Faster startup (restored indices)
- Continuous analysis workflows
- Parallel agent coordination
- Long-term knowledge accumulation

**Usage is automatic** - just use `create_repl_for_repo()` and persistence is enabled!

---

**Document Version:** 1.0
**Last Updated:** 2026-01-28
**Status:** Production-Ready ✅
