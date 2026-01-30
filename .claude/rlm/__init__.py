"""
RLM (Recursive Language Model) with REPL Runtime

This module implements the core mechanism from the RLM papers:
- Context offloaded into REPL memory as Python variables
- Model writes and executes Python code
- Iterative read-eval-print loop with execution feedback
- Recursive sub-LLM calls via llm_query()
- Pointer system for large outputs (mirrored tools)

Usage:
    from .repl_runtime import create_repl_for_repo, RLMREPL, REPLContext
    
    # Create REPL for a repository
    repl = create_repl_for_repo(
        repo_path="/path/to/repo",
        llm_query_fn=my_llm_function,  # Optional: enables recursive calls
    )
    
    # Execute code
    result = repl.execute("len(files)")
    print(result.output)
    
    # Get formatted output
    output = repl.execute_and_format("build_class_index()")
"""

from .repl_runtime import (
    create_repl_for_repo,
    RLMREPL,
    REPLContext,
    MemoryStore,
    Pointer,
    ExecutionResult,
)

__all__ = [
    "create_repl_for_repo",
    "RLMREPL", 
    "REPLContext",
    "MemoryStore",
    "Pointer",
    "ExecutionResult",
]
