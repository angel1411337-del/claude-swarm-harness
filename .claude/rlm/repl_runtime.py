"""
RLM with REPL Runtime + Cross-Session Persistence

Implements the core mechanism from "RLM: Recursive LLM with REPL" papers:
1. Context offloaded into REPL memory as variables
2. Model writes Python code and observes execution feedback
3. Recursive sub-LLM calls via llm_query()
4. Pointer system for large outputs (mirrored tools)
5. Cross-session persistence via SQLite (Claude Flow pattern)

This is the actual runtime that makes --rlm mode work as described in the papers.
"""

import ast
import json
import hashlib
import traceback
from pathlib import Path
from typing import Any, Callable, Optional
from dataclasses import dataclass, field
from datetime import datetime
import re

# Import persistent memory
try:
    from persistent_memory import SQLiteMemory
    PERSISTENCE_AVAILABLE = True
except ImportError:
    try:
        from .persistent_memory import SQLiteMemory
        PERSISTENCE_AVAILABLE = True
    except ImportError:
        PERSISTENCE_AVAILABLE = False
        SQLiteMemory = None


@dataclass
class Pointer:
    """Reference to data stored in memory, not in context."""
    id: str
    type: str
    summary: str
    size: int
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def __repr__(self):
        return f"<Pointer:{self.id[:8]} type={self.type} size={self.size} summary='{self.summary[:50]}...'>"


@dataclass 
class ExecutionResult:
    """Result of executing code in the REPL."""
    success: bool
    output: Any
    stdout: str
    stderr: str
    execution_time_ms: float
    pointers_created: list[str] = field(default_factory=list)


class MemoryStore:
    """
    Pointer-based memory system for large outputs.
    
    Instead of returning large results directly (flooding context),
    we store them and return a Pointer. The model can later
    resolve pointers or operate on them via mirrored tools.
    """
    
    def __init__(self, max_inline_size: int = 2000):
        self._store: dict[str, Any] = {}
        self._metadata: dict[str, Pointer] = {}
        self.max_inline_size = max_inline_size
    
    def store(self, data: Any, data_type: str, summary: str = "") -> Pointer:
        """Store data and return a pointer."""
        # Generate deterministic ID from content
        content_str = json.dumps(data, default=str, sort_keys=True)
        content_hash = hashlib.sha256(content_str.encode()).hexdigest()[:16]
        pointer_id = f"ptr_{data_type}_{content_hash}"
        
        # Store the actual data
        self._store[pointer_id] = data
        
        # Create pointer with summary
        if not summary:
            summary = self._auto_summarize(data, data_type)
        
        pointer = Pointer(
            id=pointer_id,
            type=data_type,
            summary=summary,
            size=len(content_str)
        )
        self._metadata[pointer_id] = pointer
        
        return pointer
    
    def resolve(self, pointer_id: str) -> Any:
        """Resolve a pointer to its actual data."""
        if pointer_id not in self._store:
            raise KeyError(f"Pointer {pointer_id} not found in memory")
        return self._store[pointer_id]
    
    def resolve_slice(self, pointer_id: str, start: int = 0, end: int = None) -> Any:
        """Resolve a slice of pointer data (for lists/strings)."""
        data = self.resolve(pointer_id)
        if isinstance(data, (list, str)):
            return data[start:end]
        raise TypeError(f"Cannot slice data of type {type(data)}")
    
    def get_metadata(self, pointer_id: str) -> Pointer:
        """Get pointer metadata without resolving."""
        if pointer_id not in self._metadata:
            raise KeyError(f"Pointer {pointer_id} not found")
        return self._metadata[pointer_id]
    
    def list_pointers(self, type_filter: str = None) -> list[Pointer]:
        """List all pointers, optionally filtered by type."""
        pointers = list(self._metadata.values())
        if type_filter:
            pointers = [p for p in pointers if p.type == type_filter]
        return pointers
    
    def maybe_store(self, data: Any, data_type: str, summary: str = "") -> Any | Pointer:
        """Store if large, return inline if small."""
        content_str = json.dumps(data, default=str, sort_keys=True)
        if len(content_str) > self.max_inline_size:
            return self.store(data, data_type, summary)
        return data
    
    def _auto_summarize(self, data: Any, data_type: str) -> str:
        """Generate automatic summary for stored data."""
        if isinstance(data, list):
            return f"List of {len(data)} {data_type} items"
        elif isinstance(data, dict):
            keys = list(data.keys())[:5]
            return f"Dict with keys: {keys}{'...' if len(data) > 5 else ''}"
        elif isinstance(data, str):
            return data[:100] + "..." if len(data) > 100 else data
        else:
            return f"{data_type}: {str(data)[:100]}"


