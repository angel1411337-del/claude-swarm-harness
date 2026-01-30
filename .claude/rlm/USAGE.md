# RLM with REPL - Usage Guide

This document explains how to use the true RLM with REPL implementation.

## What Makes This "True RLM"

The papers describe a specific mechanism:

| Component | Paper Requirement | Our Implementation |
|-----------|-------------------|-------------------|
| Context as variables | Prompt loaded into REPL namespace | `files`, `docs`, `interfaces` dicts |
| Code execution | Model writes Python, sees results | `repl.execute()` with stdout/stderr capture |
| Iteration | Read-eval-print loop | History tracking, multiple executions |
| Recursive sub-LLM | `llm_query()` function | Pass any LLM callable to runtime |
| Large output handling | Pointers/mirrored tools | `MemoryStore` with `Pointer` objects |

## Quick Start

### 1. Basic Usage (No Sub-LLM)

```python
from .claude.rlm import create_repl_for_repo

# Initialize REPL with repo loaded
repl = create_repl_for_repo("/path/to/your/project")

# See what's available
print(repl.get_context_summary())

# Execute code
result = repl.execute("len(files)")
print(f"Files loaded: {result.output}")

# More complex analysis
result = repl.execute("""
class_index = build_class_index()
repos = [name for name in class_index if 'Repository' in name]
repos
""")
print(f"Repositories found: {result.output}")
```

### 2. With Recursive Sub-LLM Calls

```python
from .claude.rlm import create_repl_for_repo
import anthropic

# Create your LLM query function
client = anthropic.Anthropic()

def my_llm_query(prompt: str, data: str) -> str:
    """Call Claude for sub-analysis."""
    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        messages=[
            {"role": "user", "content": f"{prompt}\n\nData:\n{data}"}
        ]
    )
    return message.content[0].text

# Initialize REPL with llm_query enabled
repl = create_repl_for_repo(
    "/path/to/project",
    llm_query_fn=my_llm_query
)

# Now you can use llm_query in your code
result = repl.execute("""
# Analyze a complex file using sub-LLM
service_code = files["src/services/payment_service.py"]
analysis = llm_query("List all public methods and their purposes", service_code)
analysis
""")
print(result.output)
```

### 3. Handling Large Results (Pointer System)

```python
repl = create_repl_for_repo("/path/to/large/project")

# Large results automatically become Pointers
result = repl.execute("build_class_index()")

if isinstance(result.output, Pointer):
    print(f"Result too large, stored as: {result.output}")
    # <Pointer:ptr_abc123 type=class_index size=45000>
    
    # Resolve when needed
    actual = repl.execute(f"resolve('{result.output.id}')")
    
    # Or get a slice
    first_10 = repl.execute(f"resolve_slice('{result.output.id}', 0, 10)")
```

## Available in REPL Namespace

### Data Variables

| Variable | Type | Description |
|----------|------|-------------|
| `files` | `dict[str, str]` | Path → file content |
| `file_index` | `dict[str, dict]` | Path → metadata (size, lines, type) |
| `docs` | `dict[str, str]` | Doc path → content |
| `interfaces` | `dict[str, dict]` | Interface name → definition |
| `contracts` | `dict[str, list]` | Interface → contract test files |

### Analysis Functions

| Function | Returns | Description |
|----------|---------|-------------|
| `parse_ast(path)` | `ast.AST` | Parse file to AST |
| `build_import_graph()` | `dict` | File → imports mapping |
| `build_class_index()` | `dict` | Class name → info |
| `extract_interfaces()` | `dict` | Protocol/Interface definitions |
| `find_implementations(name)` | `list` | Classes implementing interface |

### Memory Functions (In-Session Pointers)

| Function | Returns | Description |
|----------|---------|-------------|
| `store(data, type, summary)` | `Pointer` | Store data, get reference |
| `resolve(pointer_id)` | `Any` | Get data from pointer |
| `resolve_slice(id, start, end)` | `Any` | Get slice of stored list/string |
| `list_pointers(type=None)` | `list[Pointer]` | List all stored pointers |

