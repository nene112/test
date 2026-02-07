from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional


FIELD_MAP = {
    "title": "title",
    "abstractNote": "abstract",
    "publicationTitle": "publicationTitle",
    "publisher": "publisher",
}


@dataclass
class ZoteroItem:
    item_id: int
    title: str
    authors: Optional[str]
    venue: Optional[str]
    abstract: Optional[str]


def _fetch_fields(connection: sqlite3.Connection, item_id: int) -> dict[str, str]:
    rows = connection.execute(
        """
        SELECT fields.fieldName, itemDataValues.value
        FROM itemData
        JOIN itemDataValues ON itemData.valueID = itemDataValues.valueID
        JOIN fields ON itemData.fieldID = fields.fieldID
        WHERE itemData.itemID = ?
        """,
        (item_id,),
    ).fetchall()
    return {row[0]: row[1] for row in rows}


def _fetch_authors(connection: sqlite3.Connection, item_id: int) -> Optional[str]:
    rows = connection.execute(
        """
        SELECT creators.lastName, creators.firstName
        FROM itemCreators
        JOIN creators ON itemCreators.creatorID = creators.creatorID
        WHERE itemCreators.itemID = ?
        ORDER BY itemCreators.orderIndex ASC
        """,
        (item_id,),
    ).fetchall()
    if not rows:
        return None
    names = [
        (f"{row[1]} {row[0]}".strip() if row[1] else row[0])
        for row in rows
    ]
    return "; ".join(names)


def _fetch_item_ids(connection: sqlite3.Connection) -> Iterable[int]:
    rows = connection.execute(
        """
        SELECT items.itemID
        FROM items
        JOIN itemTypes ON items.itemTypeID = itemTypes.itemTypeID
        WHERE items.deleted = 0
          AND itemTypes.typeName NOT IN ('attachment', 'note')
        ORDER BY items.itemID DESC
        """,
    ).fetchall()
    return [row[0] for row in rows]


def iter_items(zotero_db_path: Path) -> Iterable[ZoteroItem]:
    connection = sqlite3.connect(zotero_db_path)
    try:
        for item_id in _fetch_item_ids(connection):
            fields = _fetch_fields(connection, item_id)
            title = fields.get("title")
            if not title:
                continue
            venue = fields.get("publicationTitle") or fields.get("publisher")
            abstract = fields.get("abstractNote")
            authors = _fetch_authors(connection, item_id)
            yield ZoteroItem(
                item_id=item_id,
                title=title,
                authors=authors,
                venue=venue,
                abstract=abstract,
            )
    finally:
        connection.close()
