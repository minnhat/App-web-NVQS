"""Tiếp nhận văn bản đã xác nhận. Một lần gửi lưu nguyên tử cả nguồn và thành viên."""
import csv
import io
import re
import json
import uuid
import sqlite3
from datetime import date

from flask import Blueprint, abort, flash, g, redirect, request, send_file, url_for
import core, rights
from backend import ghibang, lylich, nhapnguon, screening, thongke
from backend.bieumau import (BAN_THAN_DETAILS, BAN_THAN_FIELD, BAN_THAN_GUIDE, EXAM_PLACE, EXAM_TIME,
                             FORMS, POLITICAL_RESULT, SCREENING_RESULT, TEN_MAU, TRANSFERS, field_label)
from backend.kiemsoat import chon_dot, get_db, has, log, page, thay_doi

bp = Blueprint("chungtu", __name__, url_prefix="/chung-tu")
META = dict(so_van_ban="Số văn bản hoặc số tiếp nhận", ngay_van_ban="Ngày văn bản",
            ngay_nhan="Ngày nhận", co_quan="Cơ quan hoặc người cung cấp",
            chuc_danh="Chức danh hoặc tư cách người ký", nguoi_ky="Họ tên người ký")
OPTIONS = {"Nội dung quyết định":["Tạm hoãn","Miễn","Không chấp thuận","Hủy quyết định trước"],"Phân loại theo kết luận":[str(n) for n in range(1,7)],"Loại biến động":["Bổ sung","Chuyển đi","Chuyển đến","Tạm vắng"],"Tình trạng sau rà soát":["Giữ nguyên","Đưa khỏi danh sách theo quyết định"],
           "Mẫu đơn": ["MB05", "MB06"], "Kết quả đã xác nhận": ["Đủ điều kiện", "Không đủ điều kiện"],
           # B13.de_nghi_hd, B12.kq_phuc_tra: giá trị theo từ điển dữ liệu
           "Đề nghị đã xác nhận": list(ghibang.PROPOSAL), "Kết luận phúc tra": list(ghibang.RECHECK),
           "Tình trạng xác nhận": ["Đã giao nhận", "Đã thông báo", "Tiếp tục phục vụ", "Gia hạn", "Xuất ngũ", "Trả về"]}


REQUIRED_FIELDS = {"0102":["Thời gian có mặt","Địa điểm"],"0201":["Thời gian có mặt","Địa điểm"],
                               "0203":["Thời gian có mặt","Địa điểm"],"0402":["Thời gian có mặt","Địa điểm"],
                               "0404":["Số lệnh liên quan","Thời gian có mặt","Địa điểm","Căn cứ"],"0204":["Phân loại theo kết luận"],
                               "0202":[SCREENING_RESULT],"0205":["Kết luận phúc tra"],"0302":["Đề nghị đã xác nhận"],
                               "0303":["Nội dung quyết định","Ngày hiệu lực"],"0304":["Nội dung xác nhận"],
                               "0305":["Nội dung biên bản"],"0301":["Kính gửi","Lý do hoặc nguyện vọng"]}
UI_OPTIONS = {
    "Giới tính": ["Nam", "Nữ"],
    "Nhóm máu ABO": ["A", "B", "AB", "O"],
    "Tình trạng hồ sơ": ["Đã tiếp nhận", "Cần bổ sung"],
    "Tình trạng tiếp nhận": ["Đã tiếp nhận", "Cần bổ sung"],
    POLITICAL_RESULT: ["Đạt", "Không đạt"],
    SCREENING_RESULT: list(screening.RESULT_LABELS.values()),
}
OPTIONS.update(UI_OPTIONS)
HISTORY_RESULT = {
    "0104": "Loại biến động",
    "0105": "Tình trạng sau rà soát",
    "0202": SCREENING_RESULT,
    "0204": "Phân loại theo kết luận",
    "0205": "Kết luận phúc tra",
    "0301": "Tình trạng tiếp nhận",
    "0302": "Đề nghị đã xác nhận",
    "0303": "Nội dung quyết định",
    "0304": POLITICAL_RESULT,
    "0305": "Kết quả đã xác nhận",
    "0403": "Tình trạng xác nhận",
}
REVIEW_SECTIONS = {
    "0302": ("ly-lich", "don", "xet-duyet"),
    "0304": ("ly-lich",),
    "0305": ("ly-lich", "suc-khoe", "don", "xet-duyet"),
    "0202": ("suc-khoe",),
    "0204": ("suc-khoe",),
    "0205": ("suc-khoe",),
}
BATCH_CODES = {"0101", "0105", "0401"}
# KS09 (Bảng 4.5; kiem_15 ở f0201, f0203, f0402, f0404): giấy triệu tập, lệnh gọi giao trước ít nhất 15 ngày
GIAO_TRUOC_15 = {"0102", "0201", "0203", "0402", "0404"}
ORDER_CODES = ("0402", "0404")
# Chương 11: nhật ký không ghi bệnh sử, lý lịch, lý do riêng tư; chỉ ghi kết luận và thông tin văn bản nguồn
SENSITIVE_CODES = {"0103", "0202", "0204", "0205", "0301", "0304"}
AUDIT_MAX = 480
SUMMONS_TYPES = {"0102": "DANG_KY", "0201": "SO_TUYEN", "0203": "KHAM_SK"}
LEGACY_SUMMONS_KEY = "_giay_trieu_tap_luu_san"
CITIZEN_FIELDS = {"Họ tên khai sinh": "ho_ten", "Giới tính": "gioi_tinh",
                  "Quê quán": "que_quan", "Quốc tịch": "quoc_tich",
                  "Trình độ văn hóa": "trinh_do_vh", "Nghề nghiệp": "nghe_nghiep"}
BIOGRAPHY_FIELDS = {
    "Dân tộc":"dan_toc", "Tôn giáo":"ton_giao", "Nơi ở hiện nay":"noi_o_hien_tai",
    "Thành phần gia đình":"thanh_phan_gd", "Ngành nghề đào tạo":"nganh_dao_tao",
    "Ngày vào Đảng":"ngay_vao_dang", "Ngày vào Đoàn":"ngay_vao_doan",
    "Khen thưởng":"khen_thuong", "Kỷ luật":"ky_luat", "Nơi làm việc hoặc học tập":"noi_lam_viec",
    BAN_THAN_FIELD: "qua_trinh_ban_than",
}
# Những trường này đã làm phát sinh biến động hoặc trạng thái hồ sơ. Thay đổi
# nghiệp vụ phải có chứng từ mới để giữ nguyên diễn biến đã ghi nhận.
EFFECT_FIELDS = {
    "0104": ("Loại biến động", "Nội dung thay đổi", "Nơi đi hoặc đến"),
    "0105": ("Tình trạng sau rà soát", "Quyết định liên quan"),
    "0303": ("Nội dung quyết định", "Ngày hiệu lực"),
}
FILE_LABELS = {
    "0101": "Tệp kế hoạch đăng ký",
    "0102": "Bản quyết định gọi đăng ký",
    "0103": "Bản phiếu lý lịch đã ký",
    "0104": "Giấy xác nhận hoặc khai báo biến động",
    "0105": "Văn bản yêu cầu hoặc quyết định rà soát",
    "0201": "Bản quyết định gọi sơ tuyển",
    "0202": "Phiếu tự khai hoặc kết luận sơ tuyển đã ký",
    "0203": "Bản quyết định gọi khám",
    "0204": "Phiếu kết luận khám đã ký",
    "0205": "Phiếu phúc tra của đơn vị",
    "0301": "Đơn hoặc giấy tờ chứng minh",
    "0302": "Văn bản đề nghị của Hội đồng",
    "0303": "Quyết định của cấp tỉnh",
    "0304": "Văn bản xác nhận lý lịch",
    "0305": "Biên bản xét duyệt đã ký",
    "0401": "Bản danh sách phê duyệt",
    "0402": "Bản quyết định gọi nhập ngũ",
    "0403": "Biên bản hoặc văn bản xác nhận của đơn vị",
    "0404": "Bản lệnh bổ sung",
}


CALL_KINDS = {"chính thức": "CHINH_THUC", "dự phòng": "DU_PHONG", "chinh_thuc": "CHINH_THUC", "du_phong": "DU_PHONG"}


