"""SQLite 기반 사용자 저장소.

DATABASE_URL 은 요청 시점마다 새로 읽는다 (env var 를 import 시점에
고정하면 테스트에서 임시 DB로 바꿔치기할 수 없기 때문).
"""

import os
import sqlite3
from contextlib import closing

_SQLITE_PREFIX = "sqlite:///"


def _database_path() -> str:
    url = os.getenv("DATABASE_URL", "sqlite:///./app.db")
    if not url.startswith(_SQLITE_PREFIX):
        raise RuntimeError(
            f"지원하지 않는 DATABASE_URL 형식입니다: {url!r} ({_SQLITE_PREFIX} 로 시작해야 합니다)"
        )
    return url[len(_SQLITE_PREFIX):]


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(_database_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(get_connection()) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider TEXT NOT NULL,
                provider_id TEXT NOT NULL,
                nickname TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(provider, provider_id)
            )
            """
        )
        conn.commit()


def create_user(provider: str, provider_id: str, nickname: str) -> dict:
    with closing(get_connection()) as conn:
        cur = conn.execute(
            "INSERT INTO users (provider, provider_id, nickname) VALUES (?, ?, ?)",
            (provider, provider_id, nickname),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return dict(row)


def get_user_by_id(user_id: int) -> dict | None:
    with closing(get_connection()) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


def get_user_by_provider(provider: str, provider_id: str) -> dict | None:
    with closing(get_connection()) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE provider = ? AND provider_id = ?",
            (provider, provider_id),
        ).fetchone()
        return dict(row) if row else None
