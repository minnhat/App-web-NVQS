"""Ghi kết quả nghiệp vụ vào đúng bảng của từ điển dữ liệu (chương 3, Bảng 4.6).

Chứng từ nguồn (văn bản, bản chụp, phiên bản) lưu ở CHUNGTU; kết quả đã xác nhận ghi vào bảng B tương ứng:
02.02.01, 02.02.03 → B06 GIAYTRIEUTAP; 02.02.02, 02.02.04, 02.02.05 → B12, B12.1; 03.03.04 → B07;
01.03.01 → B11; 03.03.01 → B10; 03.03.02, 03.03.03, 03.03.05, 04.04.01 → B13; 04.04.02, 04.04.03 → B14.
Người lập (ma_nd, ten_nd) lấy từ phiên đăng nhập (KS11).
"""
import re

import core
from backend import screening
from backend.bieumau import POLITICAL_RESULT, SCREENING_RESULT

SUMMONS_TYPES = {"0102": "DANG_KY", "0201": "SO_TUYEN", "0203": "KHAM_SK"}
MAX_SO = 20   # so_giay, so_lenh, so_qd_*: CHAR(20)
PROPOSAL = {"Tạm hoãn": "TAM_HOAN", "Miễn": "MIEN"}
POLITICAL = {"Đạt": "DAT", "Không đạt": "KHONG_DAT"}
RECHECK = {"Đạt": "DAT", "Trả về": "TRA_VE"}
HANDOVER = {"Đã giao nhận": "DA_GIAO", "Trả về": "TRA_VE"}
DEFERMENT_CASE = "Trường hợp tạm hoãn"
LAB_FIELDS = 11   # 11 trường đầu của phiếu khám là xét nghiệm cận lâm sàng
SPECIALTIES = ("Thể lực", "Mắt", "Tai mũi họng", "Răng hàm mặt", "Nội khoa", "Thần kinh", "Tâm thần",
               "Ngoại khoa", "Da liễu", "Sản phụ khoa")
# B04 gộp thần kinh và tâm thần thành một chỉ tiêu
SPECIALTY_ALIAS = {"Thần kinh": "Tâm thần kinh", "Tâm thần": "Tâm thần kinh"}


def deferment_cases(db):
    """Nhãn trường hợp tạm hoãn (B03, Điều 41) hiển thị cho người dùng → ma_th."""
    return {f"{row['can_cu']}: {row['noi_dung']}": row["ma_th"] for row in db.execute(
        "SELECT ma_th,can_cu,noi_dung FROM TRUONGHOP WHERE loai_th='TAM_HOAN' ORDER BY ma_th")}


def _number(value, what):
    value = (value or "").strip()
    if len(value) > MAX_SO:
        raise ValueError(f"{what} tối đa {MAX_SO} ký tự.")
    return value


def _when(value):
    moment = core.parse_datetime(value)
    if not moment:
        raise ValueError("Thời gian có mặt chưa hợp lệ.")
    return moment.strftime("%Y-%m-%d %H:%M:%S")


def prepare(db, code, mode, data, prev_data):
    """Trước khi lưu chứng từ: giữ mã bản ghi bảng B qua các phiên bản (đơn B10, B11)."""
    if code != "0301":
        return
    table = "DONTAMHOAN" if mode == "MB05" else "DONTINHNGUYEN"
    data["_ma_don"] = (prev_data or {}).get("_ma_don") or core.next_id(
        db, table, "ma_don", "DTH" if mode == "MB05" else "DTN", 4)
    if mode == "MB05" and data.get(DEFERMENT_CASE) not in deferment_cases(db):
        raise ValueError("Chọn trường hợp tạm hoãn theo Điều 41.")