def read_roster(upload, with_kind=False):
    """Đọc cột mã hồ sơ, giữ nguyên thứ tự tệp. Danh sách phê duyệt (04.04.01) có thể thêm cột dien_goi
    ghi "Chính thức" hoặc "Dự phòng" theo văn bản; trả về (mã, {mã: diện gọi})."""
    kinds = {}
    try:
        lines = io.StringIO(upload.read().decode("utf-8-sig"), newline="")
        rows = csv.reader(lines, strict=True)
        header = [cell.strip() for cell in next(rows, [])]
        if header not in (["ma_cd"], ["ma_cd", "dien_goi"]) or (len(header) == 2 and not with_kind):
            raise ValueError("CSV cần cột tiêu đề ma_cd" + (" (thêm cột dien_goi nếu có)." if with_kind else "."))
        ids = []
        for row in rows:
            if not row or not any(v.strip() for v in row):
                continue
            if len(row) != len(header) or not re.fullmatch(r"CD[0-9]+", row[0].strip()):
                raise ValueError(f"Mã hồ sơ không hợp lệ ở dòng {rows.line_num} của CSV.")
            ids.append(row[0].strip())
            if len(header) == 2:
                kind = CALL_KINDS.get(row[1].strip().casefold())
                if not kind:
                    raise ValueError(f"Diện gọi ở dòng {rows.line_num} của CSV cần là Chính thức hoặc Dự phòng.")
                kinds[row[0].strip()] = kind
    except (UnicodeError, csv.Error) as exc:
        raise ValueError("Hãy lưu danh sách bằng định dạng CSV UTF-8.") from exc
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("CSV cần có danh sách mã hồ sơ và mỗi mã xuất hiện một lần.")
    return (ids, kinds) if with_kind else ids


def call_kinds(dot, ids, from_csv, reserve):
    """KS09, Bảng 5.4 (04.01): diện chính thức, dự phòng theo văn bản phê duyệt; số chính thức không vượt chỉ tiêu."""
    if from_csv and reserve:
        raise ValueError("Diện gọi đã ghi trong CSV; không chọn thêm diện dự phòng trên biểu mẫu.")
    if not set(reserve) <= set(ids):
        raise ValueError("Người thuộc diện dự phòng phải có trong danh sách phê duyệt.")
    kinds = from_csv or {cid: "DU_PHONG" if cid in reserve else "CHINH_THUC" for cid in ids}
    official = sum(kind == "CHINH_THUC" for kind in kinds.values())
    if official > dot["chi_tieu"]:
        raise ValueError(f"Số công dân chính thức ({official}) vượt chỉ tiêu ({dot['chi_tieu']}) của đợt. "
                         "Đánh dấu diện dự phòng theo văn bản phê duyệt.")
    return kinds


def check_reserve_replacement(db, dot, cid):
    """Bảng 5.4 (04.04): lệnh bổ sung lập cho công dân diện dự phòng trong danh sách đã phê duyệt."""
    from backend.m03 import approved_candidates

    if cid not in {row["ma_cd"] for row in approved_candidates(db, dot) if row["dien_goi"] == "DU_PHONG"}:
        raise ValueError("Lệnh bổ sung chỉ lập cho công dân thuộc diện dự phòng trong danh sách đã phê duyệt.")


def field_groups(code, fields):
    if code == "0103":
        family = fields.index("Cha: họ tên, năm sinh, nghề nghiệp, còn sống hoặc đã mất")
        personal = fields.index(BAN_THAN_FIELD)
        review = fields.index("IV. Nhận xét và đề nghị của chính quyền cấp xã")
        return [
            ("Đăng ký và giấy chứng nhận", fields[:7] + ["Dân tộc"], True),
            ("Sơ yếu lý lịch", [f for f in fields[7:family] if f != "Dân tộc"], False),
            ("Thân nhân", fields[family:personal], False),
            ("Bản thân công dân", fields[personal:review], True),
            ("Nhận xét, xác nhận và kết luận", fields[review:], False),
        ]
    if code == "0204":
        return [
            ("Kết luận trên phiếu sức khỏe", fields[-3:], True),
            ("Xét nghiệm cận lâm sàng", fields[:11], False),
            ("Khám lâm sàng", fields[11:-3], False),
        ]
    if code == "0202":
        confirmation = fields.index("Xác nhận lý lịch của địa phương")
        conclusion = fields.index("Kết luận sơ tuyển")
        return [
            ("Kết luận sơ tuyển", fields[conclusion:], True),
            ("Xác nhận trên phiếu", fields[confirmation:confirmation + 2], True),
            ("Thông tin tự khai sức khỏe", fields[:confirmation] + fields[confirmation + 2:conclusion], False),
        ]
    return [("Thông tin tiếp nhận", fields, True)]


def edit_url(code, ident, dot, mode=None):
    endpoint = rights.BY_MA[rights.cn_chung_tu(code, mode)].endpoint
    return url_for(endpoint, dot=dot, sua=ident, mau=mode)


def correction_source(db, code, dot, ident):
    return db.execute(
        "SELECT v.id,v.phien_ban,v.noi_dung,v.ten_tep,"
        "v.tep IS NOT NULL AS has_file, v.so_van_ban,v.ngay_van_ban,v.ngay_nhan,v.co_quan,v.chuc_danh,v.nguoi_ky,"
        "EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) AS superseded "
        "FROM CHUNGTU v WHERE v.id=? AND v.ma_cn=? AND v.ma_dot=?",
        (ident, code, dot),
    ).fetchone()


def receipt_members(db, ident):
    return [row[0] for row in db.execute("SELECT ma_cd FROM CT_CHUNGTU WHERE id=? ORDER BY rowid", (ident,))]


def linked_summons(db, code, number):
    return db.execute(
        "SELECT v.id FROM CHUNGTU v WHERE v.ma_cn=? AND json_extract(v.noi_dung,?)=? "
        "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id)",
        (code, "$." + LEGACY_SUMMONS_KEY, number),
    ).fetchone()


@bp.get("/doi-chieu/<code>")
def doi_chieu(code):
    if code not in REVIEW_SECTIONS:
        abort(404)
    if not has("QHS") or not has(rights.cn_chung_tu(code)):
        abort(403)
    from backend import hoso

    db = get_db()
    dot = chon_dot(db)
    person = db.execute("SELECT ma_cd, ho_ten FROM CONGDAN WHERE ma_cd=?", (request.args.get("ma_cd"),)).fetchone()
    if not person or not dot:
        abort(404)
    sections, _, _ = hoso.details(db, person, g.user["ma_nhom"])
    shown = []
    for key in REVIEW_SECTIONS[code]:
        section = next(section for section in sections if section["key"] == key)
        entries = [entry for entry in section["entries"]
                   if not entry.get("superseded") and not entry.get("certificate")
                   and (key == "ly-lich" or entry.get("ma_dot") in (None, dot["ma_dot"]))]
        shown.append({**section, "entries": entries})
    return page("_doi_chieu_ho_so.html", sections=shown, person=person)


def save_registration_biography(db, cid, data, biography, declaration_date=""):
    # Chỉ chép các mục công dân tự khai. Giữ nguyên thông tin xác minh của Hội đồng.
    values = {column: data[field] or None for field, column in BIOGRAPHY_FIELDS.items()}
    if declaration_date:
        day = date.fromisoformat(declaration_date)
        if day > core.today():
            raise ValueError("Ngày khai lý lịch phải từ hôm nay trở về trước.")
        values["ngay_khai"] = day.isoformat()
    if biography:
        db.execute("UPDATE LYLICH SET " + ",".join(f"{column}=?" for column in values) + " WHERE ma_cd=?",
                   (*values.values(), cid))
        return biography["ma_ll"]
    try:
        day = values.pop("ngay_khai", None) or date.fromisoformat(
            data["Ngày khai và chữ ký công dân"].split(maxsplit=1)[0]
        ).isoformat()
    except (IndexError, ValueError):
        return
    ident = core.next_id(db, "LYLICH", "ma_ll", "LL", 4)
    db.execute("INSERT INTO LYLICH(ma_ll,ma_cd,ngay_khai," + ",".join(values) + ",ma_nd,ten_nd) "
               "VALUES (" + ",".join("?" for _ in range(len(values) + 5)) + ")",
               (ident, cid, day, *values.values(), g.user["ma_nd"], g.user["ten_nd"]))
    return ident