### Cross-Session Memory (from `/memory` skill)

| Function | Returns | Description |
|----------|---------|-------------|
| `get_snapshots(limit=20)` | `list[MemoryItem]` | All session snapshots |
| `get_decisions(limit=50)` | `list[MemoryItem]` | Accumulated decisions |
| `get_learnings(limit=50)` | `list[MemoryItem]` | Accumulated learnings |
| `get_errors(limit=50)` | `list[MemoryItem]` | Error patterns & resolutions |
| `get_interface_history(limit=50)` | `list[MemoryItem]` | Interface evolution |
| `search_memory(query)` | `dict[str, list]` | Search all namespaces (key + full-text) |
| `persist_store(key, value, ns)` | `None` | Low-level KV store |
| `persist_retrieve(key, ns)` | `MemoryItem` | Low-level KV retrieve |
| `persist_search(pattern, ns)` | `list[MemoryItem]` | Low-level KV search |

The cross-session functions query the same `.swarm/memory.db` that the `/memory` skill writes to. This means decisions, learnings, and error patterns saved by agents via `/memory save` are immediately available in REPL analysis.

### Sub-LLM Function

| Function | Returns | Description |
|----------|---------|-------------|
| `llm_query(prompt, data)` | `str` | Call sub-LLM on data chunk |

## Example: Full Analysis Session

```python
from .claude.rlm import create_repl_for_repo

repl = create_repl_for_repo(".", llm_query_fn=my_llm_fn)

# Step 1: Orient
repl.execute_and_format("len(files), len(docs), len(interfaces)")

# Step 2: Find all repositories
repl.execute_and_format("""
class_index = build_class_index()
repos = {name: info for name, info in class_index.items() 
         if 'Repository' in name}
[(name, info['file']) for name, info in repos.items()]
""")

# Step 3: Check contract coverage
repl.execute_and_format("""
interfaces = extract_interfaces()
contract_files = [p for p in files if 'contract' in p.lower()]
covered = set()
for cf in contract_files:
    for iface in interfaces:
        if iface in files[cf]:
            covered.add(iface)
            
uncovered = set(interfaces.keys()) - covered
f"Uncovered interfaces: {list(uncovered)}"
""")

# Step 4: Deep analysis with sub-LLM
repl.execute_and_format("""
# Pick the first uncovered interface
target = list(uncovered)[0] if uncovered else None
if target:
    impls = find_implementations(target)
    analysis = llm_query(
        f"Why might {target} lack contract tests? What should be tested?",
        {"interface": interfaces[target], "implementations": impls}
    )
    analysis
""")
```

## Integration with Claude Code

When using `/swarm-inspect` or `--rlm` flags, the framework:

1. Initializes REPL with the current repo
2. Passes Claude as the `llm_query_fn`
3. Executes analysis code
4. Returns formatted results

The RLM Inspector agent (`.claude/agents/rlm-inspector.md`) contains the prompts and patterns for effective REPL operation.

## Error Handling

```python
result = repl.execute("undefined_variable")
if not result.success:
    print(f"Error: {result.output}")
    # Error: NameError: name 'undefined_variable' is not defined

# Execution always returns ExecutionResult
print(f"Success: {result.success}")
print(f"Output: {result.output}")
print(f"Stdout: {result.stdout}")
print(f"Stderr: {result.stderr}")
print(f"Time: {result.execution_time_ms}ms")
```

## Security Notes

The REPL is designed for **read-only inspection**:

- No file write operations exposed
- No network operations (except `llm_query`)
- Blocklist for sensitive files (`.env`, `secrets/`, `*.key`)
- Timeout enforcement (60s per op, 5 min total)
- All file reads are within repo boundary

The REPL executes real Python code. Only run it on trusted repositories.
