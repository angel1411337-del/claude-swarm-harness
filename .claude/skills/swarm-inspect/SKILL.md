---
name: swarm-inspect
description: Use this skill when the user asks to "inspect the codebase", "analyze architecture", "understand code structure", "detect drift", or needs repo-scale code understanding with REPL execution.
version: 1.0.0
---

Repo-scale codebase understanding using **actual REPL execution** with recursive sub-LLM calls.

## Core Mechanism

This is **NOT** an agent pipeline. This skill uses the RLM REPL runtime:

1. **Repo loaded into REPL variables** (files, docs, interfaces)
2. **You write Python code** to analyze
3. **Code executes, you see results**
4. **Large outputs become Pointers** (not inline)
5. **Use `llm_query()` for recursive sub-calls** on chunks

---

## Arguments

```
$ARGUMENTS = (optional flags)
  --scope <path>        # Limit analysis to specific directory
  --impact "<change>"   # Analyze impact of a proposed change
  --drift               # Detect doc/code/contract drift
  --question "<query>"  # Answer a specific question with evidence
  --contracts           # Focus on contract relationships
  --data                # Generate ER diagram from models
  --flow "<n>"          # Generate sequence diagram for a flow
```

---

## Process

### 1. Initialize REPL

```python
from rlm import create_repl

repl = create_repl(".")

# See what's loaded
print(repl.get_context_summary())
```

Or from command line:

```bash
python -m rlm.cli --repo . --summary
```

**Output:**
```
Loaded 127 files (2.3MB)

context = {
  "files": 89 paths,
  "tests": 32 paths,
  "docs": 6 paths,
  "interfaces": 12 definitions
}

Functions available:
  - search(pattern), grep(pattern)
  - get_classes(path), get_functions(path)
  - store(data) -> Pointer, resolve(pointer)
  - llm_query(prompt, data) -> str
```

---

### 2. Execute Analysis

#### Default: Full Repo Map

```python
# Orient
print(f"Files: {len(files)}, Docs: {len(docs)}")

# Build indices
class_index = build_class_index()
import_graph = build_import_graph()
interfaces = extract_interfaces()

# Analyze structure
modules = {}
for path in files:
    parts = path.split("/")
    if len(parts) > 1:
        module = parts[0] + "/" + parts[1] if parts[0] == "src" else parts[0]
        modules.setdefault(module, []).append(path)

# Count classes per module
for module, files_in_module in modules.items():
    classes = [c for c in class_index.values() if c["file"] in files_in_module]
    print(f"{module}: {len(files_in_module)} files, {len(classes)} classes")
```

#### With `--scope <path>`

```python
# Filter to scope
scope = "src/payments/"
scoped_files = {p: c for p, c in files.items() if p.startswith(scope)}
print(f"Scoped analysis: {len(scoped_files)} files in {scope}")

# Analyze only scoped files
for path, content in scoped_files.items():
    tree = parse_ast(path)
    # ... analyze
```

#### With `--impact "<change>"`

```python
# Impact analysis for: "Change IUserRepository.find_by_id return type"
target = "IUserRepository"

# 1. Find implementations
impls = find_implementations(target)
print(f"Implementations: {[i['class'] for i in impls]}")

# 2. Find consumers (files that import/use the interface)
import_graph = build_import_graph()
consumers = []
for file_path, imports in import_graph.items():
    if any(target in imp for imp in imports):
        consumers.append(file_path)
    # Also check if file references implementations
    for impl in impls:
        if impl["class"] in files.get(file_path, ""):
            consumers.append(file_path)

consumers = list(set(consumers))
print(f"Consumer files: {len(consumers)}")

# 3. For detailed analysis, use sub-LLM on each consumer
impact_details = []
for consumer_path in consumers[:10]:  # Limit to avoid context overflow
    analysis = llm_query(
        f"How does {consumer_path} use {target}? What would break if we change find_by_id?",
        files[consumer_path]
    )
    impact_details.append({"file": consumer_path, "analysis": analysis})

# 4. Store large result
impact_report = store(
    {"target": target, "implementations": impls, "consumers": consumers, "details": impact_details},
    "impact_analysis",
    f"Impact analysis for {target}"
)
```

#### With `--drift`

```python
# Compare documented interfaces vs actual code

# 1. Extract from docs
doc_interfaces = set()
for doc_path, content in docs.items():
    if "interface" in doc_path.lower():
        import re
        matches = re.findall(r'`(I[A-Z]\w+)`', content)
        doc_interfaces.update(matches)

# 2. Extract from code
code_interfaces = set(interfaces.keys())

# 3. Compare
drift_report = {
    "documented_not_implemented": list(doc_interfaces - code_interfaces),
    "implemented_not_documented": list(code_interfaces - doc_interfaces),
    "aligned": list(doc_interfaces & code_interfaces),
}

# 4. For semantic drift, compare method signatures
for iface_name in drift_report["aligned"]:
    code_iface = interfaces.get(iface_name, {})
    # Extract documented methods from markdown
    # Compare with code_iface["methods"]
    # Flag mismatches

print(f"Drift report: {len(drift_report['documented_not_implemented'])} undocumented, "
      f"{len(drift_report['implemented_not_documented'])} missing from docs")
```

