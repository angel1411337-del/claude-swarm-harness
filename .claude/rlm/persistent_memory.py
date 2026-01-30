"""
Cross-Session Persistent Memory for RLM/REPL

Based on Claude Flow's documented memory system:
- SQLite database at .swarm/memory.db
- KV store with namespaces and TTL
- Session management for conversation continuity
- Search capabilities with wildcards

Reference: https://github.com/ruvnet/claude-flow/wiki/Memory-System
"""

import json
import os
import sqlite3
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional


def _ensure_dir(path: str) -> None:
    """Ensure parent directory exists"""
    os.makedirs(os.path.dirname(path), exist_ok=True)


@dataclass
class MemoryItem:
    """A single memory entry"""
    key: str
    value: Any
    namespace: str = "default"
    metadata: Optional[dict] = None
    expires_at: Optional[str] = None  # ISO string
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dict for serialization"""
        return {
            'key': self.key,
            'value': self.value,
            'namespace': self.namespace,
            'metadata': self.metadata,
            'expires_at': self.expires_at,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }


@dataclass
class SessionData:
    """Session information"""
    id: str
    data: dict
    created_at: str
    last_accessed: str
    expires_at: Optional[str] = None


class SQLiteMemory:
    """
    Persistent memory storage using SQLite.

    Modeled after claude-flow's documented memory_store + sessions tables.
    Default DB path: .swarm/memory.db (project-local)

    Features:
    - Key-value storage with namespaces
    - TTL (time-to-live) for automatic expiration
    - Session management for conversation continuity
    - Search with wildcard patterns
    - WAL mode for concurrent access
    """

    def __init__(self, db_path: str = ".swarm/memory.db"):
        """
        Initialize persistent memory storage.

        Args:
            db_path: Path to SQLite database (default: .swarm/memory.db)
        """
        self.db_path = db_path
        _ensure_dir(db_path)

        # Connect with WAL mode for better concurrency (Claude Flow recommendation)
        self.conn = sqlite3.connect(
            db_path,
            timeout=30,
            check_same_thread=False,
            isolation_level=None  # Autocommit mode
        )
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        """Initialize database schema"""
        cur = self.conn.cursor()

        # Enable WAL mode (recommended by Claude Flow docs)
        cur.execute("PRAGMA journal_mode=WAL;")
        cur.execute("PRAGMA synchronous=NORMAL;")
        cur.execute("PRAGMA busy_timeout=5000;")

        # Memory store table (KV with namespace + TTL)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS memory_store (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            namespace TEXT DEFAULT 'default',
            metadata TEXT,
            created_at TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            updated_at TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            expires_at TEXT,
            UNIQUE(key, namespace)
        );
        """)

        # Sessions table (for conversation continuity)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            data TEXT NOT NULL,
            created_at TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            last_accessed TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
            expires_at TEXT
        );
        """)

        # Indexes for performance
        cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_memory_ns_key
        ON memory_store(namespace, key);
        """)

        cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_memory_expires
        ON memory_store(expires_at);
        """)

        cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_sessions_expires
        ON sessions(expires_at);
        """)

    def close(self) -> None:
        """Close database connection"""
        if self.conn:
            self.conn.close()

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()

    # =========================================================================
    # Memory (KV) Operations
    # =========================================================================

    def store(
        self,
        key: str,
        value: Any,
        namespace: str = "default",
        ttl_seconds: Optional[int] = None,
        metadata: Optional[dict] = None
    ) -> None:
        """
        Store a key-value pair with optional TTL.

        Args:
            key: Unique key within namespace
            value: Value to store (will be JSON serialized)
            namespace: Namespace for grouping (default: "default")
            ttl_seconds: Time-to-live in seconds (None = no expiration)
            metadata: Optional metadata dict
        """
        cur = self.conn.cursor()

        meta_json = json.dumps(metadata) if metadata is not None else None
        val_json = json.dumps(value, ensure_ascii=False)

        if ttl_seconds is None:
            # No expiration
            cur.execute("""
            INSERT INTO memory_store(key, value, namespace, metadata, updated_at, expires_at)
            VALUES(?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'), NULL)
            ON CONFLICT(key, namespace) DO UPDATE SET
                value=excluded.value,
                metadata=excluded.metadata,
                updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                expires_at=NULL;
            """, (key, val_json, namespace, meta_json))
        else:
            # With expiration
            cur.execute("""
            INSERT INTO memory_store(key, value, namespace, metadata, updated_at, expires_at)
            VALUES(?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                   strftime('%Y-%m-%dT%H:%M:%fZ','now', ?))
            ON CONFLICT(key, namespace) DO UPDATE SET
                value=excluded.value,
                metadata=excluded.metadata,
                updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                expires_at=excluded.expires_at;
            """, (key, val_json, namespace, meta_json, f"+{ttl_seconds} seconds"))

    def retrieve(self, key: str, namespace: str = "default") -> Optional[MemoryItem]:
        """
        Retrieve a value by key.

        Args:
            key: Key to retrieve
            namespace: Namespace to search in

        Returns:
            MemoryItem if found and not expired, None otherwise
        """
        cur = self.conn.cursor()
        cur.execute("""
        SELECT * FROM memory_store
        WHERE key=? AND namespace=?
          AND (expires_at IS NULL OR expires_at > strftime('%Y-%m-%dT%H:%M:%fZ','now'))
        """, (key, namespace))

        row = cur.fetchone()
        if not row:
            return None

        metadata = json.loads(row["metadata"]) if row["metadata"] else None
        return MemoryItem(
            key=row["key"],
            value=json.loads(row["value"]),
            namespace=row["namespace"],
            metadata=metadata,
            expires_at=row["expires_at"],
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )

    def search(
        self,
        pattern: str,
        namespace: str = "default",
        limit: int = 10
    ) -> list[MemoryItem]:
        """
        Search for keys matching a pattern.

        Args:
            pattern: Search pattern with '*' wildcard (e.g., "user_*")
            namespace: Namespace to search in
            limit: Maximum number of results

        Returns:
            List of matching MemoryItems (most recently updated first)
        """
        # Convert wildcard pattern to SQL LIKE pattern
        like_pattern = pattern.replace("*", "%")

        cur = self.conn.cursor()
        cur.execute("""
        SELECT * FROM memory_store
        WHERE namespace=?
          AND key LIKE ?
          AND (expires_at IS NULL OR expires_at > strftime('%Y-%m-%dT%H:%M:%fZ','now'))
        ORDER BY updated_at DESC
        LIMIT ?
        """, (namespace, like_pattern, limit))

        rows = cur.fetchall()

        items = []
        for r in rows:
            items.append(MemoryItem(
                key=r["key"],
                value=json.loads(r["value"]),
                namespace=r["namespace"],
                metadata=json.loads(r["metadata"]) if r["metadata"] else None,
                expires_at=r["expires_at"],
                created_at=r["created_at"],
                updated_at=r["updated_at"]
            ))
        return items

    def list_all(self, namespace: str = "default", limit: int = 100) -> list[MemoryItem]:
        """
        List all non-expired items in a namespace.

        Args:
            namespace: Namespace to list
            limit: Maximum number of results

        Returns:
            List of MemoryItems
        """
        return self.search("*", namespace=namespace, limit=limit)

    def delete(self, key: str, namespace: str = "default") -> bool:
        """
        Delete a key.

        Args:
            key: Key to delete
            namespace: Namespace

        Returns:
            True if key existed and was deleted, False otherwise
        """
        cur = self.conn.cursor()
        cur.execute("DELETE FROM memory_store WHERE key=? AND namespace=?", (key, namespace))
        return cur.rowcount > 0

    def cleanup_expired(self) -> int:
        """
        Remove expired entries.

        Returns:
            Number of entries deleted
        """
        cur = self.conn.cursor()

        # Clean memory_store
        cur.execute("""
        DELETE FROM memory_store
        WHERE expires_at IS NOT NULL
          AND expires_at <= strftime('%Y-%m-%dT%H:%M:%fZ','now')
        """)
        memory_deleted = cur.rowcount

        # Clean sessions
        cur.execute("""
        DELETE FROM sessions
        WHERE expires_at IS NOT NULL
          AND expires_at <= strftime('%Y-%m-%dT%H:%M:%fZ','now')
        """)
        session_deleted = cur.rowcount

        return memory_deleted + session_deleted

    # =========================================================================
    # Session Operations
    # =========================================================================

    def create_session(
        self,
        data: dict,
        ttl_seconds: Optional[int] = None
    ) -> str:
        """
        Create a new session.

        Args:
            data: Session data dict
            ttl_seconds: Session expiration time (None = no expiration)

        Returns:
            Session ID (UUID)
        """
        session_id = str(uuid.uuid4())
        cur = self.conn.cursor()
        data_json = json.dumps(data, ensure_ascii=False)

        if ttl_seconds is None:
            cur.execute("""
            INSERT INTO sessions(id, data, last_accessed, expires_at)
            VALUES(?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'), NULL)
            """, (session_id, data_json))
        else:
            cur.execute("""
            INSERT INTO sessions(id, data, last_accessed, expires_at)
            VALUES(?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'),
                   strftime('%Y-%m-%dT%H:%M:%fZ','now', ?))
            """, (session_id, data_json, f"+{ttl_seconds} seconds"))

        return session_id

    def resume_session(self, session_id: str) -> Optional[dict]:
        """
        Resume an existing session (updates last_accessed).

        Args:
            session_id: Session ID to resume

        Returns:
            Session data dict if found and not expired, None otherwise
        """
        cur = self.conn.cursor()
        cur.execute("""
        SELECT data FROM sessions
        WHERE id=?
          AND (expires_at IS NULL OR expires_at > strftime('%Y-%m-%dT%H:%M:%fZ','now'))
        """, (session_id,))

        row = cur.fetchone()
        if not row:
            return None

        # Update last_accessed
        cur.execute("""
        UPDATE sessions SET last_accessed=strftime('%Y-%m-%dT%H:%M:%fZ','now')
        WHERE id=?
        """, (session_id,))

        return json.loads(row["data"])

    def update_session(self, session_id: str, data_patch: dict) -> bool:
        """
        Update session data (merges with existing data).

        Args:
            session_id: Session ID
            data_patch: Dict to merge into existing session data

        Returns:
            True if session was updated, False if not found
        """
        current = self.resume_session(session_id)
        if current is None:
            return False

        # Merge patch into current data
        current.update(data_patch)

        cur = self.conn.cursor()
        cur.execute("""
        UPDATE sessions
        SET data=?, last_accessed=strftime('%Y-%m-%dT%H:%M:%fZ','now')
        WHERE id=?
        """, (json.dumps(current, ensure_ascii=False), session_id))

        return True

    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session.

        Args:
            session_id: Session ID to delete

        Returns:
            True if session existed and was deleted
        """
        cur = self.conn.cursor()
        cur.execute("DELETE FROM sessions WHERE id=?", (session_id,))
        return cur.rowcount > 0

    def list_sessions(self, limit: int = 10) -> list[SessionData]:
        """
        List recent sessions.

        Args:
            limit: Maximum number of sessions to return

        Returns:
            List of SessionData objects
        """
        cur = self.conn.cursor()
        cur.execute("""
        SELECT * FROM sessions
        WHERE expires_at IS NULL OR expires_at > strftime('%Y-%m-%dT%H:%M:%fZ','now')
        ORDER BY last_accessed DESC
        LIMIT ?
        """, (limit,))

        rows = cur.fetchall()

        sessions = []
        for r in rows:
            sessions.append(SessionData(
                id=r["id"],
                data=json.loads(r["data"]),
                created_at=r["created_at"],
                last_accessed=r["last_accessed"],
                expires_at=r["expires_at"]
            ))
        return sessions

    # =========================================================================
    # Utility Methods
    # =========================================================================

    def get_stats(self) -> dict:
        """
        Get database statistics.

        Returns:
            Dict with counts and sizes
        """
        cur = self.conn.cursor()

        # Memory store stats
        cur.execute("SELECT COUNT(*) as count FROM memory_store")
        memory_count = cur.fetchone()["count"]

        cur.execute("""
        SELECT COUNT(*) as count FROM memory_store
        WHERE expires_at IS NOT NULL
          AND expires_at <= strftime('%Y-%m-%dT%H:%M:%fZ','now')
        """)
        expired_count = cur.fetchone()["count"]

        # Session stats
        cur.execute("SELECT COUNT(*) as count FROM sessions")
        session_count = cur.fetchone()["count"]

        # Namespace breakdown
        cur.execute("""
        SELECT namespace, COUNT(*) as count
        FROM memory_store
        WHERE expires_at IS NULL OR expires_at > strftime('%Y-%m-%dT%H:%M:%fZ','now')
        GROUP BY namespace
        """)
        namespaces = {row["namespace"]: row["count"] for row in cur.fetchall()}

        # Database size
        db_size = Path(self.db_path).stat().st_size if Path(self.db_path).exists() else 0

        return {
            "memory_items": memory_count,
            "expired_items": expired_count,
            "sessions": session_count,
            "namespaces": namespaces,
            "db_size_bytes": db_size,
            "db_path": self.db_path
        }
