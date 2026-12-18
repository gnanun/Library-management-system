from pathlib import Path

import psycopg
from psycopg.rows import dict_row


def query(url, sql, params=()):
    """Run one statement in its own transaction; return rows if any."""
    with psycopg.connect(url, row_factory=dict_row) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall() if cur.description else []


def init(url):
    with psycopg.connect(url) as conn:
        conn.execute(Path(__file__).with_name("schema.sql").read_text())
