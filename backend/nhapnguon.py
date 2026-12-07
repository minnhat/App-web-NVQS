"""Nhập bộ hồ sơ đăng ký từ một tệp Excel theo B05, B07, B07.1 và phần tự khai MB07."""
import hashlib
import io
import json
import re
import sqlite3
import uuid
from datetime import date, datetime
from zipfile import BadZipFile, ZipFile

from flask import flash, g, redirect, request, url_for
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from backend import core
from backend.kiemsoat import chon_dot, get_db, log, page

SOURCE_CODE = "NHAP_NGUON"
HEALTH_SOURCE = "TU_KHAI_SK"
MAX_ROWS = 500
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
CITIZEN = ("so_cccd", "ho_ten", "ngay_sinh", "gioi_tinh", "quoc_tich", "que_quan", "noi_thuong_tru",
           "ngay_cap", "noi_cap", "nghe_nghiep", "trinh_do_vh", "ma_thon")
BIOGRAPHY = ("so_cccd", "ngay_khai", "dan_toc", "ton_giao", "noi_o_hien_tai", "thanh_phan_gd",
             "nganh_dao_tao", "ngay_vao_dang", "ngay_vao_doan", "khen_thuong", "ky_luat",
             "noi_lam_viec", "qua_trinh_ban_than")
RELATIVES = ("ho_ten", "nam_sinh", "nghe_nghiep", "tinh_hinh")
FAMILY = (("cha", "Cha"), ("me", "Mẹ"), ("vo_chong", "Vợ/chồng"))
SELF_REPORT = {"tien_su_gd": "Tiền sử gia đình", "tien_su_bt": "Tiền sử bản thân",
               "ngay_khai": "Ngày khai tự khai", "cho_o_gia_dinh": "Chỗ ở hiện nay của gia đình",
               "cam_doan": "Cam đoan của người khai"}
SHEETS = {
    "Ho so": CITIZEN,
    "Ly lich": BIOGRAPHY + tuple(f"{key}_{col}" for key, _ in FAMILY for col in RELATIVES),
    "Tu khai suc khoe": ("so_cccd", *SELF_REPORT),
}


def cell_value(cell):
    if cell.data_type in ("f", "e"):
        raise ValueError("Tệp chỉ nhận dữ liệu đã điền, hãy chuyển ô công thức thành giá trị.")
    value = cell.value
    if isinstance(value, datetime):
        return value.date().isoformat()
    return str(value).strip() if value is not None else ""


def read_workbook(raw, sheets=None):
    bundle = sheets is None
    sheets = SHEETS if bundle else sheets
    # Giới hạn cả kích thước giải nén vì trình duyệt có thể gửi tệp nén rất nhỏ.
    try:
        with ZipFile(io.BytesIO(raw)) as archive:
            if sum(item.file_size for item in archive.infolist()) > 16 * 1024 * 1024:
                raise ValueError("Tệp Excel quá lớn, hãy tách nhỏ danh sách.")
        book = load_workbook(io.BytesIO(raw), read_only=True, keep_links=False)
    except (BadZipFile, InvalidFileException, KeyError, OSError, SyntaxError) as exc:
        raise ValueError("Chọn tệp .xlsx hợp lệ theo phần hướng dẫn ở màn hình nhập.") from exc
    tables = {}
    try:
        for title, headers in sheets.items():
            if title not in book.sheetnames:
                raise ValueError(f"Thiếu trang tính {title}.")
            sheet = book[title]
            if (sheet.max_column or 0) > len(headers) or (sheet.max_row or 0) > MAX_ROWS + 1:
                raise ValueError(f"{title} vượt số cột của mẫu hoặc có hơn {MAX_ROWS} dòng.")
            rows = sheet.iter_rows(max_col=len(headers))
            if tuple(cell_value(cell) for cell in next(rows, ())) != headers:
                raise ValueError(f"Tiêu đề trang tính {title} cần giữ đúng như mẫu.")
            entries = tables[title] = {}
            for number, row in enumerate(rows, 2):
                if number > MAX_ROWS + 1:
                    raise ValueError(f"{title} có hơn {MAX_ROWS} dòng.")
                values = dict(zip(headers, map(cell_value, row)))
                if not any(values.values()):
                    continue
                cccd = values["so_cccd"]
                if not re.fullmatch(r"[0-9]{12}", cccd):
                    raise ValueError(f"{title}, dòng {number}: CCCD phải đủ 12 chữ số. Dùng định dạng Text để giữ số 0 đầu.")
                if cccd in entries:
                    raise ValueError(f"{title}, dòng {number}: CCCD đã có ở một dòng khác.")
                entries[cccd] = (number, values)
    finally:
        book.close()
    ids = set(next(iter(tables.values())))
    if not ids and not bundle:
        raise ValueError("Trang tự khai sức khỏe cần ít nhất một dòng công dân.")
    if bundle and (not ids or any(set(entries) != ids for entries in tables.values())):
        raise ValueError("Ba trang tính phải có cùng danh sách CCCD, mỗi người một dòng trên mỗi trang.")
    return tables


