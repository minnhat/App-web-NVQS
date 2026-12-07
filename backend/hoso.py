"""Nội dung đọc trong hồ sơ công dân, theo quyền và nguồn đã lưu."""
import json
import re

from backend import core, kiemsoat, nhapnguon, rights, views
from flask import url_for

from backend.bieumau import BAN_THAN_FIELD, BAN_THAN_LABEL, EXEMPT_REASON, FORMS, POLITICAL_RESULT, field_label
from backend.chungtu import HISTORY_RESULT, SUMMONS_TYPES, edit_url, field_groups, handover_source


SECTIONS = (
    ("ly-lich", "Lý lịch nghĩa vụ quân sự", ("0103", "0304")),
    ("don", "Đơn tạm hoãn và tình nguyện", ("0301",)),
    ("giay-trieu-tap", "Giấy triệu tập", ("0102", "0201", "0203")),
    ("suc-khoe", "Phiếu sức khỏe", ("0202", "0204", "0205")),
    ("xet-duyet", "Xét duyệt", ("0302", "0303", "0305", "0401")),
    ("lenh-goi", "Lệnh gọi nhập ngũ và giao nhận", ("0402", "0403", "0404")),
    ("bien-dong", "Biến động và rà soát hồ sơ", ("0101", "0104", "0105")),
)

PERSON = {
    "ngay_sinh": "Ngày sinh", "gioi_tinh": "Giới tính", "so_cccd": "Số CCCD",
    "quoc_tich": "Quốc tịch", "que_quan": "Quê quán", "ten_thon": "Thôn, tổ dân phố",
    "noi_thuong_tru": "Nơi thường trú", "ngay_cap": "Ngày cấp căn cước", "noi_cap": "Nơi cấp căn cước",
    "trinh_do_vh": "Trình độ văn hóa", "nghe_nghiep": "Nghề nghiệp", "tinh_trang": "Tình trạng",
    "nam_nhap_ngu": "Năm nhập ngũ", "don_vi_nhap_ngu": "Đơn vị nhập ngũ",
}
BIOGRAPHY = {
    "ngay_khai": "Ngày khai", "dan_toc": "Dân tộc", "ton_giao": "Tôn giáo",
    "noi_o_hien_tai": "Nơi ở hiện nay", "thanh_phan_gd": "Thành phần gia đình", "nganh_dao_tao": "Ngành, nghề đào tạo",
    "ngay_vao_dang": "Ngày vào Đảng", "ngay_vao_doan": "Ngày vào Đoàn", "khen_thuong": "Khen thưởng",
    "ky_luat": "Kỷ luật", "noi_lam_viec": "Nơi làm việc hoặc học tập",
    "qua_trinh_ban_than": BAN_THAN_LABEL,
    "nhan_xet_xa": "Nhận xét và đề nghị của cấp xã", "ngay_nhan_xet": "Ngày nhận xét",
    "nguoi_nhan_xet": "Người ký nhận xét", "kl_chinh_tri": "Kết luận tiêu chuẩn chính trị",
}
RELATIVE = {"ho_ten": "Họ và tên", "nam_sinh": "Năm sinh", "nghe_nghiep": "Nghề nghiệp",
            "tinh_hinh": "Tình hình kinh tế, chính trị qua các thời kỳ"}
HEALTH = {
    "ngay_khai": "Ngày khai", "tien_su_gd": "Tiền sử gia đình", "tien_su_bt": "Tiền sử bản thân",
    "kl_so_tuyen": "Kết luận sơ tuyển", "ket_qua_cls": "Kết quả cận lâm sàng", "chieu_cao": "Chiều cao (cm)",
    "can_nang": "Cân nặng (kg)", "vong_nguc": "Vòng ngực (cm)", "mach": "Mạch (lần/phút)", "huyet_ap": "Huyết áp",
    "phan_loai_sk": "Phân loại sức khỏe", "ngay_ket_luan": "Ngày kết luận", "nguoi_ket_luan": "Người kết luận",
    "kq_phuc_tra": "Kết quả phúc tra", "da_chot": "Đã chốt kết quả",
}
CERTIFICATE = {"so_gcn": "Số giấy chứng nhận", "ngay_dang_ky": "Ngày đăng ký", "noi_dang_ky": "Nơi đăng ký",
               "ngay_cap": "Ngày cấp", "nguoi_ky": "Người ký"}