def write(db, user, code, dot, ids, meta, data, prev_meta=None, prev_data=None, members_before=()):
    """Sau khi lưu chứng từ: ghi kết quả vào bảng B. Lỗi ràng buộc làm hủy cả giao dịch."""
    stamp = (user["ma_nd"], user["ten_nd"])
    prev_data = prev_data or {}
    if code in SUMMONS_TYPES:
        if "_giay_trieu_tap_luu_san" not in data:   # giấy lưu sẵn đã có trong B06
            _summons(db, stamp, code, dot, ids[0], meta, data)
    elif code == "0202":
        _screening(db, stamp, dot, ids[0], meta, data)
    elif code == "0204":
        _exam(db, stamp, dot, ids[0], meta, data, bool(prev_meta))
    elif code == "0205":
        _recheck(db, stamp, dot, ids[0], data)
    elif code == "0301":
        _application(db, stamp, dot, ids[0], meta, data)
    elif code == "0302":
        _proposal(db, stamp, dot, ids[0], data)
    elif code == "0303":
        _decision(db, stamp, dot, ids[0], meta, data)
    elif code == "0304":
        _verification(db, user, ids[0], meta, data)
    elif code == "0305":
        _review(db, stamp, dot, ids[0], meta, data)
    elif code == "0401":
        _approved(db, stamp, dot, ids, meta, data, members_before)
    elif code in ("0402", "0404"):
        _order(db, stamp, code, dot, ids[0], meta, data, prev_meta)
    elif code == "0403":
        _handover(db, stamp, dot, ids[0], data)


# ------------------------------------------------------------------ B06
def _summons(db, stamp, code, dot, cid, meta, data):
    kind = SUMMONS_TYPES[code]
    period = None if kind == "DANG_KY" else dot   # B06.ma_dot: NULL với triệu tập đăng ký
    values = (_number(meta["so_van_ban"], "Số giấy triệu tập"), meta["ngay_van_ban"], meta["nguoi_ky"][:60],
              _when(data["Thời gian có mặt"]), data["Địa điểm"][:150], *stamp)
    found = db.execute("SELECT so_giay FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay=? AND ma_dot IS ?",
                       (cid, kind, period)).fetchone()
    if found:
        db.execute("UPDATE GIAYTRIEUTAP SET so_giay=?,ngay_ky=?,nguoi_ky=?,thoi_gian_co_mat=?,dia_diem=?,"
                   "ma_nd=?,ten_nd=? WHERE so_giay=?", (*values, found[0]))
    else:
        db.execute("INSERT INTO GIAYTRIEUTAP(so_giay,ngay_ky,nguoi_ky,thoi_gian_co_mat,dia_diem,ma_nd,ten_nd,"
                   "loai_giay,ma_cd,ma_dot) VALUES (?,?,?,?,?,?,?,?,?,?)", (*values, kind, cid, period))


# ------------------------------------------------------------------ B12, B12.1
def health_card(db, stamp, dot, cid, declared=None):
    """Phiếu sức khỏe của công dân trong đợt; lập mới khi tiếp nhận lần đầu."""
    row = db.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot=?", (cid, dot)).fetchone()
    if row:
        return row
    ident = core.next_id(db, "PHIEUSUCKHOE", "ma_phieu", "PSK", 5)
    db.execute("INSERT INTO PHIEUSUCKHOE(ma_phieu,ma_cd,ma_dot,ngay_khai,ma_nd,ten_nd) VALUES (?,?,?,?,?,?)",
               (ident, cid, dot, declared or core.today().isoformat(), *stamp))
    return db.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_phieu=?", (ident,)).fetchone()


def _day_in(text):
    found = re.search(r"\d{4}-\d{2}-\d{2}", text or "")
    return found.group(0) if found and core.parse_date(found.group(0)) else None


def self_report(db, stamp, dot, cid, report):
    """02.02.02 phần tự khai (MB07 phần I): ngày khai, tiền sử bệnh."""
    card = health_card(db, stamp, dot, cid, _day_in(report.get("Ngày khai tự khai")))
    db.execute("UPDATE PHIEUSUCKHOE SET ngay_khai=?,tien_su_gd=?,tien_su_bt=? WHERE ma_phieu=?",
               (_day_in(report.get("Ngày khai tự khai")) or card["ngay_khai"],
                (report.get("Tiền sử gia đình") or "")[:300] or None,
                (report.get("Tiền sử bản thân") or "")[:300] or None, card["ma_phieu"]))