def registration_health(db, dot, cid, registration):
    fields = nhapnguon.health_form_values(request.form, "sk_")
    existing = nhapnguon.latest_self_reports(db, dot).get(cid)
    photo = nhapnguon.read_health_photo(request.files.get("sk_anh_4x6"))
    if not any(fields.values()) and existing:
        declared = existing
    else:
        profile = nhapnguon.health_profiles(db)[cid]
        for key, label in (("dan_toc", "Dân tộc"), ("nghe_nghiep", "Nghề nghiệp")):
            profile[key] = registration[label] or profile[key]
        declared = nhapnguon.health_snapshot(fields, profile)
    if declared == existing and not photo:
        return None
    return {"tu_khai": declared, **({"anh_4x6": photo} if photo else {})}


def check_review_criteria(db, dot, cid):
    """Kiểm tra hồ sơ số đã luân chuyển trước khi ghi kết quả đủ điều kiện."""
    from backend import hoso

    person = db.execute("SELECT * FROM CONGDAN WHERE ma_cd=?", (cid,)).fetchone()
    if person is None:
        raise ValueError("Không tìm thấy công dân.")
    health = hoso.roster_results(db, [person], dot, "N2")[cid]
    checks = [
        (db.execute("SELECT 1 FROM GIAYCHUNGNHAN WHERE ma_cd=?", (cid,)).fetchone(), "chưa đăng ký"),
        (person["gioi_tinh"] == "Nam" and core.trong_do_tuoi_goi(person["ngay_sinh"], person["trinh_do_vh"],
                                                               dot["ngay_giao_quan"]), "chưa đối chiếu tuổi gọi"),
        (person["tinh_trang"] not in screening.BLOCKED_STATES and health.get("quyet_dinh") not in ("TAM_HOAN", "MIEN"),
         "đang thuộc diện chưa thể gọi"),
        (health.get("suc_khoe") in ("1", "2", "3"), "thiếu kết quả khám đạt yêu cầu"),
        (health.get("chinh_tri") == "DAT", "thiếu kết luận chính trị đạt"),
        (person["trinh_do_vh"], "chưa ghi trình độ văn hóa"),
    ]
    missing = [message for ok, message in checks if not ok]
    if missing:
        raise ValueError("Chưa thể xác nhận đủ điều kiện: " + ", ".join(missing) + ".")


def check_delivery_time(code, meta, data):
    """KS09: thời gian có mặt cách ngày văn bản ít nhất 15 ngày."""
    arrival = core.parse_datetime(data["Thời gian có mặt"])
    issued = date.fromisoformat(meta["ngay_van_ban"])
    if not arrival or (arrival.date() - issued).days < core.SO_NGAY_GIAO_TRUOC:
        what = "Ngày khám" if code == "0203" else "Thời gian có mặt"
        raise ValueError(f"Kiểm tra thời gian có mặt. {what} phải cách ngày văn bản ít nhất "
                         f"{core.SO_NGAY_GIAO_TRUOC} ngày (giấy triệu tập, lệnh gọi giao trước 15 ngày).")


def check_duplicate_document(db, code, dot, cid):
    """KS09: không lập trùng giấy triệu tập, lệnh gọi cho cùng công dân trong đợt; sửa thì lập phiên bản mới."""
    codes = ORDER_CODES if code in ORDER_CODES else (code,)
    marks = ",".join("?" for _ in codes)
    found = db.execute(
        f"SELECT 1 FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) WHERE v.ma_cn IN ({marks}) AND v.ma_dot=? "
        "AND c.ma_cd=? AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id)",
        (*codes, dot, cid)).fetchone()
    if not found and code in SUMMONS_TYPES:
        found = db.execute("SELECT 1 FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay=? AND (ma_dot=? OR ma_dot IS NULL)",
                           (cid, SUMMONS_TYPES[code], dot)).fetchone()
    if not found and code in ORDER_CODES:
        found = db.execute("SELECT 1 FROM LENHGOI WHERE ma_cd=? AND ma_dot=?", (cid, dot)).fetchone()
    if found:
        what = "lệnh gọi nhập ngũ" if code in ORDER_CODES else "giấy triệu tập loại này"
        raise ValueError(f"Công dân đã có {what} trong đợt. Mở văn bản đã lưu để cập nhật phiên bản, không lập trùng.")


def check_supplementary_order(db, dot, number, prev_id, prev_number=None):
    """KS10: lệnh bổ sung tham chiếu lệnh gốc đã lưu trong đợt; mỗi lệnh gốc chỉ có một lệnh bổ sung hiện hành."""
    original = db.execute(
        "SELECT 1 FROM CHUNGTU v WHERE v.ma_cn IN ('0402','0404') AND v.ma_dot=? AND v.so_van_ban=? "
        "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) "
        "UNION SELECT 1 FROM LENHGOI WHERE ma_dot=? AND so_lenh=?", (dot, number, dot, number)).fetchone()
    if not original:
        raise ValueError("Số lệnh liên quan không khớp lệnh gọi nào đã lưu trong đợt.")
    returned = db.execute("SELECT 1 FROM LENHGOI WHERE ma_dot=? AND so_lenh=? AND kq_giao_nhan='TRA_VE'",
                          (dot, number)).fetchone()
    if not returned:
        raise ValueError("Lệnh gốc chưa có kết quả bị trả về sau phúc tra (cập nhật kết quả giao nhận quân), "
                         "chưa lưu lệnh bổ sung thay người.")
    used = db.execute(
        "SELECT 1 FROM CHUNGTU v WHERE v.ma_cn='0404' AND v.ma_dot=? AND json_extract(v.noi_dung,'$.\"Số lệnh liên quan\"')=? "
        "AND v.id IS NOT ? AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) "
        "UNION SELECT 1 FROM LENHGOI WHERE ma_dot=? AND so_lenh_thay=? AND so_lenh IS NOT ?",
        (dot, number, prev_id, dot, number, prev_number)).fetchone()
    if used:
        raise ValueError("Lệnh gốc này đã có lệnh bổ sung. Mở lệnh bổ sung đã lưu để cập nhật phiên bản.")


def audit_payload(db, code, ident, dot, version, prev, meta, data, ids, status_before):
    """KS04: giá trị trước, sau của văn bản nguồn và tình trạng công dân; che nội dung riêng tư (chương 11)."""
    result_field = HISTORY_RESULT.get(code)
    hidden = {k for k in data if k != result_field} if code in SENSITIVE_CODES else set()
    before_meta = {k: prev[k] for k in META} if prev else None
    before_data = json.loads(prev["noi_dung"]) if prev else None
    if not prev:
        # Văn bản mới: nội dung đầy đủ đã lưu nguyên trạng ở CHUNGTU; nhật ký giữ số, ngày, người ký và kết luận
        meta = {k: meta[k] for k in ("so_van_ban", "ngay_van_ban", "nguoi_ky")}
        data = {result_field: data[result_field]} if result_field in data else {}
    status = {}
    for cid, old in status_before.items():
        new = db.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (cid,)).fetchone()[0]
        if new != old:
            status[cid] = {"truoc": old, "sau": new}
    payload = {"id": ident, "ma_dot": dot, "phien_ban": version, "truoc_id": prev["id"] if prev else None,
               "ma_cd": ids[0] if len(ids) == 1 else None, "so_cong_dan": len(ids) if len(ids) > 1 else None,
               "tinh_trang": status}
    if prev:
        payload["thay_doi"] = {**thay_doi(before_meta, meta), **thay_doi(before_data, data, hidden)}
    else:
        payload["sau"] = {**meta, **data}
    if len(json.dumps(payload, ensure_ascii=False, default=str)) > AUDIT_MAX:
        # B20.noidung tối đa 500 ký tự: giữ tên trường thay đổi, giá trị chi tiết tra ở phiên bản trước, sau
        key = "thay_doi" if prev else "sau"
        payload[key] = sorted(payload[key])
    return payload


def handover_source(db, cid):
    return db.execute(
        "SELECT n.ten_nd,v.nguoi_ky,v.so_van_ban AS number,json_extract(v.noi_dung,'$.Ngày sự kiện') AS day, "
        "json_extract(v.noi_dung,'$.Đơn vị nhận') AS unit FROM CHUNGTU v "
        "JOIN CT_CHUNGTU c USING(id) JOIN NGUOIDUNG n USING(ma_nd) "
        "WHERE c.ma_cd=? AND v.ma_cn='0403' AND json_extract(v.noi_dung,'$._lenh_da_doi_chieu')=1 "
        "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) ORDER BY day DESC,v.id DESC LIMIT 1",
        (cid,),
    ).fetchone()