SUMMONS = {"so_giay": "Số giấy", "loai_giay": "Loại giấy", "ngay_ky": "Ngày ký", "nguoi_ky": "Người ký",
           "thoi_gian_co_mat": "Thời gian có mặt", "dia_diem": "Địa điểm", "co_mat": "Có mặt"}
REVIEW = {"de_nghi_hd": "Đề nghị của Hội đồng", "so_qd_th_mien": "Số quyết định tạm hoãn hoặc miễn",
          "ngay_xet": "Ngày xét", "du_dieu_kien": "Đủ điều kiện", "ly_do_khong_du": "Lý do không đủ điều kiện",
          "dien_goi": "Diện gọi", "so_qd_ds_tinh": "Số quyết định phê duyệt danh sách",
          "tt_tam_hoan": "Tình trạng tạm hoãn hoặc miễn", "tt_xet_duyet": "Trạng thái xét duyệt"}
ORDER = {"so_lenh": "Số lệnh", "so_lenh_thay": "Thay cho lệnh", "ngay_ky": "Ngày ký", "nguoi_ky": "Người ký",
         "thoi_gian_co_mat": "Thời gian có mặt", "dia_diem": "Địa điểm", "co_mat": "Có mặt",
         "ngay_giao_nhan": "Ngày giao nhận", "don_vi_nhan": "Đơn vị nhận", "kq_giao_nhan": "Kết quả giao nhận"}
CHANGE = {"loai_bd": "Loại biến động", "ngay_bd": "Ngày biến động", "noi_di_den": "Nơi đi hoặc đến", "noi_dung": "Nội dung"}
RECEIPT_META = {"so_van_ban": "Số văn bản hoặc số tiếp nhận", "ngay_van_ban": "Ngày văn bản", "ngay_nhan": "Ngày nhận",
                "co_quan": "Cơ quan hoặc người cung cấp", "chuc_danh": "Chức danh người ký", "nguoi_ky": "Họ tên người ký",
                "nguoi_nhap": "Người tiếp nhận", "phien_ban": "Phiên bản", "ten_tep": "Tệp đính kèm"}
HEALTH_CODES = {"0202", "0204", "0205"}
CCCD = re.compile(r"(?<!\d)\d{12}(?!\d)")

PERIOD_MEMBER_SQL = """
    SELECT c.ma_cd FROM CT_CHUNGTU c JOIN CHUNGTU v USING(id)
    WHERE v.ma_dot=:dot AND (:history OR NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id))
    UNION SELECT ma_cd FROM GIAYTRIEUTAP WHERE ma_dot=:dot
    UNION SELECT ma_cd FROM PHIEUSUCKHOE WHERE ma_dot=:dot
    UNION SELECT ma_cd FROM XETDUYET WHERE ma_dot=:dot
    UNION SELECT ma_cd FROM LENHGOI WHERE ma_dot=:dot
    UNION SELECT ma_cd FROM DONTAMHOAN WHERE ma_dot=:dot
    UNION SELECT ma_cd FROM DONTINHNGUYEN WHERE ma_dot=:dot
"""


def period_evidence(db, dot, include_history=False):
    return {row[0] for row in db.execute(PERIOD_MEMBER_SQL, {"dot": dot, "history": include_history})}


def manual_members(db, dot):
    return {row[0] for row in db.execute("SELECT ma_cd FROM HOSO_DOT WHERE ma_dot=?", (dot,))}