def _locked(card):
    if card["da_chot"]:
        raise ValueError("Kết quả khám đã chốt, không sửa phiếu sức khỏe (KS06).")


def _screening(db, stamp, dot, cid, meta, data):
    card = health_card(db, stamp, dot, cid, _day_in(data.get("Người khai và ngày khai")) or meta["ngay_van_ban"])
    _locked(card)
    db.execute("UPDATE PHIEUSUCKHOE SET kl_so_tuyen=?,tien_su_gd=COALESCE(?,tien_su_gd),"
               "tien_su_bt=COALESCE(?,tien_su_bt),ma_nd=?,ten_nd=? WHERE ma_phieu=?",
               (screening.result_code(data[SCREENING_RESULT]), (data.get("Tiền sử gia đình") or "")[:300] or None,
                (data.get("Tiền sử bản thân") or "")[:300] or None, *stamp, card["ma_phieu"]))


def _numbers(text):
    return [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", text or "")]


def _exam(db, stamp, dot, cid, meta, data, correction):
    card = health_card(db, stamp, dot, cid, meta["ngay_van_ban"])
    if card["da_chot"]:
        if correction:
            return   # Bảng 4.6: đính chính lưu thành phiên bản chứng từ, không ghi đè kết luận gốc đã chốt
        _locked(card)
    body = _numbers(data.get("Chiều cao, cân nặng, BMI và vòng ngực"))
    height = int(body[0]) if body and 100 <= body[0] <= 250 else None
    weight = body[1] if len(body) > 1 and body[1] > 0 else None
    chest = int(body[3]) if len(body) > 3 else None
    vitals = data.get("Mạch và huyết áp") or ""
    pressure = re.search(r"\d{2,3}/\d{2,3}", vitals)
    pulse = _numbers(vitals.replace(pressure.group(0), "") if pressure else vitals)
    fields = list(data)
    labs = "; ".join(f"{name}: {data[name]}" for name in fields[:LAB_FIELDS] if data.get(name))
    grade = int(data["Phân loại theo kết luận"])
    catalog = {row["ten_ctsk"]: row["ma_ctsk"] for row in db.execute("SELECT * FROM CHITIEUSK")}
    details = {}
    for name in SPECIALTIES:
        score = (data.get(f"{name} · Điểm") or "").strip()
        code = catalog.get(SPECIALTY_ALIAS.get(name, name))
        if not code or not re.fullmatch(r"[1-6]", score):
            continue
        reason = (data.get(f"{name} · Lý do và kết quả") or "").strip()
        doctor = (data.get(f"{name} · Bác sĩ, y sĩ khám") or "").strip() or meta["nguoi_ky"]
        old = details.get(code)
        if old:   # hai chuyên khoa cùng một chỉ tiêu B04: giữ điểm cao hơn, nối lý do
            reason = "; ".join(r for r in (old[1], reason) if r)
            doctor = old[2] if old[0] >= int(score) else doctor
            score = str(max(old[0], int(score)))
        details[code] = (int(score), reason[:200] or None, doctor[:60])
    db.execute("DELETE FROM CT_PHIEUSUCKHOE WHERE ma_phieu=?", (card["ma_phieu"],))
    db.executemany("INSERT INTO CT_PHIEUSUCKHOE VALUES (?,?,?,?,?)",
                   [(card["ma_phieu"], code, *row) for code, row in details.items()])
    db.execute("UPDATE PHIEUSUCKHOE SET ket_qua_cls=?,chieu_cao=?,can_nang=?,vong_nguc=?,mach=?,huyet_ap=?,"
               "phan_loai_sk=?,ngay_ket_luan=?,nguoi_ket_luan=?,ma_nd=?,ten_nd=? WHERE ma_phieu=?",
               (labs[:1000] or None, height, weight, chest, int(pulse[0]) if pulse else None,
                pressure.group(0) if pressure else None, grade, meta["ngay_van_ban"], meta["nguoi_ky"][:60],
                *stamp, card["ma_phieu"]))
    # KS06: chốt kết quả và lưu mã kiểm tra toàn vẹn
    db.execute("UPDATE PHIEUSUCKHOE SET da_chot=1 WHERE ma_phieu=?", (card["ma_phieu"],))
    db.execute("UPDATE PHIEUSUCKHOE SET ma_kiem_tra=? WHERE ma_phieu=?",
               (core.ma_kiem_tra_psk(db, card["ma_phieu"]), card["ma_phieu"]))


def returned_citizen(db, stamp, dot, cid):
    """Bảng 5.4 (02.05, 04.03): bị trả về sau phúc tra thì lệnh ghi TRA_VE, công dân về diện đã đăng ký."""
    db.execute("UPDATE LENHGOI SET kq_giao_nhan='TRA_VE',ma_nd=?,ten_nd=? WHERE ma_cd=? AND ma_dot=? "
               "AND COALESCE(kq_giao_nhan,'')<>'TRA_VE' "
               "AND NOT EXISTS (SELECT 1 FROM LENHGOI n WHERE n.so_lenh_thay=LENHGOI.so_lenh)", (*stamp, cid, dot))
    db.execute("UPDATE CONGDAN SET tinh_trang='DA_DK',nam_nhap_ngu=NULL,don_vi_nhap_ngu=NULL "
               "WHERE ma_cd=? AND tinh_trang IN ('DA_NHAP_NGU','DU_DK')", (cid,))


def _recheck(db, stamp, dot, cid, data):
    card = db.execute("SELECT ma_phieu FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot=? AND da_chot=1",
                      (cid, dot)).fetchone()
    if not card:
        raise ValueError("Chưa có kết quả khám đã chốt trong đợt để ghi phúc tra.")
    result = RECHECK[data["Kết luận phúc tra"]]
    db.execute("UPDATE PHIEUSUCKHOE SET kq_phuc_tra=? WHERE ma_phieu=?", (result, card["ma_phieu"]))
    if result == "TRA_VE":
        returned_citizen(db, stamp, dot, cid)


# ------------------------------------------------------------------ B10, B11
def _application(db, stamp, dot, cid, meta, data):
    ident = data["_ma_don"]
    if data["Mẫu đơn"] == "MB05":
        case = deferment_cases(db)[data[DEFERMENT_CASE]]
        values = (cid, dot, case, meta["ngay_van_ban"], data["Kính gửi"][:100], data["Lý do hoặc nguyện vọng"][:500],
                  (data.get("Tài liệu kèm theo") or "")[:300] or None, *stamp)
        sql = ("UPDATE DONTAMHOAN SET ma_cd=?,ma_dot=?,ma_th=?,ngay_don=?,kinh_gui=?,ly_do=?,giay_to_kem=?,"
               "ma_nd=?,ten_nd=? WHERE ma_don=?")
        insert = "INSERT INTO DONTAMHOAN(ma_cd,ma_dot,ma_th,ngay_don,kinh_gui,ly_do,giay_to_kem,ma_nd,ten_nd,ma_don)"
    else:
        values = (cid, dot, meta["ngay_van_ban"], data["Kính gửi"][:100],
                  (data.get("Sức khỏe hiện tại") or "")[:100] or None,
                  (data.get("Hoàn cảnh gia đình") or "")[:500] or None, *stamp)
        sql = ("UPDATE DONTINHNGUYEN SET ma_cd=?,ma_dot=?,ngay_don=?,kinh_gui=?,tinh_trang_sk=?,hoan_canh=?,"
               "ma_nd=?,ten_nd=? WHERE ma_don=?")
        insert = "INSERT INTO DONTINHNGUYEN(ma_cd,ma_dot,ngay_don,kinh_gui,tinh_trang_sk,hoan_canh,ma_nd,ten_nd,ma_don)"
    if not db.execute(sql, (*values, ident)).rowcount:
        db.execute(insert + " VALUES (" + ",".join("?" * (len(values) + 1)) + ")", (*values, ident))


# ------------------------------------------------------------------ B13
def review_row(db, stamp, dot, cid):
    row = db.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (cid, dot)).fetchone()
    if row:
        return row["ma_xd"]
    ident = core.next_id(db, "XETDUYET", "ma_xd", "XD", 5)
    db.execute("INSERT INTO XETDUYET(ma_xd,ma_cd,ma_dot,ma_nd,ten_nd) VALUES (?,?,?,?,?)", (ident, cid, dot, *stamp))
    return ident


