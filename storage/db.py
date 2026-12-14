import sqlite3
from config import DB_PATH


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transcripts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                speaker TEXT NOT NULL,
                original TEXT NOT NULL,
                translated TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS transcripts_fts
            USING fts5(original, translated, content='transcripts', content_rowid='id')
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS transcripts_ai AFTER INSERT ON transcripts BEGIN
                INSERT INTO transcripts_fts(rowid, original, translated)
                VALUES (new.id, new.original, new.translated);
            END
        """)


def save_entry(timestamp: str, speaker: str, original: str, translated: str):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO transcripts (timestamp, speaker, original, translated) VALUES (?, ?, ?, ?)",
            (timestamp, speaker, original, translated),
        )


def get_recent_entries(limit: int = 50):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "SELECT timestamp, speaker, original, translated FROM transcripts ORDER BY id DESC LIMIT ?",
            (limit,),
        )
        return cur.fetchall()


def search_entries(query: str, limit: int = 50):
    with sqlite3.connect(DB_PATH) as conn:
        try:
            cur = conn.execute(
                """
                SELECT t.timestamp, t.speaker, t.original, t.translated
                FROM transcripts t
                JOIN transcripts_fts f ON t.id = f.rowid
                WHERE transcripts_fts MATCH ?
                ORDER BY t.id DESC LIMIT ?
                """,
                (query, limit),
            )
            return cur.fetchall()
        except sqlite3.OperationalError:
            like_q = f"%{query}%"
            cur = conn.execute(
                """
                SELECT timestamp, speaker, original, translated
                FROM transcripts
                WHERE original LIKE ? OR translated LIKE ?
                ORDER BY id DESC LIMIT ?
                """,
                (like_q, like_q, limit),
            )
            return cur.fetchall()