HEALTH_LABELS = {str(grade): f"Loại {grade}" for grade in range(1, 7)}
POLITICAL_LABELS = {"DAT": "Đạt", "KHONG_DAT": "Không đạt", "DA_XAC_MINH": "Đã xác minh"}
EXEMPT_LABELS = {"TAM_HOAN": "Tạm hoãn", "MIEN": "Miễn", "KHONG_CHAP_THUAN": "Không chấp thuận",
                 "HUY": "Đã hủy quyết định trước"}

STATUS_WORK = {
    "TRONG_DIEN": "Trợ lý Quân lực tiếp nhận và ghi nhận hồ sơ trong diện đăng ký.",
    "DA_DK": "Trợ lý Quân lực tiếp nhận và lưu bộ hồ sơ đăng ký.",
    "TAM_HOAN": "Trợ lý Quân lực cập nhật theo quyết định tạm hoãn đã ban hành của cấp tỉnh.",
    "MIEN": "Trợ lý Quân lực cập nhật theo quyết định miễn đã ban hành của cấp tỉnh.",
    "DU_DK": "Hội đồng NVQS xác nhận đủ điều kiện dựa trên hồ sơ và các kết luận đã tiếp nhận.",
    "DA_NHAP_NGU": "Trợ lý Quân lực ghi nhận việc giao nhận theo xác nhận của đơn vị.",
    "RA_KHOI_DS": "Trợ lý Quân lực ghi nhận kết quả rà soát theo quyết định có thẩm quyền.",
}


def status_source(db, citizen, role):
    status = citizen["tinh_trang"]
    info = {"description": STATUS_WORK.get(status, ""), "record": None}
    if role not in ("N1", "N2"):
        return info
    cid = citizen["ma_cd"]
    if status == "DA_DK":
        info["record"] = db.execute(
            "SELECT ten_nd,nguoi_ky,so_gcn AS number,ngay_cap AS day FROM GIAYCHUNGNHAN WHERE ma_cd=?", (cid,),
        ).fetchone()
    elif status in ("TAM_HOAN", "MIEN"):
        info["record"] = db.execute(
            "SELECT n.ten_nd,v.nguoi_ky,v.so_van_ban AS number,v.ngay_van_ban AS day FROM CHUNGTU v "
            "JOIN CT_CHUNGTU c USING(id) JOIN NGUOIDUNG n USING(ma_nd) "
            "WHERE c.ma_cd=? AND v.ma_cn='0303' AND json_extract(v.noi_dung,'$.Nội dung quyết định')=? "
            "AND json_extract(v.noi_dung,'$.Ngày hiệu lực')<=? "
            "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) ORDER BY v.id DESC LIMIT 1",
            (cid, EXEMPT_LABELS[status], core.today().isoformat()),
        ).fetchone()
        if not info["record"]:
            info["record"] = db.execute(
                "SELECT ten_nd, NULL AS nguoi_ky,so_qd_th_mien AS number,ngay_xet AS day FROM XETDUYET "
                "WHERE ma_cd=? AND tt_tam_hoan='TINH_QD' AND de_nghi_hd=? ORDER BY ngay_xet DESC LIMIT 1",
                (cid, status),
            ).fetchone()
    elif status == "DU_DK":
        info["record"] = db.execute(
            "SELECT n.ten_nd,v.nguoi_ky,v.so_van_ban AS number,v.ngay_van_ban AS day FROM CHUNGTU v "
            "JOIN CT_CHUNGTU c USING(id) JOIN NGUOIDUNG n USING(ma_nd) "
            "WHERE c.ma_cd=? AND v.ma_cn='0305' AND json_extract(v.noi_dung,'$.Kết quả đã xác nhận')='Đủ điều kiện' "
            "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) ORDER BY day DESC,v.id DESC LIMIT 1",
            (cid,),
        ).fetchone()
    elif status == "DA_NHAP_NGU":
        info["record"] = handover_source(db, cid) or db.execute(
            "SELECT ten_nd,NULL AS nguoi_ky,so_lenh AS number,ngay_giao_nhan AS day FROM LENHGOI "
            "WHERE ma_cd=? AND kq_giao_nhan='DA_GIAO' ORDER BY ngay_giao_nhan DESC LIMIT 1", (cid,),
        ).fetchone()
    return info