def _seal(db, stamp, ident, sql, params):
    """Cập nhật B13 kèm người lập và mã kiểm tra toàn vẹn (KS08, KS11)."""
    db.execute(f"UPDATE XETDUYET SET {sql},ma_nd=?,ten_nd=? WHERE ma_xd=?", (*params, *stamp, ident))
    db.execute("UPDATE XETDUYET SET ma_kiem_tra=? WHERE ma_xd=?", (core.ma_kiem_tra_xd(db, ident), ident))


def _case_of(db, dot, cid):
    row = db.execute("SELECT ma_th FROM DONTAMHOAN WHERE ma_cd=? AND ma_dot=? ORDER BY ngay_don DESC,ma_don DESC",
                     (cid, dot)).fetchone()
    return row[0] if row else None


def _proposal(db, stamp, dot, cid, data):
    kind = PROPOSAL[data["Đề nghị đã xác nhận"]]
    ident = review_row(db, stamp, dot, cid)
    # Bảng 4.6: đề nghị của Hội đồng chưa phải quyết định; quyết định cấp tỉnh ghi ở 03.03.03
    _seal(db, stamp, ident, "de_nghi_hd=?,ma_th=COALESCE(?,ma_th),tt_tam_hoan='HD_DE_NGHI',so_qd_th_mien=NULL",
          (kind, _case_of(db, dot, cid) if kind == "TAM_HOAN" else None))