class REPLContext:
    """
    The REPL context where repo artifacts are loaded as variables.

    This is the core of "context offloaded into REPL memory."
    Instead of putting everything in the prompt, we load it here
    and the model writes code to inspect it.

    Now includes cross-session persistence via SQLite.
    """

    def __init__(self, repo_root: Path, enable_persistence: bool = True, session_id: str = None):
        self.repo_root = Path(repo_root)
        self.memory = MemoryStore()  # In-memory pointer store

        # Persistent memory (cross-session)
        self.persistent_memory = None
        self.session_id = session_id
        if enable_persistence and PERSISTENCE_AVAILABLE:
            db_path = self.repo_root / ".swarm" / "memory.db"
            self.persistent_memory = SQLiteMemory(str(db_path))

        # These become variables in the REPL namespace
        self.files: dict[str, str] = {}           # path -> content
        self.file_index: dict[str, dict] = {}     # path -> metadata
        self.ast_cache: dict[str, ast.AST] = {}   # path -> parsed AST
        self.interfaces: dict[str, dict] = {}     # interface_name -> definition
        self.contracts: dict[str, list] = {}      # interface_name -> [contract_tests]
        self.docs: dict[str, str] = {}            # doc_path -> content

        # Derived indices (built lazily)
        self._import_graph: dict = None
        self._class_index: dict = None
        self._function_index: dict = None

    def close(self) -> None:
        """Close persistent memory connection"""
        if self.persistent_memory:
            self.persistent_memory.close()
            self.persistent_memory = None

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
    
    def load_files(self, patterns: list[str] = None, exclude: list[str] = None):
        """Load source files into context."""
        if patterns is None:
            patterns = ["**/*.py"]
        if exclude is None:
            exclude = ["__pycache__", ".git", "venv", ".venv", "node_modules"]
        
        for pattern in patterns:
            for path in self.repo_root.glob(pattern):
                # Skip excluded
                if any(ex in str(path) for ex in exclude):
                    continue
                
                rel_path = str(path.relative_to(self.repo_root))
                try:
                    content = path.read_text(encoding='utf-8', errors='ignore')
                    self.files[rel_path] = content
                    self.file_index[rel_path] = {
                        "path": rel_path,
                        "size": len(content),
                        "lines": content.count('\n') + 1,
                        "type": path.suffix,
                    }
                except Exception as e:
                    self.file_index[rel_path] = {"error": str(e)}
    
    def load_docs(self, doc_paths: list[str] = None):
        """Load documentation files into context."""
        if doc_paths is None:
            doc_paths = [".claude/docs", "docs", "README.md"]
        
        for doc_path in doc_paths:
            full_path = self.repo_root / doc_path
            if full_path.is_file():
                try:
                    self.docs[doc_path] = full_path.read_text(encoding='utf-8')
                except Exception:
                    pass
            elif full_path.is_dir():
                for md_file in full_path.glob("**/*.md"):
                    rel_path = str(md_file.relative_to(self.repo_root))
                    try:
                        self.docs[rel_path] = md_file.read_text(encoding='utf-8')
                    except Exception:
                        pass
    
    def parse_ast(self, file_path: str) -> ast.AST | None:
        """Parse and cache AST for a file."""
        if file_path in self.ast_cache:
            return self.ast_cache[file_path]
        
        if file_path not in self.files:
            return None
        
        try:
            tree = ast.parse(self.files[file_path])
            self.ast_cache[file_path] = tree
            return tree
        except SyntaxError:
            return None
    
    def build_import_graph(self) -> dict:
        """Build import dependency graph."""
        if self._import_graph is not None:
            return self._import_graph
        
        graph = {}
        for path, content in self.files.items():
            if not path.endswith('.py'):
                continue
            
            tree = self.parse_ast(path)
            if tree is None:
                continue
            
            imports = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.append(node.module)
            
            graph[path] = imports
        
        self._import_graph = graph
        return graph
    
    def build_class_index(self) -> dict:
        """Build index of all classes."""
        if self._class_index is not None:
            return self._class_index
        
        index = {}
        for path in self.files:
            if not path.endswith('.py'):
                continue
            
            tree = self.parse_ast(path)
            if tree is None:
                continue
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    class_info = {
                        "file": path,
                        "line": node.lineno,
                        "name": node.name,
                        "bases": [self._get_name(b) for b in node.bases],
                        "methods": [],
                        "decorators": [self._get_name(d) for d in node.decorator_list],
                    }
                    
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            class_info["methods"].append({
                                "name": item.name,
                                "line": item.lineno,
                                "args": [a.arg for a in item.args.args],
                                "is_async": False,
                            })
                        elif isinstance(item, ast.AsyncFunctionDef):
                            class_info["methods"].append({
                                "name": item.name,
                                "line": item.lineno,
                                "args": [a.arg for a in item.args.args],
                                "is_async": True,
                            })
                    
                    index[node.name] = class_info
        
        self._class_index = index
        return index
    
    def _get_name(self, node) -> str:
        """Extract name from AST node."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._get_name(node.value)}.{node.attr}"
        elif isinstance(node, ast.Call):
            return self._get_name(node.func)
        return str(node)
    
    def extract_interfaces(self) -> dict:
        """Extract Protocol/Interface definitions."""
        class_index = self.build_class_index()
        interfaces = {}
        
        for name, info in class_index.items():
            # Check if it's a Protocol or has Interface in name
            is_protocol = "Protocol" in info["bases"]
            is_interface = name.startswith("I") and name[1:2].isupper()
            
            if is_protocol or is_interface:
                interfaces[name] = {
                    "file": info["file"],
                    "line": info["line"],
                    "methods": info["methods"],
                    "type": "Protocol" if is_protocol else "Interface",
                }
        
        self.interfaces = interfaces
        return interfaces
    
    def find_implementations(self, interface_name: str) -> list[dict]:
        """Find classes that implement an interface."""
        class_index = self.build_class_index()
        implementations = []
        
        for name, info in class_index.items():
            if interface_name in info["bases"]:
                implementations.append({
                    "class": name,
                    "file": info["file"],
                    "line": info["line"],
                })
        
        return implementations
    
    def get_namespace(self) -> dict:
        """Get the namespace dict for REPL execution."""
        namespace = {
            # Core data
            "files": self.files,
            "file_index": self.file_index,
            "docs": self.docs,
            "interfaces": self.interfaces,
            "contracts": self.contracts,

            # Methods
            "parse_ast": self.parse_ast,
            "build_import_graph": self.build_import_graph,
            "build_class_index": self.build_class_index,
            "extract_interfaces": self.extract_interfaces,
            "find_implementations": self.find_implementations,

            # Memory/pointer system (in-memory)
            "memory": self.memory,
            "store": self.memory.store,
            "resolve": self.memory.resolve,
            "resolve_slice": self.memory.resolve_slice,
            "list_pointers": self.memory.list_pointers,

            # Utilities
            "Path": Path,
            "ast": ast,
            "re": re,
            "json": json,
        }

        # Add persistent memory operations if available
        if self.persistent_memory:
            namespace["persistent"] = self.persistent_memory
            namespace["persist_store"] = self.persistent_memory.store
            namespace["persist_retrieve"] = self.persistent_memory.retrieve
            namespace["persist_search"] = self.persistent_memory.search
            namespace["persist_delete"] = self.persistent_memory.delete

            # Convenience functions for querying /memory skill snapshots
            namespace["get_snapshots"] = lambda limit=20: self.persistent_memory.search("*", namespace="snapshots", limit=limit)
            namespace["get_decisions"] = lambda limit=50: self.persistent_memory.search("*", namespace="decisions", limit=limit)
            namespace["get_learnings"] = lambda limit=50: self.persistent_memory.search("*", namespace="learnings", limit=limit)
            namespace["get_errors"] = lambda limit=50: self.persistent_memory.search("*", namespace="errors", limit=limit)
            namespace["get_interface_history"] = lambda limit=50: self.persistent_memory.search("*", namespace="interfaces", limit=limit)
            namespace["search_memory"] = self._search_all_memory

        return namespace

    def _search_all_memory(self, query: str, limit: int = 10) -> dict:
        """
        Search across all memory namespaces for a query pattern.

        Args:
            query: Search pattern (supports * wildcards in keys)
            limit: Max results per namespace

        Returns:
            Dict keyed by namespace with matching MemoryItems
        """
        if not self.persistent_memory:
            return {}

        namespaces = ["snapshots", "decisions", "learnings", "errors", "interfaces"]
        results = {}
        for ns in namespaces:
            matches = self.persistent_memory.search(f"*{query}*", namespace=ns, limit=limit)
            if matches:
                results[ns] = matches

        # Also do full-text search across values if key search yields few results
        total_key_matches = sum(len(v) for v in results.values())
        if total_key_matches < 3:
            for ns in namespaces:
                if ns in results:
                    continue
                all_items = self.persistent_memory.search("*", namespace=ns, limit=100)
                text_matches = [
                    item for item in all_items
                    if query.lower() in json.dumps(item.value, default=str).lower()
                ]
                if text_matches:
                    results.setdefault(ns, []).extend(text_matches[:limit])

        return results

    # =========================================================================
    # Persistent Memory Operations
    # =========================================================================

    def save_indices(self, namespace: str = "repl") -> None:
        """
        Save computed indices to persistent memory.

        Args:
            namespace: Namespace for storage (default: "repl")
        """
        if not self.persistent_memory:
            return

        # Save derived indices if computed
        if self._class_index is not None:
            self.persistent_memory.store(
                "class_index",
                self._class_index,
                namespace=namespace,
                ttl_seconds=3600  # 1 hour TTL
            )

        if self._import_graph is not None:
            self.persistent_memory.store(
                "import_graph",
                self._import_graph,
                namespace=namespace,
                ttl_seconds=3600
            )

        if self.interfaces:
            self.persistent_memory.store(
                "interfaces",
                self.interfaces,
                namespace=namespace,
                ttl_seconds=3600
            )

    def restore_indices(self, namespace: str = "repl") -> bool:
        """
        Restore indices from persistent memory.

        Args:
            namespace: Namespace to restore from

        Returns:
            True if any indices were restored
        """
        if not self.persistent_memory:
            return False

        restored = False

        # Restore class index
        item = self.persistent_memory.retrieve("class_index", namespace=namespace)
        if item:
            self._class_index = item.value
            restored = True

        # Restore import graph
        item = self.persistent_memory.retrieve("import_graph", namespace=namespace)
        if item:
            self._import_graph = item.value
            restored = True

        # Restore interfaces
        item = self.persistent_memory.retrieve("interfaces", namespace=namespace)
        if item:
            self.interfaces = item.value
            restored = True

        return restored

    def save_session_state(self) -> None:
        """Save current REPL session state to persistent memory."""
        if not self.persistent_memory or not self.session_id:
            return

        # Update session with current indices
        self.persistent_memory.update_session(self.session_id, {
            "last_save": datetime.now().isoformat(),
            "file_count": len(self.files),
            "interface_count": len(self.interfaces),
            "repo_root": str(self.repo_root)
        })


class RLMREPL:
    """
    The RLM REPL - executes model-generated code against repo context.
    
    This is the read-eval-print loop where:
    1. Model writes Python code
    2. Code executes against REPLContext
    3. Results (or pointers to large results) return to model
    4. Model iterates based on feedback
    """
    
    def __init__(
        self,
        context: REPLContext,
        llm_query_fn: Callable[[str, str], str] = None,
        max_output_size: int = 4000,
    ):
        self.context = context
        self.llm_query_fn = llm_query_fn
        self.max_output_size = max_output_size

        # Execution history
        self.history: list[dict] = []

        # Build namespace with llm_query if provided
        self._namespace = self.context.get_namespace()
        if llm_query_fn:
            self._namespace["llm_query"] = self._wrapped_llm_query

    def close(self) -> None:
        """Close REPL and cleanup resources"""
        if self.context:
            self.context.close()

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
    
    def _wrapped_llm_query(self, prompt: str, data: Any = None) -> str:
        """
        Recursive sub-LLM call from within REPL.
        
        This is the key mechanism for handling large data:
        instead of trying to fit everything in one context,
        the model can call sub-LLMs on chunks.
        """
        if self.llm_query_fn is None:
            return "ERROR: llm_query not available (no LLM function provided)"
        
        # If data is a pointer, resolve it
        if isinstance(data, Pointer):
            data = self.context.memory.resolve(data.id)
        
        # Convert data to string for sub-LLM
        if data is not None:
            data_str = json.dumps(data, default=str, indent=2)
            full_prompt = f"{prompt}\n\nData:\n{data_str}"
        else:
            full_prompt = prompt
        
        return self.llm_query_fn(full_prompt, data_str if data else "")
    
    def execute(self, code: str) -> ExecutionResult:
        """
        Execute code in the REPL context.
        
        This is the 'eval' in read-eval-print.
        """
        import io
        import sys
        import time
        
        # Capture stdout/stderr
        old_stdout, old_stderr = sys.stdout, sys.stderr
        sys.stdout = captured_out = io.StringIO()
        sys.stderr = captured_err = io.StringIO()
        
        result = None
        success = True
        pointers_created = []
        
        start_time = time.time()
        
        try:
            # Try as expression first (to get return value)
            try:
                result = eval(code, self._namespace)
            except SyntaxError:
                # Multi-line code: try to extract last expression value
                try:
                    tree = ast.parse(code)
                    # If last statement is an expression, capture its value
                    if tree.body and isinstance(tree.body[-1], ast.Expr):
                        # Execute all statements except last
                        if len(tree.body) > 1:
                            statements = ast.Module(body=tree.body[:-1], type_ignores=[])
                            exec(compile(statements, '<exec>', 'exec'), self._namespace)
                        # Eval last expression to get its value
                        last_expr = ast.Expression(body=tree.body[-1].value)
                        result = eval(compile(last_expr, '<eval>', 'eval'), self._namespace)
                    else:
                        # All statements, no trailing expression
                        exec(code, self._namespace)
                        result = self._namespace.get('_result', None)
                except SyntaxError:
                    # If parsing fails, fall back to simple exec
                    exec(code, self._namespace)
                    result = self._namespace.get('_result', None)
            
            # Check if result is large, convert to pointer
            if result is not None:
                result_str = json.dumps(result, default=str)
                if len(result_str) > self.max_output_size:
                    pointer = self.context.memory.store(
                        result, 
                        "execution_result",
                        f"Result from: {code[:50]}..."
                    )
                    pointers_created.append(pointer.id)
                    result = pointer
                    
        except Exception as e:
            success = False
            result = f"ERROR: {type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
        
        finally:
            sys.stdout, sys.stderr = old_stdout, old_stderr
        
        execution_time = (time.time() - start_time) * 1000
        
        exec_result = ExecutionResult(
            success=success,
            output=result,
            stdout=captured_out.getvalue(),
            stderr=captured_err.getvalue(),
            execution_time_ms=execution_time,
            pointers_created=pointers_created,
        )
        
        # Record in history
        self.history.append({
            "code": code,
            "result": exec_result,
            "timestamp": datetime.now().isoformat(),
        })
        
        return exec_result
    
    def execute_and_format(self, code: str) -> str:
        """Execute and format result for model consumption."""
        result = self.execute(code)
        
        parts = []
        
        if result.stdout:
            parts.append(f"STDOUT:\n{result.stdout}")
        
        if result.stderr:
            parts.append(f"STDERR:\n{result.stderr}")
        
        if result.success:
            if isinstance(result.output, Pointer):
                parts.append(f"RESULT (stored as pointer): {result.output}")
            elif result.output is not None:
                output_str = json.dumps(result.output, default=str, indent=2)
                parts.append(f"RESULT:\n{output_str}")
            else:
                parts.append("RESULT: (none)")
        else:
            parts.append(f"ERROR:\n{result.output}")
        
        parts.append(f"[Execution time: {result.execution_time_ms:.1f}ms]")
        
        if result.pointers_created:
            parts.append(f"[Pointers created: {result.pointers_created}]")
        
        return "\n\n".join(parts)
    
    def get_context_summary(self) -> str:
        """Get summary of what's loaded in context (for model orientation)."""
        summary = []
        
        summary.append(f"Files loaded: {len(self.context.files)}")
        summary.append(f"Docs loaded: {len(self.context.docs)}")
        summary.append(f"Interfaces found: {len(self.context.interfaces)}")
        summary.append(f"Pointers in memory: {len(self.context.memory.list_pointers())}")
        
        summary.append("\nAvailable in namespace:")
        summary.append("  - files: dict[path, content]")
        summary.append("  - file_index: dict[path, metadata]")
        summary.append("  - docs: dict[path, content]")
        summary.append("  - interfaces: dict[name, definition]")
        summary.append("  - parse_ast(path) -> AST")
        summary.append("  - build_import_graph() -> dict")
        summary.append("  - build_class_index() -> dict")
        summary.append("  - extract_interfaces() -> dict")
        summary.append("  - find_implementations(interface) -> list")
        summary.append("  - store(data, type, summary) -> Pointer")
        summary.append("  - resolve(pointer_id) -> data")
        summary.append("  - llm_query(prompt, data) -> str  # recursive sub-LLM")

        if self.context.persistent_memory:
            summary.append("\nCross-session memory:")
            summary.append("  - get_snapshots() -> session snapshots")
            summary.append("  - get_decisions() -> accumulated decisions")
            summary.append("  - get_learnings() -> accumulated learnings")
            summary.append("  - get_errors() -> error patterns & resolutions")
            summary.append("  - get_interface_history() -> interface evolution")
            summary.append("  - search_memory(query) -> search all namespaces")

        return "\n".join(summary)