def roster_results(db, rows, dot, role):
    """Tóm tắt kết quả theo đợt từ hồ sơ đã xác nhận."""
    results = {row["ma_cd"]: {} for row in rows}
    identifiers = list(results)
    for offset in range(0, len(identifiers), 400):
        _roster_results_chunk(db, identifiers[offset:offset + 400], dot, role, results)
    return results


def _roster_results_chunk(db, ids, dot, role, results):
    slots = ",".join("?" for _ in ids)
    period_clause = " AND ma_dot=?" if dot else ""
    params = (*ids, dot["ma_dot"]) if dot else ids
    latest = {}

    def set_value(cid, kind, value, day, from_receipt=False, reason=""):
        order = (day or "", from_receipt)
        if order >= latest.get((cid, kind), ("", False)):
            results[cid][kind] = value
            if kind == "quyet_dinh":
                results[cid]["ly_do"] = display_value(reason, role != "N1")
            latest[(cid, kind)] = order

    for row in db.execute(
        f"SELECT * FROM PHIEUSUCKHOE WHERE ma_cd IN ({slots}) AND da_chot=1 "
        "AND phan_loai_sk IS NOT NULL" + period_clause, params,
    ):
        if core.psk_dung_ma(db, row):
            set_value(row["ma_cd"], "suc_khoe", str(row["phan_loai_sk"]), row["ngay_ket_luan"])

    if role in ("N1", "N2"):
        cutoff = core.dau_dot(dot).isoformat() if dot else ""
        last_day = (dot["ngay_giao_quan"] or f"{dot['nam_tuyen_quan']}-12-31") if dot else "9999-12-31"
        for row in db.execute(
            f"SELECT ma_cd,kl_chinh_tri,ngay_nhan_xet FROM LYLICH WHERE ma_cd IN ({slots}) "
            "AND kl_chinh_tri IS NOT NULL AND ngay_nhan_xet BETWEEN ? AND ?", (*ids, cutoff, last_day),
        ):
            set_value(row["ma_cd"], "chinh_tri", row["kl_chinh_tri"], row["ngay_nhan_xet"])
        for row in db.execute(
            f"SELECT x.ma_cd,x.de_nghi_hd,x.ngay_xet,t.noi_dung FROM XETDUYET x LEFT JOIN TRUONGHOP t USING(ma_th) "
            f"WHERE x.ma_cd IN ({slots}) AND x.tt_tam_hoan='TINH_QD' AND x.so_qd_th_mien<>''" + period_clause, params,
        ):
            set_value(row["ma_cd"], "quyet_dinh", row["de_nghi_hd"], row["ngay_xet"], reason=row["noi_dung"])

    codes = "('0204','0303','0304')" if role in ("N1", "N2") else "('0204')"
    today = core.today().isoformat()
    for row in db.execute(
        f"SELECT v.ma_cn,v.ngay_van_ban,v.noi_dung,c.ma_cd FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) "
        f"WHERE c.ma_cd IN ({slots}) AND v.ma_cn IN {codes}" + period_clause +
        " AND NOT EXISTS (SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) "
        "ORDER BY v.ngay_van_ban,v.id", params,
    ):
        data = json.loads(row["noi_dung"])
        day = row["ngay_van_ban"]
        if row["ma_cn"] == "0204":
            result = data.get("Phân loại theo kết luận")
            if result in HEALTH_LABELS:
                set_value(row["ma_cd"], "suc_khoe", result, day, True)
        elif row["ma_cn"] == "0304":
            result = {"Đạt": "DAT", "Không đạt": "KHONG_DAT"}.get(data.get(POLITICAL_RESULT), "DA_XAC_MINH")
            set_value(row["ma_cd"], "chinh_tri", result, day, True)
        else:
            effect = data.get("Ngày hiệu lực")
            result = {"Tạm hoãn": "TAM_HOAN", "Miễn": "MIEN", "Không chấp thuận": "KHONG_CHAP_THUAN",
                      "Hủy quyết định trước": "HUY"}.get(data.get("Nội dung quyết định"))
            if effect and effect <= today and result:
                set_value(row["ma_cd"], "quyet_dinh", result, effect, True, data.get(EXEMPT_REASON))