def linked_order(db, dot, cid, number):
    return db.execute(
        "SELECT v.so_van_ban FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) "
        "WHERE v.ma_cn IN ('0402','0404') AND v.ma_dot=? AND c.ma_cd=? AND v.so_van_ban=? "
        "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) "
        "UNION SELECT so_lenh FROM LENHGOI WHERE ma_dot=? AND ma_cd=? AND so_lenh=?",
        (dot, cid, number, dot, cid, number),
    ).fetchone()


def receive(code, mau=None):
    """Tiếp nhận chứng từ loại code; mau cố định loại đơn 0301 (MB06 ở 01.03.01, MB05 ở 03.03.01)."""
    db = get_db()
    dot = chon_dot(db)
    if dot is None:
        flash("Chưa có đợt tuyển quân.", "loi")
        return redirect(url_for("trang_chu"))
    fields = FORMS[code][1].split("|")
    edit_id = request.form.get("truoc_id") if request.method == "POST" else request.args.get("sua")
    legacy_number = request.form.get("giay_goc") if request.method == "POST" else request.args.get("giay_goc")
    legacy_summons = None
    if legacy_number:
        legacy_summons = db.execute(
            "SELECT * FROM GIAYTRIEUTAP WHERE so_giay=? AND loai_giay=? AND (ma_dot=? OR ma_dot IS NULL)",
            (legacy_number, SUMMONS_TYPES.get(code), dot["ma_dot"]),
        ).fetchone()
        if not legacy_summons or edit_id:
            abort(404)
        if request.method == "GET" and (linked := linked_summons(db, code, legacy_number)):
            return redirect(url_for("chungtu.detail", ident=linked["id"]))
    editing = correction_source(db, code, dot["ma_dot"], edit_id) if edit_id else None
    if request.method == "GET" and edit_id and not editing:
        abort(404)
    if request.method == "GET" and editing and editing["superseded"]:
        flash("Chứng từ này đã có bản cập nhật. Hãy mở phiên bản hiện tại để sửa.", "loi")
        return redirect(url_for(request.endpoint, dot=dot["ma_dot"]))
    prior_data = json.loads(editing["noi_dung"]) if editing else {}
    mode = mau if code == "0301" else None
    if code == "0301" and (mode not in OPTIONS["Mẫu đơn"] or (editing and prior_data.get("Mẫu đơn") != mode)):
        abort(404)   # mỗi loại đơn chỉ mở, sửa trong chức năng của nó
    if request.method == "POST":
        try:
            db.execute("BEGIN IMMEDIATE")
            try:
                key = str(uuid.UUID(request.form.get("khoa_gui", "")))
            except ValueError:
                raise ValueError("Mở lại biểu mẫu để lấy mã giao dịch hợp lệ.") from None
            existing = db.execute("SELECT id FROM CHUNGTU WHERE khoa_gui=? AND ma_cn=? AND ma_nd=?",
                                  (key, code, g.user["ma_nd"])).fetchone()
            if existing:
                db.rollback()
                return redirect(url_for("chungtu.detail", ident=existing[0]))
            prev = correction_source(db, code, dot["ma_dot"], edit_id) if edit_id else None
            if edit_id and (not prev or prev["superseded"]):
                raise ValueError("Chỉ được cập nhật phiên bản hiện tại trong cùng chức năng và đợt.")
            old_members = receipt_members(db, prev["id"]) if prev else []
            meta = {k: request.form.get(k, "").strip() for k in META}
            data = {k: request.form.get(k, "").strip() for k in fields}
            if code == "0301":
                data["Mẫu đơn"] = mode   # loại đơn theo chức năng được cấp quyền, không theo trường ẩn của form
            fresh_intake = code == "0103" and not prev and request.form.get("tiep_nhan_day_du") == "1"
            if fresh_intake:
                registered_on = data["Ngày đăng ký"] or core.today().isoformat()
                if date.fromisoformat(registered_on) > core.today():
                    raise ValueError("Ngày đăng ký phải từ hôm nay trở về trước.")
                meta = dict(so_van_ban=data["Số giấy chứng nhận"], ngay_van_ban=registered_on, ngay_nhan=registered_on,
                            co_quan=data["Cơ quan cấp"], chuc_danh="Chủ tịch UBND cấp xã", nguoi_ky=data["Người ký chứng nhận"])
            if code == "0202":
                verdict = screening.result_code(data[SCREENING_RESULT] or data.get("Kết luận sơ tuyển"))
                if not verdict:
                    raise ValueError("Chọn kết quả sơ tuyển trên phiếu đã được y tế xác nhận.")
                data[SCREENING_RESULT] = screening.RESULT_LABELS[verdict]
                if data[EXAM_TIME] or data[EXAM_PLACE]:
                    if verdict != "DAT" or not core.parse_datetime(data[EXAM_TIME]) or not data[EXAM_PLACE]:
                        raise ValueError("Chỉ lập lịch khám cho người đạt sơ tuyển, có đủ thời gian và địa điểm.")
            if code == "0401" and not data["Kỳ nghiệp vụ"]:
                data["Kỳ nghiệp vụ"] = str(dot["nam_tuyen_quan"])
            if not all(meta.values()) or (code not in ("0202", "0204") and not data[fields[0]]):
                raise ValueError("Thiếu thông tin nguồn hoặc nội dung chính.")
            if date.fromisoformat(meta["ngay_nhan"]) < date.fromisoformat(meta["ngay_van_ban"]):
                raise ValueError("Ngày nhận trước ngày văn bản.")
            for field in data.keys() & OPTIONS.keys():
                if field not in UI_OPTIONS and data[field] not in OPTIONS[field]:
                    raise ValueError("Giá trị chưa hợp lệ.")
            if code == "0304" and data[POLITICAL_RESULT] and data[POLITICAL_RESULT] not in OPTIONS[POLITICAL_RESULT]:
                raise ValueError("Kết luận tiêu chuẩn chính trị chưa hợp lệ.")
            for field in REQUIRED_FIELDS.get(code,()):
                if not data[field]:
                    raise ValueError("Thiếu " + field)
            keep_file = bool(prev and prev["has_file"])
            if code=="0301" and data["Mẫu đơn"]=="MB05" and not data["Tài liệu kèm theo"] and not request.files.get("tep") and not keep_file:
                raise ValueError("Đơn tạm hoãn thiếu giấy tờ kèm theo.")
            if code=="0303":
                date.fromisoformat(data["Ngày hiệu lực"])
            if code == "0403":
                date.fromisoformat(data["Ngày sự kiện"])
                if data.get("Dự kiến xuất ngũ theo văn bản"):
                    date.fromisoformat(data["Dự kiến xuất ngũ theo văn bản"])
            ids = request.form.getlist("ma_cd")
            roster = request.files.get("ds_csv") if code in BATCH_CODES else None
            file = request.files.get("tep")
            if legacy_summons:
                if linked := linked_summons(db, code, legacy_number):
                    db.rollback()
                    return redirect(url_for("chungtu.detail", ident=linked["id"]))
                if ids != [legacy_summons["ma_cd"]]:
                    raise ValueError("Văn bản nguồn phải thuộc công dân trên giấy triệu tập lưu sẵn.")
                if not file:
                    raise ValueError("Cần đính kèm văn bản nguồn đã đối chiếu.")
                data[LEGACY_SUMMONS_KEY] = legacy_number
            roster_is_original = code == "0401" and file and file.filename.lower().endswith(".csv")
            if roster_is_original and not roster:
                roster = file
            csv_kinds = {}
            if roster:
                csv_ids, csv_kinds = read_roster(roster, with_kind=True) if code == "0401" else (read_roster(roster), {})
                if ids and set(ids) != set(csv_ids):
                    raise ValueError("Danh sách đã chọn và danh sách trong CSV khác nhau.")
                ids = csv_ids
            order = request.form.get("thu_tu", "").strip()
            if code in ("0101","0401","0105") and order:
                ordered = re.split(r"[\s,;]+",order)
                if set(ordered)!=set(ids):
                    raise ValueError("Thứ tự phải chứa đúng các mã công dân đã chọn.")
                ids = ordered
            if not ids or len(ids) != len(set(ids)) or (code not in ("0101","0401","0105") and len(ids)!=1):
                raise ValueError("Kiểm tra danh sách công dân trên văn bản.")
            if code == "0401":
                data["_dien_goi"] = call_kinds(dot, ids, csv_kinds, request.form.getlist("du_phong"))
            digital_members = (set(ids) & nhapnguon.latest_self_reports(db, dot["ma_dot"]).keys()
                               if code == "0403" else set())
            if code == "0203" and not (prev or legacy_summons):
                if ids[0] not in screening.eligible_for_exam(db, dot["ma_dot"]):
                    raise ValueError("Chỉ lưu giấy gọi khám cho công dân đạt sơ tuyển trong đợt và đủ điều kiện gọi.")
            if code in GIAO_TRUOC_15 and not legacy_summons:
                check_delivery_time(code, meta, data)
            if code in GIAO_TRUOC_15 and not (prev or legacy_summons):
                check_duplicate_document(db, code, dot["ma_dot"], ids[0])
            if code == "0404":
                check_supplementary_order(db, dot["ma_dot"], data["Số lệnh liên quan"], prev["id"] if prev else None,
                                          prev["so_van_ban"] if prev else None)
                if not prev:
                    check_reserve_replacement(db, dot["ma_dot"], ids[0])
            # Bảng 4.6: điều kiện áp dụng cho mọi hồ sơ, kể cả hồ sơ có từ trước khi có phiếu tự khai điện tử
            if code == "0305" and data["Kết quả đã xác nhận"] == "Đủ điều kiện":
                check_review_criteria(db, dot, ids[0])
            if code == "0204" and not prev:
                if ids[0] not in screening.called_for_exam(db, dot["ma_dot"]):
                    raise ValueError("Hồ sơ chưa có giấy gọi khám đã ban hành trong đợt này.")
            discrepancy = None
            if code == "0401":
                # Bảng 4.6 bước 6: danh sách cấp tỉnh phê duyệt là văn bản gốc; lệch với kết quả Hội đồng thì báo
                # sai lệch để cán bộ đối chiếu, không tự bỏ người khỏi danh sách
                from backend.m05 import bao_cao_mb08
                reviewed = {row["ma_cd"] for row in bao_cao_mb08(db, dot)["ds"]}
                if missing := [cid for cid in ids if cid not in reviewed]:
                    discrepancy = len(missing)
            if code == "0402" and not prev:
                from backend.m03 import approved_candidates
                approved = {row["ma_cd"]: row["dien_goi"] for row in approved_candidates(db, dot["ma_dot"])}
                if ids[0] not in approved:
                    raise ValueError("Hồ sơ chưa có trong danh sách đã phê duyệt của đợt.")
                if approved[ids[0]] != "CHINH_THUC":   # Bảng 5.4 (04.02): lệnh gọi cho diện chính thức
                    raise ValueError("Lệnh gọi chỉ lập cho công dân thuộc diện chính thức trong danh sách đã phê duyệt.")
            delivery_link = None
            if code == "0403":
                delivery_link = linked_order(db, dot["ma_dot"], ids[0], data["Số lệnh liên quan"])
                if (digital_members or data["Tình trạng xác nhận"] == "Đã thông báo" or request.args.get("so_lenh")) and not delivery_link:
                    raise ValueError("Chọn lệnh đã ký của công dân trong đúng đợt trước khi ghi kết quả.")
                forecast = core.parse_date(data.get("Dự kiến xuất ngũ theo văn bản"))
                if data["Tình trạng xác nhận"] == "Đã giao nhận":
                    event_day = date.fromisoformat(data["Ngày sự kiện"])
                    if delivery_link:
                        if not data["Đơn vị nhận"]:
                            raise ValueError("Nhập đơn vị tiếp nhận theo biên bản giao nhận.")
                        if event_day > core.today():
                            raise ValueError("Ngày giao nhận thực tế không được sau hôm nay.")
                        data["_lenh_da_doi_chieu"] = True
                    if forecast and forecast < event_day:
                        raise ValueError("Ngày dự kiến xuất ngũ phải từ ngày giao nhận trở đi.")
            if roster_is_original:
                file.seek(0)
            if code == "0401" and not file and roster and request.form.get("csv_goc") == "1":
                file = roster
                file.seek(0)
            if prev and code != "0401" and set(old_members) != set(ids):
                raise ValueError("Phiên bản phải thuộc cùng hồ sơ.")
            if prev and not roster and not order and set(old_members) == set(ids):
                ids = old_members
            if code=="0401" and not file and (not keep_file or ids != old_members):
                raise ValueError("Cần đính kèm nguyên bản danh sách được phê duyệt.")
            version = 1
            if prev:
                old_data = json.loads(prev["noi_dung"])
                if LEGACY_SUMMONS_KEY in old_data:
                    data[LEGACY_SUMMONS_KEY] = old_data[LEGACY_SUMMONS_KEY]
                if code == "0301" and old_data.get("Mẫu đơn") != data["Mẫu đơn"]:
                    raise ValueError("Chọn phiên bản trước của cùng loại đơn.")
                if code in EFFECT_FIELDS and (any(data[f] != old_data.get(f, "") for f in EFFECT_FIELDS[code])
                                             or meta["ngay_van_ban"] != prev["ngay_van_ban"]):
                    raise ValueError("Thay đổi nội dung quyết định hoặc biến động đã ghi nhận cần văn bản mới.")
                version = prev["phien_ban"] + 1
            if code == "0202":
                report = nhapnguon.self_report_records(db, dot["ma_dot"]).get(ids[0])
                former = db.execute("SELECT 1 FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot=? AND ngay_khai IS NOT NULL",
                                    (ids[0], dot["ma_dot"])).fetchone()
                if not (report or former or prev):
                    raise ValueError("Hãy tiếp nhận phiếu tự khai của công dân trong đợt trước khi xác nhận sơ tuyển.")
                if report:
                    displayed_report = request.form.get("tu_khai_hien_tai")
                    if displayed_report and displayed_report != str(report["id"]):
                        raise ValueError("Phiếu tự khai vừa thay đổi. Mở lại hồ sơ để đối chiếu trước khi xác nhận.")
                    data["_tu_khai_id"] = report["id"]
                    for label, value in nhapnguon.screening_prefill(report["fields"]).items():
                        if label in data and not data[label]:
                            data[label] = value
            bio = None
            declared_health = None
            if code == "0103":
                if len(data[BAN_THAN_FIELD]) > 1000:
                    raise ValueError("Mục III của lý lịch có tối đa 1.000 ký tự.")
                person = db.execute("SELECT * FROM CONGDAN WHERE ma_cd=?", (ids[0],)).fetchone()
                if not person:
                    raise ValueError("Mã công dân không tồn tại.")
                if not prev:
                    for field, column in CITIZEN_FIELDS.items():
                        data[field] = data[field] or person[column] or ""
                if data["Giới tính"] == "Nu":
                    data["Giới tính"] = "Nữ"
                bio = db.execute("SELECT * FROM LYLICH WHERE ma_cd=?", (ids[0],)).fetchone()
                if fresh_intake:
                    declared_health = registration_health(db, dot["ma_dot"], ids[0], data)
                if bio and not prev:
                    for field, column in BIOGRAPHY_FIELDS.items():
                        data[field] = data[field] or bio[column] or ""
            prev_data = json.loads(prev["noi_dung"]) if prev else None
            ghibang.prepare(db, code, mode, data, prev_data)
            original = db.execute("SELECT tep FROM CHUNGTU WHERE id=?", (prev["id"],)).fetchone()[0] if keep_file and not file else None
            ident = db.execute("INSERT INTO CHUNGTU(ma_cn,so_van_ban,ngay_van_ban,ngay_nhan,co_quan,chuc_danh,nguoi_ky,ma_dot,phien_ban,truoc_id,khoa_gui,noi_dung,ten_tep,tep,ma_nd,tg_ghi) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (code,*meta.values(),dot["ma_dot"],version,prev["id"] if prev else None,key,json.dumps(data,ensure_ascii=False),file.filename if file else prev["ten_tep"] if keep_file else None,file.read() if file else original,g.user["ma_nd"],core.now_str())).lastrowid
            status_before = {cid: row[0] for cid in ids
                             if (row := db.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (cid,)).fetchone())}
            for cid in ids:
                person = db.execute("SELECT c.ma_cd,c.ho_ten,c.ngay_sinh,c.so_cccd,c.que_quan,c.noi_thuong_tru,t.ten_thon,c.trinh_do_vh FROM CONGDAN c JOIN THON t USING(ma_thon) WHERE ma_cd=?", (cid,)).fetchone()
                if not person:
                    raise ValueError("Mã công dân không tồn tại.")
                if code=="0103":
                    for f in ("Số giấy chứng nhận","Nơi đăng ký","Ngày cấp","Cơ quan cấp","Người ký chứng nhận","Dân tộc"):
                        if not data[f]:
                            raise ValueError("Cần nhập " + f)
                    date.fromisoformat(data["Ngày cấp"])
                    if data["Ngày đăng ký"]:
                        date.fromisoformat(data["Ngày đăng ký"])
                    registered = db.execute("SELECT so_gcn FROM GIAYCHUNGNHAN WHERE ma_cd=?",(cid,)).fetchone()
                    if registered and not prev:
                        raise ValueError("Đã có chứng nhận cho công dân này.")
                    if registered and prev:
                        db.execute("UPDATE GIAYCHUNGNHAN SET so_gcn=?,ngay_dang_ky=?,noi_dang_ky=?,ngay_cap=?,nguoi_ky=?,ma_nd=?,ten_nd=? WHERE ma_cd=?",(data["Số giấy chứng nhận"],data["Ngày đăng ký"] or meta["ngay_van_ban"],data["Nơi đăng ký"],data["Ngày cấp"],data["Người ký chứng nhận"],g.user["ma_nd"],g.user["ten_nd"],cid))
                    if not registered:
                        db.execute("INSERT INTO GIAYCHUNGNHAN VALUES (?,?,?,?,?,?,?,?)",(data["Số giấy chứng nhận"],cid,data["Ngày đăng ký"] or meta["ngay_van_ban"],data["Nơi đăng ký"],data["Ngày cấp"],data["Người ký chứng nhận"],g.user["ma_nd"],g.user["ten_nd"]))
                        db.execute("UPDATE CONGDAN SET tinh_trang='DA_DK' WHERE ma_cd=? AND tinh_trang='TRONG_DIEN'",(cid,))
                    ma_ll = save_registration_biography(db, cid, data, bio, request.form.get("ngay_khai_ly_lich", ""))
                    if fresh_intake and not ma_ll:
                        raise ValueError("Nhập ngày khai lý lịch để hoàn tất đăng ký.")
                    if request.form.get("than_nhan_batch"):
                        relatives = lylich.submitted_relatives(request.form)
                        if ma_ll:
                            lylich.save_relatives(db, ma_ll, relatives)
                        elif any(row[field] for row in relatives for field in lylich.RELATIVE_FIELDS):
                            raise ValueError("Nhập ngày khai lý lịch để lưu bảng thân nhân.")
                if not prev and code=="0104" and data["Loại biến động"] in ("Bổ sung","Chuyển đi","Chuyển đến","Tạm vắng"):
                    kind={"Bổ sung":"BO_SUNG","Chuyển đi":"CHUYEN_DI","Chuyển đến":"CHUYEN_DEN","Tạm vắng":"TAM_VANG"}[data["Loại biến động"]]
                    db.execute("INSERT INTO BIENDONG(ma_cd,loai_bd,ngay_bd,noi_di_den,noi_dung,ma_nd,ten_nd) VALUES (?,?,?,?,?,?,?)",(cid,kind,meta["ngay_van_ban"],data["Nơi đi hoặc đến"],data["Nội dung thay đổi"],g.user["ma_nd"],g.user["ten_nd"]))
                    if kind in ("BO_SUNG","CHUYEN_DEN") and data["Nơi đi hoặc đến"]:
                        db.execute("UPDATE CONGDAN SET noi_thuong_tru=? WHERE ma_cd=?",(data["Nơi đi hoặc đến"],cid))
                if not prev and code=="0303" and data["Nội dung quyết định"] in ("Tạm hoãn","Miễn") and data["Ngày hiệu lực"]<=core.today().isoformat():
                    db.execute("UPDATE CONGDAN SET tinh_trang=? WHERE ma_cd=?",("TAM_HOAN" if data["Nội dung quyết định"]=="Tạm hoãn" else "MIEN",cid))
                if not prev and code=="0105" and data["Tình trạng sau rà soát"].startswith("Đưa"):
                    if not data["Quyết định liên quan"]:
                        raise ValueError("Thiếu quyết định đưa khỏi danh sách.")
                    db.execute("UPDATE CONGDAN SET tinh_trang='RA_KHOI_DS' WHERE ma_cd=?",(cid,))
                if code == "0305" and core.dot_hien_tai(db)["ma_dot"] == dot["ma_dot"]:
                    status = "DU_DK" if data["Kết quả đã xác nhận"] == "Đủ điều kiện" else "DA_DK"
                    db.execute("UPDATE CONGDAN SET tinh_trang=? WHERE ma_cd=? AND tinh_trang IN ('DA_DK','DU_DK')",
                               (status, cid))
                snapshot = dict(person)
                if declared_health is not None:
                    snapshot.update(declared_health)
                    ghibang.self_report(db, (g.user["ma_nd"], g.user["ten_nd"]), dot["ma_dot"], cid,
                                        declared_health["tu_khai"])
                db.execute("INSERT INTO CT_CHUNGTU VALUES (?,?,?)",(ident,cid,json.dumps(snapshot,ensure_ascii=False)))
                if code == "0403" and data.get("_lenh_da_doi_chieu"):
                    recorded = handover_source(db, cid)
                    year = date.fromisoformat(recorded["day"]).year
                    db.execute("UPDATE CONGDAN SET tinh_trang='DA_NHAP_NGU',nam_nhap_ngu=?,don_vi_nhap_ngu=? "
                               "WHERE ma_cd=? AND (nam_nhap_ngu IS NULL OR nam_nhap_ngu<=?)",
                               (year, recorded["unit"], cid, year))
            # Chương 3, Bảng 4.6: kết quả đã xác nhận ghi vào bảng của từ điển dữ liệu (B06, B07, B10 – B14)
            ghibang.write(db, g.user, code, dot["ma_dot"], ids, meta, data,
                          dict(prev) if prev else None, prev_data, old_members)
            if code=="0204":
                log("Duyệt","PHIEUSUCKHOE",{"ma_dot":dot["ma_dot"],"id":ident})
            log("Sửa" if prev else "Thêm", "CHUNGTU",
                audit_payload(db, code, ident, dot["ma_dot"], version, prev, meta, data, ids, status_before))
            db.commit()
            if discrepancy:
                flash(f"Sai lệch cần đối chiếu: {discrepancy} công dân trong danh sách phê duyệt chưa có kết quả "
                      "đủ điều kiện được Hội đồng xác nhận trong đợt.", "canh")
            if prev:
                flash("Đã cập nhật chứng từ. Bạn có thể tra lại bản trước.", "ok")
                if code == "0103" and request.args.get("in_gcn") == "1":
                    return redirect(url_for("printing.mb04", ma_cd=ids[0]))
            return redirect(url_for("chungtu.detail",ident=ident))
        except (ValueError,sqlite3.IntegrityError) as exc:
            db.rollback()
            flash("Chưa lưu chứng từ. " + str(exc),"loi")
    legacy = []
    if code in SUMMONS_TYPES:
        kind = SUMMONS_TYPES[code]
        legacy = [(r[0], r[1], r[2], url_for("printing.mb02", so_giay=r[0])) for r in db.execute(
            "SELECT so_giay,c.ho_ten,ngay_ky FROM GIAYTRIEUTAP JOIN CONGDAN c USING(ma_cd) "
            "WHERE loai_giay=? AND (ma_dot=? OR ma_dot IS NULL) ORDER BY ngay_ky DESC,so_giay",
            (kind, dot["ma_dot"]),
        )]
    elif code in ("0402", "0404"):
        legacy = [(r[0], r[1], r[2], url_for("printing.mb09", so_lenh=r[0])) for r in db.execute(
            "SELECT so_lenh,c.ho_ten,ngay_ky FROM LENHGOI JOIN CONGDAN c USING(ma_cd) "
            "WHERE ma_dot=? ORDER BY ngay_ky DESC,so_lenh", (dot["ma_dot"],),
        )]
    elif code == "0103":
        legacy = [(r[0], r[1], r[2], url_for("printing.mb04", ma_cd=r[3])) for r in db.execute(
            "SELECT g.so_gcn,c.ho_ten,g.ngay_cap,c.ma_cd FROM GIAYCHUNGNHAN g JOIN CONGDAN c USING(ma_cd) "
            "ORDER BY g.ngay_cap DESC,g.so_gcn",
        )]
    elif code == "0301":
        table = {"MB05": "DONTAMHOAN", "MB06": "DONTINHNGUYEN"}[mode]
        for r in db.execute(f"SELECT ma_cd,ma_don,ngay_don,c.ho_ten FROM {table} JOIN CONGDAN c USING(ma_cd) "
                            "WHERE ma_dot=? ORDER BY ngay_don DESC,ma_don", (dot["ma_dot"],)):
            legacy.append((r["ma_don"], r["ho_ten"], r["ngay_don"],
                           url_for("ho_so_chi_tiet", ma_cd=r["ma_cd"])))
    old_order = receipt_members(db, editing["id"]) if editing else []
    cancel_edit = None
    if editing:
        cancel_edit = url_for("chungtu.detail", ident=editing["id"])
        if code == "0103" and old_order and request.args.get("in_gcn") == "1":
            cancel_edit = url_for("printing.mb04", ma_cd=old_order[0])
    selected_people = request.form.getlist("ma_cd") if request.method == "POST" else old_order or [request.args.get("ma_cd")]
    values = request.form if request.method == "POST" else {**prior_data, **(dict(editing) if editing else {})}
    relative_rows = []
    declaration_date = ""
    if code == "0103":
        if old_order:
            biography = db.execute("SELECT ma_ll,ngay_khai FROM LYLICH WHERE ma_cd=?", (old_order[0],)).fetchone()
            if biography:
                relative_rows = lylich.relatives_for(db, biography["ma_ll"])
                declaration_date = biography["ngay_khai"]
        if request.method == "POST":
            declaration_date = request.form.get("ngay_khai_ly_lich", declaration_date)
            try:
                relative_rows = lylich.submitted_relatives(request.form)
            except ValueError:
                pass
    if legacy_summons:
        selected_people = [legacy_summons["ma_cd"]]
    if legacy_summons and request.method == "GET":
        from backend.printing import _cha_me

        starts = core.parse_datetime(legacy_summons["thoi_gian_co_mat"])
        values.update(so_van_ban=legacy_number, ngay_van_ban=legacy_summons["ngay_ky"])
        values["Thời gian có mặt"] = starts.isoformat(timespec="minutes") if starts else ""
        values["Địa điểm"] = legacy_summons["dia_diem"]
        parents = _cha_me(db, legacy_summons["ma_cd"])
        values["Họ tên cha"], values["Họ tên mẹ"] = parents["cha"], parents["me"]
    if code == "0403" and not editing and request.method == "GET":
        values["Số lệnh liên quan"] = request.args.get("so_lenh", "")[:80]
    ui_fields = fields
    if mode:
        omitted = ({"Mẫu đơn", "Sức khỏe hiện tại", "Hoàn cảnh gia đình"} if mode == "MB05"
                   else {"Mẫu đơn", "Tài liệu kèm theo", ghibang.DEFERMENT_CASE})
        ui_fields = [field for field in fields if field not in omitted]
    required = set(REQUIRED_FIELDS.get(code, ()))
    if code not in ("0202", "0204"):
        required.add(fields[0])
    if code == "0401":
        required.discard("Kỳ nghiệp vụ")
        ui_fields = [field for field in ui_fields if field != "Kỳ nghiệp vụ"]
    if code == "0103":
        required.update({"Số giấy chứng nhận","Nơi đăng ký","Ngày cấp","Cơ quan cấp","Người ký chứng nhận","Dân tộc"})
    history_result = HISTORY_RESULT.get(code, "")
    history_sql = (
        "SELECT v.id,v.so_van_ban,v.ngay_nhan,v.phien_ban,v.co_quan,"
        "EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) AS superseded,"
        "json_extract(v.noi_dung, ?) AS ket_qua,"
        "(SELECT group_concat(c.ho_ten, ', ') FROM CT_CHUNGTU ct JOIN CONGDAN c USING(ma_cd) "
        "WHERE ct.id=v.id) AS ho_ten "
        "FROM CHUNGTU v WHERE v.ma_cn=? AND v.ma_dot=?"
    )
    history_params = [f'$."{history_result}"', code, dot["ma_dot"]]
    if mode:
        history_sql += " AND json_extract(v.noi_dung, '$.Mẫu đơn')=?"
        history_params.append(mode)
    rows = db.execute(history_sql + " ORDER BY v.id DESC", history_params).fetchall()
    people = [dict(p) for p in db.execute(
        ("SELECT ma_cd,ho_ten,gioi_tinh,que_quan,quoc_tich,trinh_do_vh,nghe_nghiep "
         if code == "0103" else "SELECT ma_cd,ho_ten ") + "FROM CONGDAN ORDER BY ho_ten,ma_cd")]
    prefill_fields = {}
    intake_queue, eligible, exam_queue, source_queue = None, None, None, None
    current_report = None
    if code == "0202" and not editing:
        reports = nhapnguon.self_report_records(db, dot["ma_dot"])
        statuses = screening.screening_status(db, dot["ma_dot"], reports)
        intake_queue = [{**record, "status": statuses.get(cid, {})} for cid, record in reports.items()]
        existing = {row[0] for row in db.execute("SELECT ma_cd FROM PHIEUSUCKHOE WHERE ma_dot=? AND ngay_khai IS NOT NULL",
                                                 (dot["ma_dot"],))}
        people = [person for person in people if person["ma_cd"] in reports or person["ma_cd"] in existing]
        prefill_fields = nhapnguon.screening_prefill({}).keys() & set(fields)
        for person in people:
            reported = reports.get(person["ma_cd"], {})
            person["fill"] = nhapnguon.screening_prefill(reported.get("fields", {}))
            person["report_id"] = reported.get("id")
    if code == "0202" and selected_people:
        current_report = nhapnguon.self_report_records(db, dot["ma_dot"]).get(selected_people[0])
    if code == "0203" and not (editing or legacy_summons):
        eligible = screening.eligible_for_exam(db, dot["ma_dot"])
        people = [person for person in people if person["ma_cd"] in eligible]
        if request.method == "GET" and selected_people and selected_people[0] in eligible:
            schedule = eligible[selected_people[0]]
            values["Thời gian có mặt"] = schedule.get("exam_time") or ""
            values["Địa điểm"] = schedule.get("exam_place") or ""
    if code == "0201" and not (editing or legacy_summons):
        # Bảng 5.4: lọc nguồn sơ tuyển (đã đăng ký, trong độ tuổi gọi, không tạm hoãn, miễn) chưa có giấy trong đợt.
        # Chỉ để tra cứu; người được gọi theo quyết định của Chủ tịch UBND cấp xã, hệ thống không tự quyết.
        summoned = {row[0] for row in db.execute(
            "SELECT c.ma_cd FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) WHERE v.ma_cn='0201' AND v.ma_dot=? "
            "UNION SELECT ma_cd FROM GIAYTRIEUTAP WHERE loai_giay='SO_TUYEN' AND ma_dot=?",
            (dot["ma_dot"], dot["ma_dot"]))}
        source_queue = [dict(row) for row in core.nguon_so_tuyen(db, dot["ma_dot"]) if row["ma_cd"] not in summoned]
    if code == "0204" and not editing:
        called = screening.called_for_exam(db, dot["ma_dot"])
        exam_queue = [person for person in people if person["ma_cd"] in called]
    if code == "0103" and not editing:
        health_reports = nhapnguon.latest_self_reports(db, dot["ma_dot"])
        health_profiles = nhapnguon.health_profiles(db)
        prefill_fields = CITIZEN_FIELDS.keys() | BIOGRAPHY_FIELDS.keys()
        biographies = {row["ma_cd"]: row for row in db.execute("SELECT * FROM LYLICH")}
        for person in people:
            person["fill"] = {field: person[column] or "" for field, column in CITIZEN_FIELDS.items()}
            if person["fill"]["Giới tính"] == "Nu":
                person["fill"]["Giới tính"] = "Nữ"
            bio = biographies.get(person["ma_cd"])
            if bio:
                person["fill"].update({field: bio[column] or "" for field, column in BIOGRAPHY_FIELDS.items()})
                person["fill"]["ngay_khai_ly_lich"] = bio["ngay_khai"]
            cid = person["ma_cd"]
            person["fill"].update(nhapnguon.health_prefill(health_profiles[cid], health_reports.get(cid, {}), "sk_"))
    source_stats = None
    registered_people = []
    dates = thongke.period() if code in ("0101", "0401") else None
    if code == "0101":
        total_lists = db.execute(
            "SELECT count(*) FROM CHUNGTU v WHERE v.ma_cn='0101' AND v.ma_dot=? "
            "AND NOT EXISTS (SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id)", (dot["ma_dot"],)
        ).fetchone()[0]
        uploaded = db.execute(
            "SELECT count(DISTINCT c.ma_cd) FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) "
            "WHERE v.ma_cn=? AND v.ma_dot=?", (nhapnguon.SOURCE_CODE, dot["ma_dot"])
        ).fetchone()[0]
        registered_people = db.execute(
            "SELECT c.ma_cd,c.ho_ten,c.so_cccd,c.ngay_sinh,c.que_quan,c.noi_thuong_tru,g.ngay_dang_ky "
            "FROM GIAYCHUNGNHAN g JOIN CONGDAN c USING(ma_cd) "
            "WHERE g.ngay_dang_ky BETWEEN ? AND ? ORDER BY g.ngay_dang_ky,c.ho_ten,c.ma_cd",
            (dates["start"], dates["end"]),
        ).fetchall()
        source_stats = [("Đã đăng ký trong năm", len(registered_people)),
                        ("Công dân đã nhập Excel trong đợt", uploaded), ("Danh sách đã lập trong đợt", total_lists)]
    approved_stats = thongke.approvals(db, dates, dot["ma_dot"]) if dates else None
    review_list = None
    if code == "0305" and not editing:
        from backend.m05 import review_list as load_review_list
        review_list = load_review_list(db, dot)
    return page("chungtu.html",thon=db.execute("SELECT * FROM THON ORDER BY ma_thon").fetchall() if code=="0101" else [],title=FORMS[code][0],transfer=TRANSFERS[code],legacy=legacy,meta=META,groups=field_groups(code, ui_fields),
                options={**OPTIONS, ghibang.DEFERMENT_CASE: list(ghibang.deferment_cases(db))}, code=code,
                batch=code in BATCH_CODES, required=required, mode=mode, file_label=FILE_LABELS[code],
                approved_stats=approved_stats, source_stats=source_stats,
                reserve_people=(request.form.getlist("du_phong") if request.method == "POST" else
                                [cid for cid, kind in prior_data.get("_dien_goi", {}).items() if kind == "DU_PHONG"]), registered_people=registered_people, period=dates,
                history_result=history_result,
                review_list=review_list,
                intake_queue=intake_queue, eligible=eligible, exam_queue=exam_queue, source_queue=source_queue, current_report=current_report,
                screening_labels=screening.RESULT_LABELS,
                autofill=prefill_fields, selected_people=selected_people, editing=editing, values=values,
                cancel_edit=cancel_edit,
                legacy_summons=legacy_summons,
                relative_fields=lylich.RELATIVE_FIELDS, relative_rows=relative_rows, declaration_date=declaration_date,
                registration_health_fields=nhapnguon.SELF_REPORT if code == "0103" and not editing else {},
                health_groups=nhapnguon.HEALTH_GROUPS, health_identity=nhapnguon.HEALTH_IDENTITY,
                health_pledge=nhapnguon.HEALTH_PLEDGE,
                review_url=url_for("chungtu.doi_chieu", code=code, dot=dot["ma_dot"]) if code in REVIEW_SECTIONS and has("QHS") else None,
                field_label=field_label, personal_field=BAN_THAN_FIELD, personal_guide=BAN_THAN_GUIDE,
                personal_details=BAN_THAN_DETAILS, effect_fields=EFFECT_FIELDS.get(code, ()),
                people=people, rows=rows,
                dots=db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall(),d=dot,key=uuid.uuid4())