def create_repl_for_repo(
    repo_path: str | Path,
    llm_query_fn: Callable = None,
    file_patterns: list[str] = None,
    enable_persistence: bool = True,
    session_id: str = None,
    auto_save: bool = True,
) -> RLMREPL:
    """
    Factory function to create an RLM REPL for a repository.

    Args:
        repo_path: Path to repository root
        llm_query_fn: Optional LLM function for recursive sub-calls
        file_patterns: File glob patterns to load (default: ["**/*.py"])
        enable_persistence: Enable cross-session persistence (default: True)
        session_id: Resume existing session (default: create new)
        auto_save: Auto-save indices after loading (default: True)

    Returns:
        RLMREPL instance with persistence enabled

    Usage:
        # Create new session
        repl = create_repl_for_repo("/path/to/repo")

        # Resume existing session
        repl = create_repl_for_repo("/path/to/repo", session_id="abc-123")

        # Execute code with persistence
        result = repl.execute("len(files)")
        result = repl.execute("build_class_index()")

        # Persistent memory available in namespace
        result = repl.execute("persist_store('my_key', {'data': 123})")
        result = repl.execute("persist_retrieve('my_key')")
    """
    repo_path = Path(repo_path)

    # Create context with persistence (handles session management internally)
    context = REPLContext(
        repo_path,
        enable_persistence=enable_persistence,
        session_id=session_id
    )

    # Create or resume session if persistence enabled
    if enable_persistence and PERSISTENCE_AVAILABLE and context.persistent_memory:
        if session_id is None:
            # Create new session
            session_id = context.persistent_memory.create_session({
                "repo_root": str(repo_path),
                "created": datetime.now().isoformat()
            })
            context.session_id = session_id
        else:
            # Resume existing session
            session_data = context.persistent_memory.resume_session(session_id)
            if session_data is None:
                # Session not found, create new
                session_id = context.persistent_memory.create_session({
                    "repo_root": str(repo_path),
                    "created": datetime.now().isoformat(),
                    "resumed": True
                })
                context.session_id = session_id

    # Try to restore indices first
    indices_restored = False
    if enable_persistence:
        indices_restored = context.restore_indices()

    # Load repo (skip if restored from persistence)
    if not indices_restored:
        context.load_files(patterns=file_patterns)
        context.load_docs()
        context.extract_interfaces()

        # Auto-save indices if requested
        if auto_save:
            context.save_indices()

    # Create REPL
    repl = RLMREPL(context, llm_query_fn=llm_query_fn)

    return repl


# Example usage and self-test
if __name__ == "__main__":
    # Create REPL for current directory
    repl = create_repl_for_repo(".")
    
    print("=== Context Summary ===")
    print(repl.get_context_summary())
    
    print("\n=== Test Executions ===")
    
    # Test 1: Count files
    print("\n> len(files)")
    print(repl.execute_and_format("len(files)"))
    
    # Test 2: List file names
    print("\n> list(files.keys())[:5]")
    print(repl.execute_and_format("list(files.keys())[:5]"))
    
    # Test 3: Build class index (potentially large, may become pointer)
    print("\n> build_class_index()")
    print(repl.execute_and_format("build_class_index()"))
    
    # Test 4: Error handling
    print("\n> undefined_variable")
    print(repl.execute_and_format("undefined_variable"))