def display_value(value, masked):
    if value is None or value == "":
        return ""
    text = str(value)
    return CCCD.sub(lambda match: "••••••••" + match[0][-4:], text) if masked else text


def field_rows(record, labels, masked=False):
    fields = []
    for key, label in labels.items():
        value = record.get(key)
        if value is None or value == "":
            continue
        if (key.startswith("ngay_") or key.startswith("Ngày ")) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value)):
            value = views.f_ngay(value) or value
        elif key == "thoi_gian_co_mat":
            value = views.f_ngay_gio(value) or value
        elif key in {"da_chot", "du_dieu_kien", "co_mat"}:
            value = "Có" if value else "Không"
        elif key == "gioi_tinh" and value == "Nu":
            value = "Nữ"
        fields.append((label, display_value(views.f_nhan(str(value)), masked)))
    return fields


def receipt_entry(row, masked):
    code = row["ma_cn"]
    data = json.loads(row["noi_dung"])
    keys = FORMS[code][1].split("|")
    groups = [(title, field_rows(data, {name: field_label(name) for name in names}, masked))
              for title, names, _ in field_groups(code, keys)]
    if code == "0103" and not data.get(BAN_THAN_FIELD):
        for title, rows in groups:
            if title == "Bản thân công dân":
                rows.insert(0, (BAN_THAN_LABEL, "Chưa có nội dung khai"))
    can_open = kiemsoat.has(rights.cn_chung_tu(code, data.get("Mẫu đơn")))
    return dict(title=views.NHAN.get(data.get("Mẫu đơn"), FORMS[code][0]),
                date=views.f_ngay(row["ngay_van_ban"]), number=display_value(row["so_van_ban"], masked),
                result=display_value(views.f_nhan(data.get(HISTORY_RESULT.get(code))), masked),
                ma_dot=row["ma_dot"],
                groups=[*groups, ("Thông tin văn bản nguồn", field_rows(dict(row), RECEIPT_META, masked))],
                receipt_id=row["id"] if can_open else None, attachment=can_open and row["has_file"],
                version=row["phien_ban"], superseded=row["superseded"], registration=code == "0103",
                section_order=3 if row["superseded"] else 0 if code == "0103" else 2,
                edit_url=edit_url(code, row["id"], row["ma_dot"], data.get("Mẫu đơn"))
                if can_open and not row["superseded"] else None)


def record(db, table, ma_cd, order):
    return [dict(row) for row in db.execute(f"SELECT * FROM {table} WHERE ma_cd=? ORDER BY {order}", (ma_cd,))]


def legacy_entry(row, title, labels, masked, *, date_key=None, number_key=None):
    return dict(title=title, date=views.f_ngay(row.get(date_key)), number=display_value(row.get(number_key), masked),
                groups=[("", field_rows(row, labels, masked))], dot=views.f_ten_dot(row.get("ma_dot")), ma_dot=row.get("ma_dot"))


