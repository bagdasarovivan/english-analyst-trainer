# db.py
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from datetime import date, timedelta
from typing import Any, Optional, Dict, List

from seed import seed_database, extend_database

APP_DIR = Path(__file__).resolve().parent
DB_PATH = os.environ.get("AET_DB_PATH") or str(APP_DIR / "english_trainer.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_db_ready(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # phrases
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS phrases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phrase_text TEXT NOT NULL,
            note TEXT DEFAULT '',
            tags TEXT DEFAULT '',
            difficulty INTEGER NOT NULL DEFAULT 2,
            ex1 TEXT DEFAULT '',
            ex2 TEXT DEFAULT '',
            ex3 TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now'))
        );
        """
    )

    # contexts (mini cases)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contexts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            text TEXT NOT NULL,
            tags TEXT DEFAULT '',
            level INTEGER NOT NULL DEFAULT 2,
            created_at TEXT DEFAULT (datetime('now'))
        );
        """
    )

    # SRS progress per phrase
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS phrase_srs (
            phrase_id INTEGER PRIMARY KEY,
            last_review TEXT,
            interval_days INTEGER NOT NULL DEFAULT 0,
            ease_factor REAL NOT NULL DEFAULT 2.5,
            due_date TEXT NOT NULL DEFAULT (date('now')),
            correct_streak INTEGER NOT NULL DEFAULT 0,
            total_reviews INTEGER NOT NULL DEFAULT 0,
            correct_reviews INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (phrase_id) REFERENCES phrases(id) ON DELETE CASCADE
        );
        """
    )

    # session events for stats
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS session_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_time TEXT NOT NULL DEFAULT (datetime('now')),
            event_date TEXT NOT NULL DEFAULT (date('now')),
            event_type TEXT NOT NULL, -- warmup/context/production/review
            is_correct INTEGER NOT NULL -- 0/1
        );
        """
    )

    conn.commit()


def seed_if_empty(conn: sqlite3.Connection) -> None:
    """Backward-compatible wrapper."""
    seed_and_extend(conn)


def seed_and_extend(conn: sqlite3.Connection, min_phrases: int = 520, min_contexts: int = 160) -> None:
    """Seed if empty, then extend to at least the minimum counts."""
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) AS n FROM phrases;")
    n = int(cur.fetchone()["n"])
    if n == 0:
        seed_database(conn)
    # Always try to extend (safe no-op if already big enough)
    extend_database(conn, min_phrases=min_phrases, min_contexts=min_contexts)



def _ensure_srs_row(conn: sqlite3.Connection, phrase_id: int) -> None:
    cur = conn.cursor()
    cur.execute("SELECT phrase_id FROM phrase_srs WHERE phrase_id=?;", (phrase_id,))
    if cur.fetchone() is None:
        cur.execute(
            """
            INSERT INTO phrase_srs(phrase_id, due_date)
            VALUES (?, date('now'));
            """,
            (phrase_id,),
        )
        conn.commit()


def add_phrase(
    conn: sqlite3.Connection,
    phrase_text: str,
    note: str,
    tags: str,
    difficulty: int,
    ex1: str = "",
    ex2: str = "",
    ex3: str = "",
) -> int:
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO phrases(phrase_text, note, tags, difficulty, ex1, ex2, ex3)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        (phrase_text, note, tags, int(difficulty), ex1, ex2, ex3),
    )
    phrase_id = int(cur.lastrowid)
    _ensure_srs_row(conn, phrase_id)
    conn.commit()
    return phrase_id


def add_context(conn: sqlite3.Connection, title: str, text: str, tags: str, level: int) -> int:
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO contexts(title, text, tags, level)
        VALUES (?, ?, ?, ?);
        """,
        (title, text, tags, int(level)),
    )
    conn.commit()
    return int(cur.lastrowid)


def search_phrases(
    conn: sqlite3.Connection,
    query: str = "",
    tag: Optional[str] = None,
    difficulty: Optional[int] = None,
    limit: int = 200,
) -> List[Dict[str, Any]]:
    q = f"%{query.strip().lower()}%"
    cur = conn.cursor()

    where = ["1=1"]
    params: list[Any] = []

    if query.strip():
        where.append(
            "(lower(phrase_text) LIKE ? OR lower(note) LIKE ? OR lower(tags) LIKE ? OR lower(ex1) LIKE ? OR lower(ex2) LIKE ? OR lower(ex3) LIKE ?)"
        )
        params.extend([q, q, q, q, q, q])

    if tag:
        where.append("(',' || tags || ',') LIKE ?")
        params.append(f"%,{tag},%")

    if difficulty is not None:
        where.append("difficulty = ?")
        params.append(int(difficulty))

    sql = f"""
        SELECT id, phrase_text, note, tags, difficulty, ex1, ex2, ex3
        FROM phrases
        WHERE {' AND '.join(where)}
        ORDER BY difficulty ASC, phrase_text ASC
        LIMIT ?;
    """
    params.append(int(limit))

    cur.execute(sql, params)
    return [dict(r) for r in cur.fetchall()]


def list_contexts(conn: sqlite3.Connection, query: str = "", limit: int = 50) -> List[Dict[str, Any]]:
    cur = conn.cursor()
    params: list[Any] = []
    where = ["1=1"]
    if query.strip():
        q = f"%{query.strip().lower()}%"
        where.append("(lower(title) LIKE ? OR lower(text) LIKE ? OR lower(tags) LIKE ?)")
        params.extend([q, q, q])

    sql = f"""
        SELECT id, title, text, tags, level
        FROM contexts
        WHERE {' AND '.join(where)}
        ORDER BY level ASC, id DESC
        LIMIT ?;
    """
    params.append(int(limit))
    cur.execute(sql, params)
    return [dict(r) for r in cur.fetchall()]


def get_random_phrase(conn: sqlite3.Connection, difficulty_min: int = 1, difficulty_max: int = 3) -> Dict[str, Any]:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, phrase_text, note, tags, difficulty, ex1, ex2, ex3
        FROM phrases
        WHERE difficulty BETWEEN ? AND ?
        ORDER BY random()
        LIMIT 1;
        """,
        (difficulty_min, difficulty_max),
    )
    row = cur.fetchone()
    if row is None:
        raise RuntimeError("No phrases in database.")
    _ensure_srs_row(conn, int(row["id"]))
    return dict(row)


