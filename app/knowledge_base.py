from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional


SCHEMA = """
CREATE TABLE IF NOT EXISTS papers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    zotero_item_id INTEGER,
    title TEXT NOT NULL,
    authors TEXT,
    venue TEXT,
    abstract TEXT,
    research_question TEXT,
    methods TEXT,
    results TEXT,
    conclusion TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(zotero_item_id)
);
"""


@dataclass
class PaperRecord:
    zotero_item_id: Optional[int]
    title: str
    authors: Optional[str]
    venue: Optional[str]
    abstract: Optional[str]
    research_question: Optional[str]
    methods: Optional[str]
    results: Optional[str]
    conclusion: Optional[str]


class KnowledgeBase:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(SCHEMA)

    def upsert_papers(self, records: Iterable[PaperRecord]) -> int:
        inserted = 0
        with self.connect() as connection:
            for record in records:
                cursor = connection.execute(
                    """
                    INSERT OR IGNORE INTO papers (
                        zotero_item_id,
                        title,
                        authors,
                        venue,
                        abstract,
                        research_question,
                        methods,
                        results,
                        conclusion
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record.zotero_item_id,
                        record.title,
                        record.authors,
                        record.venue,
                        record.abstract,
                        record.research_question,
                        record.methods,
                        record.results,
                        record.conclusion,
                    ),
                )
                inserted += cursor.rowcount
        return inserted

    def list_papers(self) -> list[sqlite3.Row]:
        with self.connect() as connection:
            return connection.execute(
                "SELECT * FROM papers ORDER BY created_at DESC, id DESC"
            ).fetchall()

    def get_paper(self, paper_id: int) -> Optional[sqlite3.Row]:
        with self.connect() as connection:
            return connection.execute(
                "SELECT * FROM papers WHERE id = ?",
                (paper_id,),
            ).fetchone()