def details(db, citizen, role):
    ma_cd = citizen["ma_cd"]
    masked = role != "N1"
    health_only = role == "N3"
    sections = {key: dict(key=key, title=title, entries=[]) for key, title, _ in SECTIONS}
    by_code = {code: sections[key]["entries"] for key, _, codes in SECTIONS for code in codes}
    if health_only:
        by_code = {code: by_code[code] for code in HEALTH_CODES | {"0201", "0203"}}
    self_reports = 0
    sources = db.execute(
        "SELECT v.id,v.ma_cn,v.so_van_ban,v.ngay_van_ban,v.ngay_nhan,v.co_quan,v.chuc_danh,v.nguoi_ky,"
        "v.phien_ban,v.ten_tep,v.tep IS NOT NULL AS has_file,v.ma_dot,v.noi_dung,c.ban_chup,n.ten_nd AS nguoi_nhap,"
        "EXISTS (SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) AS superseded "
        "FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) JOIN NGUOIDUNG n USING(ma_nd) "
        "WHERE c.ma_cd=? ORDER BY superseded,v.ngay_van_ban DESC,v.id DESC", (ma_cd,),
    )
    for row in sources:
        code = row["ma_cn"]
        if code in ("0103", nhapnguon.SOURCE_CODE, nhapnguon.HEALTH_SOURCE) and role in ("N1", "N3"):
            snapshot = json.loads(row["ban_chup"])
            health = snapshot.get("tu_khai")
            if health:
                self_reports += 1
                groups = [(title, field_rows(health, {label: "Ngày khai" if key == "ngay_khai" else label
                                                     for key, label in fields.items()}, masked))
                          for title, fields in nhapnguon.HEALTH_GROUPS.items()]
                photo_url = None
                if snapshot.get("anh_4x6"):
                    photo_url = url_for("m02.anh_tu_khai", ident=row["id"], ma_cd=ma_cd)
                sections["suc-khoe"]["entries"].append(dict(
                    title="Tự khai sức khỏe đã nộp", date=views.f_ngay(health.get("Ngày khai tự khai")),
                    dot=views.f_ten_dot(row["ma_dot"]), ma_dot=row["ma_dot"],
                    groups=groups, photo_url=photo_url,
                    screening_dot=row["ma_dot"] if kiemsoat.has("02.02.02") else None))
        if code in by_code:
            by_code[code].append(receipt_entry(row, masked))
        elif code in (nhapnguon.SOURCE_CODE, nhapnguon.HEALTH_SOURCE):
            file = json.loads(row["ban_chup"])
            if not health_only and code == nhapnguon.SOURCE_CODE:
                bio = file.get("ly_lich", {})
                groups = [("Phiếu lý lịch", field_rows(bio, BIOGRAPHY, masked))]
                if role == "N1":
                    imported_person = {"ho_ten": "Họ và tên", **PERSON, "ma_thon": "Mã thôn trong tệp"}
                    groups.insert(0, ("Thông tin công dân trong tệp", field_rows(file.get("ho_so", {}), imported_person)))
                for prefix, relationship in nhapnguon.FAMILY:
                    groups.append((relationship, field_rows({key: bio.get(f"{prefix}_{key}") for key in RELATIVE}, RELATIVE, masked)))
                sections["ly-lich"]["entries"].append(dict(
                    title="Lý lịch trong bộ hồ sơ Excel", date=views.f_ngay(row["ngay_nhan"]), groups=groups,
                    section_order=3, original_import=True,
                    import_id=row["id"] if kiemsoat.has("01.01.01") else None))

    if not health_only:
        biographies = record(db, "LYLICH", ma_cd, "ngay_khai DESC")
        registration_saved = any(entry.get("edit_url") for entry in by_code["0103"])
        if kiemsoat.has("01.01.03"):
            sections["ly-lich"]["edit_url"] = url_for("m01.sua_ly_lich", ma_cd=ma_cd)
            sections["ly-lich"]["has_biography"] = bool(biographies or registration_saved)
        for bio in biographies:
            relatives = db.execute(
                "SELECT stt,ho_ten_tn,quan_he,nam_sinh_tn,nghe_nghiep_tn,tinh_hinh_kt_ct FROM CT_LYLICH WHERE ma_ll=? ORDER BY stt",
                (bio["ma_ll"],),
            ).fetchall()
            entry = legacy_entry(bio, "Lý lịch trong hồ sơ", BIOGRAPHY, masked, date_key="ngay_khai")
            entry["section_order"] = 1
            if not bio["qua_trinh_ban_than"]:
                entry["groups"][0][1].append((BAN_THAN_LABEL, "Chưa có nội dung khai"))
            entry["relatives"] = [[display_value(value, masked) for value in relative] for relative in relatives]
            sections["ly-lich"]["entries"].append(entry)
        for cert in record(db, "GIAYCHUNGNHAN", ma_cd, "ngay_cap DESC"):
            entry = legacy_entry(cert, "Giấy chứng nhận đăng ký", CERTIFICATE, masked, date_key="ngay_cap", number_key="so_gcn")
            entry["certificate"] = kiemsoat.has("01.01.03")
            sections["ly-lich"]["entries"].append(entry)
        sections["ly-lich"]["entries"].sort(key=lambda entry: entry.get("section_order", 2))
        for table, title, extra in (("DONTAMHOAN", "Đơn xin tạm hoãn gọi nhập ngũ", {"ly_do": "Lý do", "giay_to_kem": "Giấy tờ kèm theo"}),
                                    ("DONTINHNGUYEN", "Đơn tình nguyện nhập ngũ", {"hoan_canh": "Hoàn cảnh", "tinh_trang_sk": "Tình trạng sức khỏe"})):
            for row in record(db, table, ma_cd, "ngay_don DESC"):
                labels = {"ma_don": "Số đơn", "ngay_don": "Ngày đơn", "kinh_gui": "Kính gửi", **extra}
                sections["don"]["entries"].append(legacy_entry(row, title, labels, masked, date_key="ngay_don", number_key="ma_don"))
        for key, table, order, title, labels, date_key, number_key in (
            ("giay-trieu-tap", "GIAYTRIEUTAP", "ngay_ky DESC", "Giấy triệu tập lưu sẵn", SUMMONS, "ngay_ky", "so_giay"),
            ("xet-duyet", "XETDUYET", "ma_dot DESC", "Kết quả xét duyệt", REVIEW, "ngay_xet", "so_qd_ds_tinh"),
            ("lenh-goi", "LENHGOI", "ngay_ky DESC", "Lệnh gọi nhập ngũ", ORDER, "ngay_ky", "so_lenh"),
            ("bien-dong", "BIENDONG", "ngay_bd DESC", "Biến động đăng ký", CHANGE, "ngay_bd", None),
        ):
            for row in record(db, table, ma_cd, order):
                entry = legacy_entry(row, title, labels, masked, date_key=date_key, number_key=number_key)
                if table == "GIAYTRIEUTAP":
                    permission = next((rights.cn_chung_tu(code) for code, kind in SUMMONS_TYPES.items()
                                       if kind == row["loai_giay"]), None)
                    if permission and kiemsoat.has(permission):
                        entry["preview_url"] = url_for("printing.mb02", so_giay=row["so_giay"], xem=1)
                sections[key]["entries"].append(entry)

    for row in record(db, "PHIEUSUCKHOE", ma_cd, "ma_dot DESC"):
        entry = legacy_entry(row, "Phiếu sức khỏe trong hồ sơ", HEALTH, masked, date_key="ngay_ket_luan")
        scores = db.execute(
            "SELECT ten_ctsk,diem,ly_do,nguoi_kham FROM CT_PHIEUSUCKHOE JOIN CHITIEUSK USING(ma_ctsk) "
            "WHERE ma_phieu=? ORDER BY ma_ctsk", (row["ma_phieu"],),
        ).fetchall()
        entry["scores"] = [[display_value(value, masked) for value in score] for score in scores]
        sections["suc-khoe"]["entries"].append(entry)

    health_count = len(sections["suc-khoe"]["entries"]) - self_reports
    if health_only:
        shown = [sections[key] for key in ("suc-khoe", "giay-trieu-tap")]
        counts = [("Bản ghi sức khỏe", health_count), ("Tự khai đã nộp", self_reports)]
    else:
        shown = list(sections.values())
        counts = [("Đơn đã nhận", len(sections["don"]["entries"])), ("Bản ghi sức khỏe", health_count),
                  ("Bản ghi xét duyệt", len(sections["xet-duyet"]["entries"])),
                  ("Lệnh gọi và giao nhận", len(sections["lenh-goi"]["entries"]))]
    person_labels = {**PERSON, "so_cccd": "CCCD (4 số cuối)"} if masked else PERSON
    return shown, field_rows(dict(citizen), person_labels, masked), counts