def get_random_context(conn: sqlite3.Connection, level_min: int = 1, level_max: int = 3) -> Dict[str, Any]:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, title, text, tags, level
        FROM contexts
        WHERE level BETWEEN ? AND ?
        ORDER BY random()
        LIMIT 1;
        """,
        (level_min, level_max),
    )
    row = cur.fetchone()
    if row is None:
        raise RuntimeError("No contexts in database.")
    return dict(row)


def get_due_phrases(conn: sqlite3.Connection, limit: int = 15) -> List[Dict[str, Any]]:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT p.id as phrase_id, p.phrase_text, p.note, p.tags, p.difficulty, p.ex1, p.ex2, p.ex3,
               s.last_review, s.interval_days, s.ease_factor, s.due_date, s.correct_streak, s.total_reviews, s.correct_reviews
        FROM phrase_srs s
        JOIN phrases p ON p.id = s.phrase_id
        WHERE date(s.due_date) <= date('now')
        ORDER BY date(s.due_date) ASC, s.correct_streak ASC, p.difficulty ASC
        LIMIT ?;
        """,
        (int(limit),),
    )
    return [dict(r) for r in cur.fetchall()]


def update_srs_after_review(conn: sqlite3.Connection, phrase_id: int, is_correct: int) -> None:
    """
    Simplified SM-2-ish:
    - correct:
        if interval==0 -> 1 day
        elif interval==1 -> 3 days
        else interval = round(interval * ease_factor)
        ease_factor += 0.05 (capped)
        correct_streak += 1
    - incorrect:
        interval = 1 day (reset-ish)
        ease_factor -= 0.2 (floored)
        correct_streak = 0
    """
    cur = conn.cursor()
    _ensure_srs_row(conn, phrase_id)

    cur.execute(
        "SELECT interval_days, ease_factor, correct_streak, total_reviews, correct_reviews FROM phrase_srs WHERE phrase_id=?;",
        (phrase_id,),
    )
    row = cur.fetchone()
    if row is None:
        return

    interval = int(row["interval_days"])
    ef = float(row["ease_factor"])
    streak = int(row["correct_streak"])
    total = int(row["total_reviews"])
    correct = int(row["correct_reviews"])

    if int(is_correct) == 1:
        if interval <= 0:
            interval = 1
        elif interval == 1:
            interval = 3
        else:
            interval = max(1, int(round(interval * ef)))
        ef = min(3.0, ef + 0.05)
        streak += 1
        correct += 1
    else:
        interval = 1
        ef = max(1.3, ef - 0.2)
        streak = 0

    total += 1
    due = date.today() + timedelta(days=interval)

    cur.execute(
        """
        UPDATE phrase_srs
        SET last_review=datetime('now'),
            interval_days=?,
            ease_factor=?,
            due_date=?,
            correct_streak=?,
            total_reviews=?,
            correct_reviews=?
        WHERE phrase_id=?;
        """,
        (interval, ef, due.isoformat(), streak, total, correct, phrase_id),
    )
    conn.commit()


def record_session_event(conn: sqlite3.Connection, event_type: str, is_correct: int) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO session_events(event_type, is_correct)
        VALUES (?, ?);
        """,
        (event_type, int(is_correct)),
    )
    conn.commit()


def get_stats_summary(conn: sqlite3.Connection) -> Dict[str, Any]:
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) AS n FROM session_events WHERE event_date = date('now');")
    reviews_today = int(cur.fetchone()["n"])

    cur.execute(
        """
        SELECT
            SUM(is_correct) AS ok,
            COUNT(*) AS n
        FROM session_events
        WHERE event_date >= date('now', '-6 days');
        """
    )
    row = cur.fetchone()
    n7 = int(row["n"] or 0)
    ok7 = int(row["ok"] or 0)
    acc7 = (ok7 / n7 * 100.0) if n7 else 0.0

    # streak: consecutive days with >=1 event
    cur.execute(
        """
        SELECT event_date, COUNT(*) AS n
        FROM session_events
        GROUP BY event_date
        ORDER BY event_date DESC
        LIMIT 365;
        """
    )
    days = [r["event_date"] for r in cur.fetchall()]
    streak = 0
    d = date.today()
    day_set = set(days)
    while d.isoformat() in day_set:
        streak += 1
        d = d - timedelta(days=1)

    return {
        "reviews_today": reviews_today,
        "accuracy_7d": acc7,
        "streak_days": streak,
    }


def get_reviews_timeseries(conn: sqlite3.Connection, days: int = 30) -> List[Dict[str, Any]]:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT event_date AS day, COUNT(*) AS reviews
        FROM session_events
        WHERE event_date >= date('now', ?)
        GROUP BY event_date
        ORDER BY event_date ASC;
        """,
        (f"-{int(days-1)} days",),
    )
    return [dict(r) for r in cur.fetchall()]