def _decision(db, stamp, dot, cid, meta, data):
    ident = review_row(db, stamp, dot, cid)
    kind = PROPOSAL.get(data["Nội dung quyết định"])
    if kind:
        _seal(db, stamp, ident, "de_nghi_hd=?,ma_th=COALESCE(ma_th,?),so_qd_th_mien=?,tt_tam_hoan='TINH_QD'",
              (kind, _case_of(db, dot, cid) if kind == "TAM_HOAN" else None,
               _number(meta["so_van_ban"], "Số quyết định")))
    else:   # không chấp thuận hoặc hủy quyết định trước: không còn quyết định tạm hoãn, miễn hiệu lực
        _seal(db, stamp, ident, "so_qd_th_mien=NULL,tt_tam_hoan=NULL", ())


def _review(db, stamp, dot, cid, meta, data):
    ident = review_row(db, stamp, dot, cid)
    eligible = data["Kết quả đã xác nhận"] == "Đủ điều kiện"
    _seal(db, stamp, ident, "ngay_xet=?,du_dieu_kien=?,ly_do_khong_du=?,tt_xet_duyet='HD_THONG_QUA'"
          + ("" if eligible else ",dien_goi=NULL"),
          (meta["ngay_van_ban"], int(eligible), None if eligible else data["Nội dung biên bản"][:300]))