#### With `--question "<query>"`

```python
# Answer: "How does the payment flow work?"

query = "How does the payment flow work?"

# 1. Find relevant files
relevant = []
keywords = ["payment", "charge", "order", "checkout"]
for path, content in files.items():
    if any(kw in path.lower() or kw in content.lower() for kw in keywords):
        relevant.append(path)

print(f"Relevant files: {len(relevant)}")

# 2. Use sub-LLM to analyze each relevant file
findings = []
for path in relevant[:10]:
    analysis = llm_query(
        f"Describe the payment-related functionality in this file. "
        f"List any methods that handle payments with their line numbers.",
        files[path]
    )
    findings.append({"file": path, "analysis": analysis})

# 3. Synthesize with sub-LLM
summary = llm_query(
    "Synthesize these findings into a coherent explanation of the payment flow.",
    findings
)

print(summary)
```

#### With `--contracts`

```python
# Contract coverage analysis

# 1. Find all interfaces
interfaces = extract_interfaces()

# 2. Find contract test files
contract_tests = {}
for path, content in files.items():
    if "test" in path and "contract" in path.lower():
        for iface_name in interfaces:
            if iface_name in content:
                contract_tests.setdefault(iface_name, []).append(path)

# 3. Build coverage report
coverage = []
for iface_name, iface_def in interfaces.items():
    tests = contract_tests.get(iface_name, [])
    method_count = len(iface_def.get("methods", []))
    coverage.append({
        "interface": iface_name,
        "file": iface_def["file"],
        "methods": method_count,
        "test_files": tests,
        "has_tests": len(tests) > 0,
        "status": "✅" if tests else "❌ MISSING"
    })

# Print report
for item in coverage:
    print(f"{item['status']} {item['interface']}: {item['methods']} methods, {len(item['test_files'])} test files")
```

---

### 3. Handle Large Results (Pointer System)

When results are large, they automatically become Pointers:

```python
# Large analysis
full_class_index = build_class_index()  # May be thousands of classes

# If large, it's now a Pointer
if isinstance(full_class_index, Pointer):
    print(f"Result stored as: {full_class_index}")
    # Output: <Pointer:ptr_abc123 type=class_index size=45000 summary='...'>
    
    # Resolve when needed
    actual_data = resolve(full_class_index.id)
    
    # Or get a slice
    first_10 = resolve_slice(full_class_index.id, 0, 10)
```

---

### 4. Recursive Sub-LLM Calls

For complex analysis that can't fit in one context window:

```python
# Analyze a large file
large_service = files["src/services/complex_service.py"]

# Don't try to analyze all at once - use llm_query
method_analysis = llm_query(
    "List all public methods in this class with a one-line description each",
    large_service
)

# Analyze dependencies recursively
for dep_path in import_graph.get("src/services/complex_service.py", []):
    if dep_path in files:
        dep_analysis = llm_query(
            "How does this module interact with complex_service?",
            files[dep_path]
        )
```

---

### 5. Generate Output

After REPL exploration, produce formatted report:

```markdown
## Swarm Inspect Report

**Analyzed:** {timestamp}
**Scope:** {scope or "Full repository"}
**Files Inspected:** {len(files)}
**Execution time:** {total_ms}ms

### Repository Structure

| Module | Files | Classes | Interfaces |
|--------|-------|---------|------------|
{for module in modules...}

### Interface Coverage

| Interface | Methods | Has Tests | Status |
|-----------|---------|-----------|--------|
{for iface in coverage...}

### Key Findings

{findings from analysis}

### Generated Diagrams

{Mermaid code blocks or URLs if MCP available}

### Evidence

Files inspected: {list}
Pointers created: {list_pointers()}
Sub-LLM calls made: {count}
```

---

## Guardrails

| Guardrail | Implementation |
|-----------|----------------|
| **Read-only** | REPL has no write operations |
| **No secrets** | Blocklist checked before loading |
| **Timeout** | 60s per operation, 5 min total |
| **Memory limit** | Large results become Pointers |
| **Evidence** | All claims cite file:line |

---

## REPL Runtime Location

The runtime is implemented at: `.claude/rlm/repl_runtime.py`

Key classes:
- `REPLContext` - Loads repo into variables
- `MemoryStore` - Pointer system
- `RLMREPL` - Execution environment
- `create_repl_for_repo()` - Factory function

---

## Comparison: Pipeline vs True REPL

| Aspect | Old "Pipeline" | True REPL |
|--------|---------------|-----------|
| Context storage | Passed as tool args | Variables in namespace |
| Execution | Simulated function calls | Real Python execution |
| Large data | Inline (context overflow) | Pointers |
| Complex analysis | Single pass | Recursive sub-LLM |
| Iteration | None | Execute → observe → iterate |

**The REPL approach is what the papers actually describe.**
