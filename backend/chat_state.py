import uuid
import time
import sqlite3
import os
from typing import List, Dict, Any, Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "chat_history.sqlite3")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY,
  title TEXT,
  created_at INTEGER
);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id TEXT,
  role TEXT,
  content TEXT,
  ts INTEGER,
  FOREIGN KEY(session_id) REFERENCES sessions(id)
);
CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id, ts);
"""

class SQLiteChatStore:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._conn() as con:
            con.executescript(SCHEMA_SQL)

    def get_session_id(self, session_id: Optional[str] = None) -> str:
        if session_id:
            self.ensure_session(session_id)
            return session_id
        new_id = str(uuid.uuid4())
        with self._conn() as con:
            con.execute(
                "INSERT INTO sessions (id, title, created_at) VALUES (?, ?, ?)",
                (new_id, "New chat", int(time.time() * 1000)),
            )
        return new_id

    def ensure_session(self, session_id: str) -> None:
        with self._conn() as con:
            cur = con.execute("SELECT 1 FROM sessions WHERE id=?", (session_id,))
            if cur.fetchone() is None:
                con.execute(
                    "INSERT INTO sessions (id, title, created_at) VALUES (?, ?, ?)",
                    (session_id, "Imported chat", int(time.time() * 1000)),
                )

    def add_message(self, session_id: str, role: str, content: str) -> None:
        ts = int(time.time() * 1000)
        with self._conn() as con:
            con.execute(
                "INSERT INTO messages (session_id, role, content, ts) VALUES (?, ?, ?, ?)",
                (session_id, role, content, ts),
            )
            # If this is first user message, set a nicer title
            if role == "user":
                con.execute(
                    "UPDATE sessions SET title = COALESCE(NULLIF(title, 'New chat'), ?) WHERE id=?",
                    (content[:60], session_id),
                )

    def get_history(self, session_id: str) -> List[Dict[str, Any]]:
        with self._conn() as con:
            cur = con.execute(
                "SELECT role, content, ts FROM messages WHERE session_id=? ORDER BY ts ASC",
                (session_id,),
            )
            rows = cur.fetchall()
            return [{"role": r[0], "content": r[1], "ts": r[2]} for r in rows]

    def list_sessions(self) -> List[Dict[str, Any]]:
        with self._conn() as con:
            cur = con.execute(
                """
                SELECT s.id, s.title, s.created_at
                FROM sessions s
                WHERE EXISTS (SELECT 1 FROM messages m WHERE m.session_id = s.id)
                ORDER BY s.created_at DESC
                """
            )
            rows = cur.fetchall()
            return [
                {"id": r[0], "title": r[1] or "Untitled", "created_at": r[2]}
                for r in rows
            ]

chat_store = SQLiteChatStore()