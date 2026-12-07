"""Nâng cấp DB nền tại chỗ, giữ nguyên khóa, dữ liệu và lịch sử."""
import sqlite3
from pathlib import Path

MIGRATIONS = (
    "001_chung_tu.sql",
    "002_ho_so_dot.sql",
    "003_ma_ba_cap.sql",
)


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
    if version == len(MIGRATIONS):
        return
    if not 0 <= version <= len(MIGRATIONS):
        raise ValueError("Phiên bản CSDL chưa được hỗ trợ.")
    db.execute("BEGIN IMMEDIATE")
    try:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if not 0 <= version <= len(MIGRATIONS):
            raise ValueError("Phiên bản CSDL chưa được hỗ trợ.")
        if version == 0:
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"CONGDAN", "NGUOIDUNG", "XETDUYET", "LENHGOI", "CANHBAO"} <= tables:
                raise ValueError("Tệp đã chọn không phải CSDL NVQS của ứng dụng.")
        for name in MIGRATIONS[version:]:
            path = Path(__file__).parent / "migrations" / name
            for sql in statements(path.read_text(encoding="utf-8")):
                db.execute(sql)
        db.execute(f"PRAGMA user_version={len(MIGRATIONS)}")
        db.commit()
    except Exception:
        db.rollback()
        raise
