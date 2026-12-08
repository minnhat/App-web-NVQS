"""Nâng cấp DB nền tại chỗ, giữ nguyên khóa, dữ liệu và lịch sử."""
import json
import sqlite3
from pathlib import Path


def ghi_bang_tu_chung_tu(db):
    """004: chép kết quả của chứng từ hiện hành sang bảng từ điển dữ liệu (B06, B07, B10 – B14).
    Chứng từ thiếu dữ liệu bắt buộc của bảng (vd đơn tạm hoãn chưa chọn trường hợp) giữ nguyên ở CHUNGTU."""
    from backend import ghibang

    rows = db.execute(
        "SELECT v.*,n.ten_nd FROM CHUNGTU v JOIN NGUOIDUNG n USING(ma_nd) "
        "WHERE v.ma_cn IN ('0102','0201','0202','0203','0204','0205','0301','0302','0303','0304','0305',"
        "'0401','0402','0403','0404') AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) "
        "ORDER BY v.ngay_van_ban,v.id").fetchall()
    for row in rows:
        data = json.loads(row["noi_dung"])
        ids = [r[0] for r in db.execute("SELECT ma_cd FROM CT_CHUNGTU WHERE id=? ORDER BY rowid", (row["id"],))]
        meta = {key: row[key] for key in ("so_van_ban", "ngay_van_ban", "ngay_nhan", "co_quan", "chuc_danh",
                                          "nguoi_ky")}
        db.execute("SAVEPOINT ghi_bang")
        try:
            if row["ma_cn"] == "0301":
                ghibang.prepare(db, "0301", data.get("Mẫu đơn"), data, None)
            ghibang.write(db, {"ma_nd": row["ma_nd"], "ten_nd": row["ten_nd"]}, row["ma_cn"], row["ma_dot"], ids,
                          meta, data)
        except (KeyError, ValueError, sqlite3.IntegrityError):
            db.execute("ROLLBACK TO ghi_bang")
        db.execute("RELEASE ghi_bang")


MIGRATIONS = (
    "001_chung_tu.sql",
    "002_ho_so_dot.sql",
    "003_ma_ba_cap.sql",
    ghi_bang_tu_chung_tu,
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
            if callable(name):
                name(db)
                continue
            path = Path(__file__).parent / "migrations" / name
            for sql in statements(path.read_text(encoding="utf-8")):
                db.execute(sql)
        db.execute(f"PRAGMA user_version={len(MIGRATIONS)}")
        db.commit()
    except Exception:
        db.rollback()
        raise
