import sqlite3
from datetime import date, datetime, timedelta
from typing import Any

from .config import DB_PATH, REVISION_DAYS


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS news_units (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                text TEXT NOT NULL,
                category TEXT NOT NULL,
                importance INTEGER NOT NULL,
                news_date TEXT,
                date_added TEXT NOT NULL,
                revision_stage INTEGER NOT NULL DEFAULT 0,
                retention_status TEXT NOT NULL DEFAULT 'unretained',
                last_question_type TEXT,
                next_revision_date TEXT
            );

            CREATE TABLE IF NOT EXISTS question_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                news_id INTEGER NOT NULL,
                question_type TEXT NOT NULL,
                question_text TEXT NOT NULL,
                options_json TEXT NOT NULL,
                correct_option INTEGER NOT NULL,
                selected_option INTEGER,
                is_correct INTEGER,
                asked_on TEXT NOT NULL,
                session_type TEXT NOT NULL,
                FOREIGN KEY(news_id) REFERENCES news_units(id)
            );

            CREATE TABLE IF NOT EXISTS premains_config (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                exam_date TEXT,
                start_date TEXT,
                end_date TEXT,
                is_active INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS premains_schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                schedule_date TEXT NOT NULL,
                news_id INTEGER NOT NULL,
                is_completed INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(news_id) REFERENCES news_units(id)
            );
            """
        )
        conn.execute("INSERT OR IGNORE INTO premains_config (id, is_active) VALUES (1, 0)")


def insert_news_units(units: list[dict[str, Any]]) -> int:
    today = date.today().isoformat()
    with get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO news_units
            (title, text, category, importance, news_date, date_added, revision_stage, retention_status, next_revision_date)
            VALUES (?, ?, ?, ?, ?, ?, 0, 'unretained', ?)
            """,
            [
                (
                    u["title"],
                    u["text"],
                    u["category"],
                    u["importance"],
                    u.get("news_date"),
                    today,
                    (date.today() + timedelta(days=REVISION_DAYS[0])).isoformat(),
                )
                for u in units
            ],
        )
        return len(units)


def get_new_items_for_retention_check() -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM news_units WHERE last_question_type IS NULL ORDER BY importance DESC, id ASC"
        ).fetchall()


def get_due_revisions(today: str) -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT * FROM news_units
            WHERE retention_status IN ('unretained', 'weak')
            AND next_revision_date IS NOT NULL
            AND next_revision_date <= ?
            ORDER BY importance DESC, next_revision_date ASC
            """,
            (today,),
        ).fetchall()


def save_question_attempt(
    news_id: int,
    question_type: str,
    question_text: str,
    options_json: str,
    correct_option: int,
    selected_option: int,
    is_correct: bool,
    session_type: str,
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO question_history
            (news_id, question_type, question_text, options_json, correct_option, selected_option, is_correct, asked_on, session_type)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                news_id,
                question_type,
                question_text,
                options_json,
                correct_option,
                selected_option,
                int(is_correct),
                datetime.now().isoformat(timespec="seconds"),
                session_type,
            ),
        )


def update_after_attempt(news_id: int, question_type: str, is_correct: bool) -> None:
    with get_connection() as conn:
        item = conn.execute("SELECT * FROM news_units WHERE id = ?", (news_id,)).fetchone()
        stage = item["revision_stage"]
        if is_correct:
            status = "retained"
            next_revision_date = None
        else:
            status = "weak" if stage > 0 else "unretained"
            next_days = REVISION_DAYS[min(stage, len(REVISION_DAYS) - 1)]
            next_revision_date = (date.today() + timedelta(days=next_days)).isoformat()
            stage = min(stage + 1, len(REVISION_DAYS) - 1)

        conn.execute(
            """
            UPDATE news_units
            SET retention_status = ?, revision_stage = ?, last_question_type = ?, next_revision_date = ?
            WHERE id = ?
            """,
            (status, stage, question_type, next_revision_date, news_id),
        )


def get_used_question_types(news_id: int) -> set[str]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT DISTINCT question_type FROM question_history WHERE news_id = ?", (news_id,)
        ).fetchall()
    return {row[0] for row in rows}


def get_stats() -> dict[str, Any]:
    with get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) FROM news_units").fetchone()[0]
        retained = conn.execute("SELECT COUNT(*) FROM news_units WHERE retention_status = 'retained'").fetchone()[0]
        weak_by_cat = conn.execute(
            "SELECT category, COUNT(*) as c FROM news_units WHERE retention_status IN ('weak','unretained') GROUP BY category ORDER BY c DESC"
        ).fetchall()
        rbi = conn.execute(
            "SELECT COUNT(*), SUM(CASE WHEN retention_status='retained' THEN 1 ELSE 0 END) FROM news_units WHERE category='RBI'"
        ).fetchone()
        banking = conn.execute(
            "SELECT COUNT(*), SUM(CASE WHEN retention_status='retained' THEN 1 ELSE 0 END) FROM news_units WHERE category='Banking'"
        ).fetchone()

    def rate(pair: Any) -> float:
        total_items = pair[0] or 0
        retained_items = pair[1] or 0
        return round((retained_items / total_items * 100), 2) if total_items else 0.0

    return {
        "total": total,
        "retention_percent": round((retained / total * 100), 2) if total else 0.0,
        "weak_categories": [(r[0], r[1]) for r in weak_by_cat],
        "rbi_rate": rate(rbi),
        "banking_rate": rate(banking),
    }


def activate_premains(exam_date: str) -> None:
    exam = date.fromisoformat(exam_date)
    start = date.today()
    end = min(start + timedelta(days=9), exam)
    six_month_cutoff = exam - timedelta(days=180)

    with get_connection() as conn:
        conn.execute("DELETE FROM premains_schedule")
        rows = conn.execute(
            """
            SELECT id FROM news_units
            WHERE date(news_date, '+0 day') >= ? OR date_added >= ?
            ORDER BY importance DESC, date_added DESC
            """,
            (six_month_cutoff.isoformat(), six_month_cutoff.isoformat()),
        ).fetchall()
        ids = [r[0] for r in rows]
        if not ids:
            return

        day_slots = (end - start).days + 1
        per_day = max(1, min(20, (len(ids) + day_slots - 1) // day_slots))
        cursor = 0
        for day_idx in range(day_slots):
            quiz_date = (start + timedelta(days=day_idx)).isoformat()
            for _ in range(per_day):
                if cursor >= len(ids):
                    break
                conn.execute(
                    "INSERT INTO premains_schedule (schedule_date, news_id) VALUES (?, ?)",
                    (quiz_date, ids[cursor]),
                )
                cursor += 1

        conn.execute(
            """
            UPDATE premains_config
            SET exam_date=?, start_date=?, end_date=?, is_active=1
            WHERE id=1
            """,
            (exam_date, start.isoformat(), end.isoformat()),
        )


def get_today_premains_items(today: str) -> list[sqlite3.Row]:
    with get_connection() as conn:
        active = conn.execute("SELECT is_active FROM premains_config WHERE id=1").fetchone()[0]
        if not active:
            return []
        return conn.execute(
            """
            SELECT n.* FROM premains_schedule p
            JOIN news_units n ON n.id = p.news_id
            WHERE p.schedule_date = ? AND p.is_completed = 0
            ORDER BY n.importance DESC
            """,
            (today,),
        ).fetchall()


def complete_premains_item(today: str, news_id: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE premains_schedule SET is_completed=1 WHERE schedule_date=? AND news_id=?",
            (today, news_id),
        )