def validate_row(title, number, values, required):
    for column in required:
        if not values[column]:
            raise ValueError(f"{title}, dòng {number}: thiếu {column}.")
    for column, value in values.items():
        if len(value) > 1000:
            raise ValueError(f"{title}, dòng {number}: {column} dài quá 1.000 ký tự.")
        if value and column.startswith("ngay_"):
            try:
                parsed = date.fromisoformat(value)
                if parsed.isoformat() != value or parsed > core.today():
                    raise ValueError()
            except ValueError as exc:
                raise ValueError(f"{title}, dòng {number}: {column} cần là ngày hợp lệ dạng YYYY-MM-DD.") from exc


def add_citizen(db, data):
    current = db.execute("SELECT ma_cd,ho_ten,ngay_sinh FROM CONGDAN WHERE so_cccd=?", (data["so_cccd"],)).fetchone()
    if current:
        if current["ho_ten"].casefold() != data["ho_ten"].casefold() or current["ngay_sinh"] != data["ngay_sinh"]:
            raise ValueError("CCCD đã có với họ tên hoặc ngày sinh khác. Hãy kiểm tra hồ sơ trước khi nhập lại.")
        return current["ma_cd"]
    cid = core.next_id(db, "CONGDAN", "ma_cd", "CD", 4)
    db.execute(
        "INSERT INTO CONGDAN (ma_cd,so_cccd,ho_ten,ngay_sinh,gioi_tinh,quoc_tich,que_quan,noi_thuong_tru,"
        "ngay_cap,noi_cap,nghe_nghiep,trinh_do_vh,ma_thon,tinh_trang) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,'TRONG_DIEN')",
        (cid, *(data[key] or None for key in CITIZEN)),
    )
    return cid


def add_biography(db, cid, data):
    if db.execute("SELECT 1 FROM LYLICH WHERE ma_cd=?", (cid,)).fetchone():
        return
    ident = core.next_id(db, "LYLICH", "ma_ll", "LL", 4)
    db.execute(
        "INSERT INTO LYLICH(ma_ll,ma_cd,ngay_khai,dan_toc,ton_giao,noi_o_hien_tai,thanh_phan_gd,"
        "nganh_dao_tao,ngay_vao_dang,ngay_vao_doan,khen_thuong,ky_luat,noi_lam_viec,qua_trinh_ban_than,ma_nd,ten_nd) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (ident, cid, *(data[key] or None for key in BIOGRAPHY if key != "so_cccd"), g.user["ma_nd"], g.user["ten_nd"]),
    )
    for index, (prefix, relationship) in enumerate(FAMILY, 1):
        name, year, job, details = (data[f"{prefix}_{key}"] or None for key in RELATIVES)
        if name:
            db.execute("INSERT INTO CT_LYLICH VALUES (?,?,?,?,?,?,?)",
                       (ident, index, name, relationship, year, job, details))