def _approved(db, stamp, dot, ids, meta, data, members_before):
    number = _number(meta["so_van_ban"], "Số văn bản phê duyệt")
    kinds = data.get("_dien_goi") or {}
    for cid in ids:
        # B13.dien_goi chỉ ghi khi Hội đồng đã xác nhận đủ điều kiện; người lệch giữ ở văn bản để đối chiếu
        _seal(db, stamp, review_row(db, stamp, dot, cid),
              "so_qd_ds_tinh=?,tt_xet_duyet='TINH_PD',dien_goi=CASE WHEN du_dieu_kien=1 THEN ? END",
              (number, kinds.get(cid)))
    for cid in set(members_before) - set(ids):   # phiên bản danh sách mới không còn công dân này
        row = db.execute("SELECT ma_xd,du_dieu_kien FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (cid, dot)).fetchone()
        if row:
            _seal(db, stamp, row["ma_xd"], "so_qd_ds_tinh=NULL,dien_goi=NULL,tt_xet_duyet=?",
                  ("HD_THONG_QUA" if row["du_dieu_kien"] is not None else None,))


# ------------------------------------------------------------------ B07
def _verification(db, user, cid, meta, data):
    if not db.execute("SELECT 1 FROM LYLICH WHERE ma_cd=?", (cid,)).fetchone():
        raise ValueError("Công dân chưa có lý lịch NVQS (đăng ký lần đầu) để ghi kết quả xác minh.")
    # Hệ thống không tự đánh giá chính trị: ghi nhận xét, kết luận của Công an cấp xã (mục IV MB03)
    db.execute("UPDATE LYLICH SET nhan_xet_xa=?,ngay_nhan_xet=?,kl_chinh_tri=?,nguoi_nhan_xet=?,ma_nd_xm=? "
               "WHERE ma_cd=?", (data["Nội dung xác nhận"][:500], meta["ngay_van_ban"],
                                POLITICAL.get(data.get(POLITICAL_RESULT)), meta["nguoi_ky"][:50],
                                user["ma_nd"], cid))


# ------------------------------------------------------------------ B14
def _order(db, stamp, code, dot, cid, meta, data, prev_meta):
    number = _number(meta["so_van_ban"], "Số lệnh")
    values = (number, meta["ngay_van_ban"], meta["nguoi_ky"][:60], _when(data["Thời gian có mặt"]),
              data["Địa điểm"][:150], *stamp)
    if prev_meta and db.execute("SELECT 1 FROM LENHGOI WHERE so_lenh=?", (prev_meta["so_van_ban"],)).fetchone():
        db.execute("UPDATE LENHGOI SET so_lenh=?,ngay_ky=?,nguoi_ky=?,thoi_gian_co_mat=?,dia_diem=?,ma_nd=?,ten_nd=? "
                   "WHERE so_lenh=?", (*values, prev_meta["so_van_ban"]))
        return
    replaced = data["Số lệnh liên quan"] if code == "0404" else None
    db.execute("INSERT INTO LENHGOI(so_lenh,ngay_ky,nguoi_ky,thoi_gian_co_mat,dia_diem,ma_nd,ten_nd,ma_cd,ma_dot,"
               "so_lenh_thay) VALUES (?,?,?,?,?,?,?,?,?,?)", (*values, cid, dot, replaced))


def _handover(db, stamp, dot, cid, data):
    result = HANDOVER.get(data["Tình trạng xác nhận"])
    if not result:
        return   # tình trạng phục vụ (tiếp tục, gia hạn, xuất ngũ) theo chứng từ, B14 không có trường tương ứng
    updated = db.execute(
        "UPDATE LENHGOI SET kq_giao_nhan=?,ngay_giao_nhan=?,don_vi_nhan=COALESCE(?,don_vi_nhan),co_mat=?,ma_nd=?,"
        "ten_nd=? WHERE so_lenh=? AND ma_cd=? AND ma_dot=?",
        (result, data["Ngày sự kiện"], (data.get("Đơn vị nhận") or "")[:100] or None, 1, *stamp,
         data["Số lệnh liên quan"], cid, dot)).rowcount
    if not updated:
        raise ValueError("Chọn lệnh gọi đã lưu của công dân trong đợt để ghi kết quả giao nhận.")
    if result == "TRA_VE":
        returned_citizen(db, stamp, dot, cid)