@bp.route("/<int:ident>")
@bp.route("/<int:ident>/tep",endpoint="file")
def detail(ident):
    db = get_db()
    row = db.execute("SELECT ma_cn FROM CHUNGTU WHERE id=?",(ident,)).fetchone()
    if not row:
        abort(404)
    code = row[0]
    if code in (nhapnguon.SOURCE_CODE, nhapnguon.HEALTH_SOURCE):
        abort(404)
    row = db.execute(
        "SELECT v.*,n.ten_nd AS nguoi_nhap FROM CHUNGTU v JOIN NGUOIDUNG n USING(ma_nd) WHERE v.id=?",
        (ident,),
    ).fetchone()
    form_type = json.loads(row["noi_dung"]).get("Mẫu đơn") if code == "0301" else None
    if not has(rights.cn_chung_tu(code, form_type)):
        abort(403)
    if request.endpoint=="chungtu.file":
        if row["tep"] is None:
            abort(404)
        return send_file(io.BytesIO(row["tep"]),as_attachment=True,download_name=row["ten_tep"],mimetype="application/octet-stream")
    people = [json.loads(r[0]) for r in db.execute("SELECT ban_chup FROM CT_CHUNGTU WHERE id=? ORDER BY rowid",(ident,))]
    data = json.loads(row["noi_dung"])
    newer = db.execute("SELECT id FROM CHUNGTU WHERE truoc_id=?", (ident,)).fetchone()
    correction = edit_url(code, ident, row["ma_dot"], data.get("Mẫu đơn")) if not newer else None
    version_links = dict(edit_url=correction, prior_id=row["truoc_id"], newer_id=newer[0] if newer else None)
    if code in ("0402","0404","0102","0201","0203"):
        p = people[0]
        src = dict(**p,so_giay=row["so_van_ban"],so_lenh=row["so_van_ban"],so_lenh_thay=data.get("Số lệnh liên quan"),nam_tuyen_quan=get_db().execute("SELECT nam_tuyen_quan FROM DOTTUYENQUAN WHERE ma_dot=?",(row["ma_dot"],)).fetchone()[0],
                   dia_diem=data["Địa điểm"],nguoi_ky=row["nguoi_ky"],noi_lam_viec=data.get("Nơi làm việc"))
        order = code.startswith("04")
        from backend.printing import MUC_DICH, _in

        label = SUMMONS_TYPES.get(code)
        register_url = None
        if code == "0102" and has("01.01.03") and not newer:
            registered = db.execute("SELECT 1 FROM GIAYCHUNGNHAN WHERE ma_cd=?", (p["ma_cd"],)).fetchone()
            if not registered:
                register_url = url_for("m01.f0103", dot=row["ma_dot"], ma_cd=p["ma_cd"])
        delivery_url = None
        if order and has("04.04.03") and not newer:
            delivery_url = url_for("m04.f0403", dot=row["ma_dot"], ma_cd=p["ma_cd"], so_lenh=row["so_van_ban"])
        return _in(
            "in/mb09.html" if order else "in/mb02.html", "CHUNGTU",
            {"id": ident, "ma_cd": p["ma_cd"], "mau": "MB09" if order else "MB02"},
            source=row, fields=data, lg=src, gt=src, register_url=register_url, delivery_url=delivery_url, **version_links,
            ngay_ky=core.parse_date(row["ngay_van_ban"]),
            tg=core.parse_datetime(data["Thời gian có mặt"]),
            cha=data.get("Họ tên cha"), me=data.get("Họ tên mẹ"),
            giay_to=data.get("Giấy tờ mang theo", "").splitlines(),
            muc_dich=MUC_DICH.get(label),
        )
    draft_exam = None
    if code == "0202" and not newer:
        current = screening.eligible_for_exam(db, row["ma_dot"]).get(people[0]["ma_cd"], {})
        if current.get("receipt_id") == ident and current.get("exam_time") and current.get("exam_place"):
            draft_exam = url_for("m02.giay_kham_trinh_ky", ident=ident, dot=row["ma_dot"])
    return page("chungtu_detail.html", row=row, people=people, draft_exam=draft_exam,
                title=TEN_MAU.get(data.get("Mẫu đơn"), FORMS[code][0]),
                data=data, field_label=field_label, **version_links)
