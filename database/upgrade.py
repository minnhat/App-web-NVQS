"""Nâng cấp DB nền tại chỗ, giữ nguyên khóa, dữ liệu và lịch sử."""
import sqlite3
from pathlib import Path

MIGRATION = Path(__file__).parent / "migrations/001_chung_tu.sql"


def statements(script):
    current = ""
    for line in script.splitlines(keepends=True):
        current += line
        if sqlite3.complete_statement(current):
            yield current
            current = ""
    if current.strip():
        raise ValueError("Migration SQL chưa hoàn chỉnh")


def upgrade(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version == 1:
        return
    if version != 0:
        raise ValueError("Phiên bản CSDL chưa được hỗ trợ.")
    db.execute("BEGIN IMMEDIATE")
    try:
        if db.execute("PRAGMA user_version").fetchone()[0] == 1:
            db.commit()
            return
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"CONGDAN", "NGUOIDUNG", "XETDUYET", "LENHGOI", "CANHBAO"} <= tables:
            raise ValueError("Tệp đã chọn không phải CSDL NVQS của ứng dụng.")
        for sql in statements(MIGRATION.read_text(encoding="utf-8")):
            db.execute(sql)
        db.execute("PRAGMA user_version=1")
        db.commit()
    except Exception:
        db.rollback()
        raise
