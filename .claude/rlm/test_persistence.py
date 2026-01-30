"""
Test Suite for Cross-Session Persistent Memory

Verifies integration of SQLite persistence with RLM/REPL runtime.
"""

import sys
import tempfile
import shutil
from pathlib import Path

# Add rlm to path
sys.path.insert(0, str(Path(__file__).parent))

from persistent_memory import SQLiteMemory, MemoryItem
from repl_runtime import create_repl_for_repo, PERSISTENCE_AVAILABLE


class PersistenceTest:
    """Base class for persistence tests"""

    def __init__(self, test_id, description):
        self.test_id = test_id
        self.description = description
        self.passed = None
        self.error = None

    def run(self):
        """Execute test"""
        try:
            self.test_logic()
            self.passed = True
            return True
        except AssertionError as e:
            self.passed = False
            self.error = str(e)
            return False
        except Exception as e:
            self.passed = False
            self.error = f"EXCEPTION: {type(e).__name__}: {str(e)}"
            return False

    def test_logic(self):
        """Override in subclass"""
        raise NotImplementedError

    def report(self):
        """Return formatted test result"""
        status = "[PASS]" if self.passed else "[FAIL]"
        result = f"{status} {self.test_id}: {self.description}\n"
        if not self.passed and self.error:
            result += f"    Error: {self.error}\n"
        return result


# ==============================================================================
# CATEGORY 1: Basic SQLiteMemory Operations
# ==============================================================================

class T1_StoreRetrieve(PersistenceTest):
    def __init__(self):
        super().__init__("T1.1", "Store and retrieve simple value")

    def test_logic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            mem = SQLiteMemory(str(db_path))

            # Store
            mem.store("test_key", "test_value")

            # Retrieve
            item = mem.retrieve("test_key")
            assert item is not None, "Item not found"
            assert item.value == "test_value", f"Expected 'test_value', got {item.value}"

            mem.close()


class T2_NamespaceIsolation(PersistenceTest):
    def __init__(self):
        super().__init__("T1.2", "Namespace isolation")

    def test_logic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            mem = SQLiteMemory(str(db_path))

            # Store same key in different namespaces
            mem.store("key", "value_ns1", namespace="ns1")
            mem.store("key", "value_ns2", namespace="ns2")

            # Retrieve from each namespace
            item1 = mem.retrieve("key", namespace="ns1")
            item2 = mem.retrieve("key", namespace="ns2")

            assert item1.value == "value_ns1", "NS1 value incorrect"
            assert item2.value == "value_ns2", "NS2 value incorrect"

            mem.close()


class T3_SearchWildcard(PersistenceTest):
    def __init__(self):
        super().__init__("T1.3", "Search with wildcard pattern")

    def test_logic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            mem = SQLiteMemory(str(db_path))

            # Store multiple keys
            mem.store("user_123", {"id": 123})
            mem.store("user_456", {"id": 456})
            mem.store("admin_789", {"id": 789})

            # Search for user_* pattern
            results = mem.search("user_*", limit=10)

            assert len(results) == 2, f"Expected 2 results, got {len(results)}"
            assert all(r.key.startswith("user_") for r in results), "Non-user keys returned"

            mem.close()


class T4_TTLExpiration(PersistenceTest):
    def __init__(self):
        super().__init__("T1.4", "TTL expiration")

    def test_logic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            mem = SQLiteMemory(str(db_path))

            # Store with 0-second TTL (immediately expired)
            mem.store("expire_key", "value", ttl_seconds=0)

            # Should not retrieve expired item
            item = mem.retrieve("expire_key")
            assert item is None, "Expired item should not be retrieved"

            # Cleanup expired
            deleted = mem.cleanup_expired()
            assert deleted >= 1, "Should have deleted at least one item"

            mem.close()


class T5_SessionManagement(PersistenceTest):
    def __init__(self):
        super().__init__("T1.5", "Session create/resume/update")

    def test_logic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            mem = SQLiteMemory(str(db_path))

            # Create session
            session_id = mem.create_session({"user": "alice", "count": 1})
            assert session_id is not None, "Session ID not returned"

            # Resume session
            data = mem.resume_session(session_id)
            assert data is not None, "Session not found"
            assert data["user"] == "alice", "Session data incorrect"

            # Update session
            success = mem.update_session(session_id, {"count": 2})
            assert success, "Session update failed"

            # Verify update
            data = mem.resume_session(session_id)
            assert data["count"] == 2, "Session not updated"

            mem.close()


# ==============================================================================
# CATEGORY 2: REPL Integration Tests
# ==============================================================================

class T6_REPLPersistenceEnabled(PersistenceTest):
    def __init__(self):
        super().__init__("T2.1", "REPL creates persistent memory")

    def test_logic(self):
        if not PERSISTENCE_AVAILABLE:
            raise AssertionError("Persistence not available")

        with tempfile.TemporaryDirectory() as tmpdir:
            with create_repl_for_repo(tmpdir, enable_persistence=True) as repl:
                # Check persistence is enabled
                assert repl.context.persistent_memory is not None, "Persistent memory not created"

                # Check session ID assigned
                assert repl.context.session_id is not None, "Session ID not assigned"