def save_workbook(db, dot, upload):
    if not upload or not upload.filename.lower().endswith(".xlsx"):
        raise ValueError("Chọn bộ hồ sơ Excel (.xlsx) đã điền theo mẫu.")
    raw = upload.read()
    tables = read_workbook(raw)
    digest = "nhap-nguon:" + dot + ":" + hashlib.sha256(raw).hexdigest()
    db.execute("BEGIN IMMEDIATE")
    old = db.execute("SELECT id FROM CHUNGTU WHERE khoa_gui=?", (digest,)).fetchone()
    if old:
        db.rollback()
        return old["id"], False
    now = core.now_str()
    ident = db.execute(
        "INSERT INTO CHUNGTU(ma_cn,so_van_ban,ngay_van_ban,ngay_nhan,co_quan,chuc_danh,nguoi_ky,ma_dot,"
        "phien_ban,khoa_gui,noi_dung,ten_tep,tep,ma_nd,tg_ghi) VALUES (?,?,?,?,?,?,?,?,1,?,?,?,?,?,?)",
        (SOURCE_CODE, "Bộ hồ sơ Excel", now[:10], now[:10], "Hồ sơ do công dân nộp", "Người khai",
         "Theo từng phiếu", dot, digest, "{}", upload.filename, raw, g.user["ma_nd"], now),
    ).lastrowid
    thon = {r[0] for r in db.execute("SELECT ma_thon FROM THON")}
    for cccd, (number, citizen) in tables["Ho so"].items():
        ll_number, bio = tables["Ly lich"][cccd]
        sk_number, health = tables["Tu khai suc khoe"][cccd]
        validate_row("Ho so", number, citizen, ("ho_ten","ngay_sinh","gioi_tinh","quoc_tich","noi_thuong_tru","ma_thon"))
        validate_row("Ly lich", ll_number, bio, ("ngay_khai", "dan_toc"))
        validate_row("Tu khai suc khoe", sk_number, health, ("ngay_khai", "tien_su_gd", "tien_su_bt"))
        citizen["gioi_tinh"] = {"nam": "Nam", "nu": "Nu", "nữ": "Nu"}.get(citizen["gioi_tinh"].casefold())
        if not citizen["gioi_tinh"] or citizen["ma_thon"] not in thon:
            raise ValueError(f"Ho so, dòng {number}: kiểm tra giới tính và mã thôn trong mẫu.")
        for prefix, _ in FAMILY:
            year = bio[f"{prefix}_nam_sinh"]
            if year and (not re.fullmatch(r"[0-9]{4}", year) or not 1900 <= int(year) <= core.today().year):
                raise ValueError(f"Ly lich, dòng {ll_number}: năm sinh thân nhân chưa hợp lệ.")
            if not bio[f"{prefix}_ho_ten"] and any(bio[f"{prefix}_{key}"] for key in RELATIVES[1:]):
                raise ValueError(f"Ly lich, dòng {ll_number}: thiếu họ tên thân nhân.")
        cid = add_citizen(db, citizen)
        add_biography(db, cid, bio)
        document = {
            "ho_so": citizen, "ly_lich": bio,
            "tu_khai": {label: health[column] for column, label in SELF_REPORT.items()},
        }
        db.execute("INSERT INTO CT_CHUNGTU VALUES (?,?,?)", (ident, cid, json.dumps(document, ensure_ascii=False)))
    log("Nhập hồ sơ", "CHUNGTU", {"id": ident, "ma_dot": dot, "so_cong_dan": len(tables["Ho so"])})
    db.commit()
    return ident, True


def self_report_records(db, dot):
    reports = {}
    for row in db.execute(
        "SELECT c.ma_cd,c.ban_chup,p.ho_ten,t.ten_thon,n.ten_nd,v.id,v.ngay_nhan "
        "FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) JOIN CONGDAN p USING(ma_cd) "
        "JOIN THON t USING(ma_thon) JOIN NGUOIDUNG n USING(ma_nd) "
        "WHERE v.ma_cn IN (?,?,'0103') AND v.ma_dot=? "
        "AND json_type(c.ban_chup,'$.tu_khai')='object' ORDER BY v.id", (SOURCE_CODE, HEALTH_SOURCE, dot),
    ):
        reports[row["ma_cd"]] = {**dict(row), "fields": json.loads(row["ban_chup"])["tu_khai"]}
    return reports


def latest_self_reports(db, dot):
    return {cid: row["fields"] for cid, row in self_report_records(db, dot).items()}


def save_health_reports(db, dot, upload, citizen_id, form):
    raw, filename = None, None
    title = "Tu khai suc khoe"
    if upload:
        if not upload.filename.lower().endswith(".xlsx"):
            raise ValueError("Chọn tệp Excel .xlsx.")
        raw, filename = upload.read(), upload.filename
        rows = read_workbook(raw, {title: SHEETS[title]})[title]
        key = "tu-khai:" + dot + ":" + hashlib.sha256(raw).hexdigest()
    else:
        values = {field: form.get(field, "").strip() for field in SELF_REPORT}
        try:
            token = uuid.UUID(form.get("khoa_gui", ""))
        except ValueError as exc:
            raise ValueError("Mở lại màn tiếp nhận phiếu tự khai rồi lưu lại.") from exc
        key = f"tu-khai:{dot}:{token}"
        rows = {citizen_id: (1, values)}
    db.execute("BEGIN IMMEDIATE")
    if db.execute("SELECT 1 FROM CHUNGTU WHERE khoa_gui=?", (key,)).fetchone():
        db.rollback()
        return False
    people = {}
    for identity, (number, data) in rows.items():
        validate_row(title, number, data, ("ngay_khai", "tien_su_gd", "tien_su_bt"))
        column = "so_cccd" if upload else "ma_cd"
        citizen = db.execute(f"SELECT ma_cd FROM CONGDAN WHERE {column}=?", (identity,)).fetchone()
        if not citizen:
            raise ValueError(f"Dòng {number}: chưa tìm thấy hồ sơ công dân. Hãy tiếp nhận hồ sơ đăng ký trước.")
        people[citizen["ma_cd"]] = {"tu_khai": {label: data[field] for field, label in SELF_REPORT.items()}}
    now = core.now_str()
    ident = db.execute(
        "INSERT INTO CHUNGTU(ma_cn,so_van_ban,ngay_van_ban,ngay_nhan,co_quan,chuc_danh,nguoi_ky,ma_dot,"
        "phien_ban,khoa_gui,noi_dung,ten_tep,tep,ma_nd,tg_ghi) VALUES (?,?,?,?,?,?,?,?,1,?,?,?,?,?,?)",
        (HEALTH_SOURCE, "Phiếu tự khai sức khỏe", now[:10], now[:10], "Hồ sơ do công dân nộp", "Người khai",
         "Theo từng phiếu", dot, key, "{}", filename, raw, g.user["ma_nd"], now),
    ).lastrowid
    db.executemany("INSERT INTO CT_CHUNGTU VALUES (?,?,?)",
                   [(ident, cid, json.dumps(data, ensure_ascii=False)) for cid, data in people.items()])
    log("Tiếp nhận", "CHUNGTU", {"id": ident, "ma_dot": dot, "so_cong_dan": len(people)})
    db.commit()
    return True


def screen():
    db = get_db()
    dot = chon_dot(db)
    if not dot:
        flash("Chưa có đợt tuyển quân.", "loi")
        return redirect(url_for("m01.f0101"))
    if request.method == "POST":
        try:
            ident, created = save_workbook(db, dot["ma_dot"], request.files.get("bo_ho_so"))
        except (ValueError, sqlite3.IntegrityError) as exc:
            db.rollback()
            flash(str(exc) if isinstance(exc, ValueError) else "Dữ liệu không hợp lệ. Toàn bộ tệp chưa được nhập.", "loi")
        else:
            flash("Đã nhập bộ hồ sơ." if created else "Tệp này đã được nhập trong đợt đã chọn.", "ok")
            return redirect(url_for("m01.xem_bo_ho_so", ident=ident))
    history = db.execute(
        "SELECT v.id,v.ten_tep,v.ngay_nhan,COUNT(c.ma_cd) AS total FROM CHUNGTU v "
        "JOIN CT_CHUNGTU c USING(id) WHERE v.ma_cn=? AND v.ma_dot=? GROUP BY v.id ORDER BY v.id DESC",
        (SOURCE_CODE, dot["ma_dot"]),
    ).fetchall()
    return page("m01/nhap_nguon.html", d=dot, code="0101", history=history, sheets=SHEETS,
                villages=db.execute("SELECT ma_thon,ten_thon FROM THON ORDER BY ma_thon").fetchall(),
                dots=db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall())