class T7_REPLPersistentNamespace(PersistenceTest):
    def __init__(self):
        super().__init__("T2.2", "REPL exposes persistent memory in namespace")

    def test_logic(self):
        if not PERSISTENCE_AVAILABLE:
            raise AssertionError("Persistence not available")

        with tempfile.TemporaryDirectory() as tmpdir:
            with create_repl_for_repo(tmpdir, enable_persistence=True) as repl:
                # Check namespace includes persistent operations
                result = repl.execute('"persistent" in dir()')
                assert result.output == True, "persistent not in namespace"

                result = repl.execute('"persist_store" in dir()')
                assert result.output == True, "persist_store not in namespace"


class T8_REPLPersistStore(PersistenceTest):
    def __init__(self):
        super().__init__("T2.3", "REPL can store to persistent memory")

    def test_logic(self):
        if not PERSISTENCE_AVAILABLE:
            raise AssertionError("Persistence not available")

        with tempfile.TemporaryDirectory() as tmpdir:
            with create_repl_for_repo(tmpdir, enable_persistence=True) as repl:
                # Store via REPL
                result = repl.execute('persist_store("my_key", {"data": 123})')
                assert result.success, f"Store failed: {result.output}"

                # Retrieve via REPL
                result = repl.execute('persist_retrieve("my_key")')
                assert result.success, f"Retrieve failed: {result.output}"
                assert result.output is not None, "Item not retrieved"


class T9_REPLIndexPersistence(PersistenceTest):
    def __init__(self):
        super().__init__("T2.4", "REPL saves/restores indices")

    def test_logic(self):
        if not PERSISTENCE_AVAILABLE:
            raise AssertionError("Persistence not available")

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test file
            test_file = Path(tmpdir) / "test.py"
            test_file.write_text("class TestClass:\n    pass\n")

            session_id = None

            # Session 1: Load and save indices
            with create_repl_for_repo(tmpdir, enable_persistence=True) as repl1:
                session_id = repl1.context.session_id

                # Build class index
                result = repl1.execute("build_class_index()")
                assert result.success, "Build class index failed"

                # Save indices
                repl1.context.save_indices()

            # Session 2: Restore indices (new REPL instance)
            with create_repl_for_repo(
                tmpdir,
                enable_persistence=True,
                session_id=session_id,
                auto_save=False
            ) as repl2:
                # Check if index was restored
                restored = repl2.context.restore_indices()
                assert restored, "Indices not restored"


class T10_CrossSessionPersistence(PersistenceTest):
    def __init__(self):
        super().__init__("T2.5", "Data persists across REPL sessions")

    def test_logic(self):
        if not PERSISTENCE_AVAILABLE:
            raise AssertionError("Persistence not available")

        with tempfile.TemporaryDirectory() as tmpdir:
            # Session 1: Store data
            with create_repl_for_repo(tmpdir, enable_persistence=True) as repl1:
                result = repl1.execute('persist_store("cross_session", "session_1_data", namespace="test")')
                assert result.success, "Store failed"
            # REPL1 closed here (simulates process restart)

            # Session 2: Retrieve data (new REPL, new process simulation)
            with create_repl_for_repo(tmpdir, enable_persistence=True) as repl2:
                result = repl2.execute('persist_retrieve("cross_session", namespace="test")')
                assert result.success, f"Retrieve failed: {result.output}"
                assert result.output is not None, "Item not found"

                # Value should match
                result = repl2.execute('persist_retrieve("cross_session", namespace="test").value')
                assert result.output == "session_1_data", "Data mismatch across sessions"


# ==============================================================================
# TEST RUNNER
# ==============================================================================

def run_persistence_tests():
    """Execute all persistence tests"""

    tests = [
        # Category 1: SQLiteMemory Operations
        T1_StoreRetrieve(),
        T2_NamespaceIsolation(),
        T3_SearchWildcard(),
        T4_TTLExpiration(),
        T5_SessionManagement(),

        # Category 2: REPL Integration
        T6_REPLPersistenceEnabled(),
        T7_REPLPersistentNamespace(),
        T8_REPLPersistStore(),
        T9_REPLIndexPersistence(),
        T10_CrossSessionPersistence(),
    ]

    print("=" * 80)
    print("PERSISTENT MEMORY TEST SUITE")
    print("=" * 80)
    print()

    if not PERSISTENCE_AVAILABLE:
        print("[WARNING] Persistence module not available - some tests will fail")
        print()

    results = {
        'total': len(tests),
        'passed': 0,
        'failed': 0
    }

    failed_tests = []

    for test in tests:
        passed = test.run()
        print(test.report())

        if passed:
            results['passed'] += 1
        else:
            results['failed'] += 1
            failed_tests.append(test)

    # Summary
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Total tests:  {results['total']}")
    print(f"Passed:       {results['passed']} ({results['passed']/results['total']*100:.1f}%)")
    print(f"Failed:       {results['failed']} ({results['failed']/results['total']*100:.1f}%)")
    print()

    # Failed test details
    if failed_tests:
        print("=" * 80)
        print("FAILED TEST DETAILS")
        print("=" * 80)
        for test in failed_tests:
            print(f"{test.test_id}: {test.description}")
            print(f"  Error: {test.error}")
            print()

    # Overall verdict
    print("=" * 80)
    print("VERDICT")
    print("=" * 80)

    if results['failed'] == 0:
        print("[PASS] All persistence tests passed")
    else:
        print(f"[FAIL] {results['failed']} test(s) failed")

    print()

    return 0 if results['failed'] == 0 else 1


if __name__ == "__main__":
    exit_code = run_persistence_tests()
    sys.exit(exit_code)
