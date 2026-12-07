"""M06 – Quản trị (N4): 00.01 – 00.07 (KS01, KS02, KS04, KS06, KS08, KS13)."""
from __future__ import annotations

import json
import re
import secrets
import sqlite3
import time
from datetime import datetime
from pathlib import Path

from flask import Blueprint, abort, current_app, flash, g, redirect, request, url_for

from backend import core
from backend import giaodien
from backend import rights
from backend import views
from backend.kiemsoat import form_str, get_db, log, need, page

bp = Blueprint("m06", __name__, url_prefix="/quan-tri")

MA_ND_RE = re.compile(r"ND[0-9]{2,8}")
TDN_RE = re.compile(r"[a-z0-9_.]{3,30}")
SDT_RE = re.compile(r"[0-9]{9,15}")
BACKUP_RE = re.compile(r"nvqs_[0-9]{8}_[0-9]{6}\.db")
GIOI_HAN_NHAT_KY = 300


def _mat_khau_tam() -> str:
    """Mật khẩu tạm đạt chính sách; người dùng bắt buộc đổi ở lần đăng nhập sau."""
    return "Tm@" + secrets.token_hex(4) + "9a"


# ---------------------------------------------------------------- 00.01
@bp.route("/tai-khoan", methods=["GET", "POST"])
@need("00.01")
def f0001():
    db = get_db()
    if request.method == "POST":
        hanh_dong = form_str("hanh_dong")
        mk_tam = None
        if hanh_dong == "them":
            mk_tam = _them_tai_khoan(db)
        elif hanh_dong == "sua":
            _sua_thong_tin_tai_khoan(db)
        elif hanh_dong in ("khoa", "mo", "dat_lai"):
            mk_tam = _cap_nhat_tai_khoan(db, form_str("ma_nd"), hanh_dong)
        if mk_tam is None:
            return redirect(url_for("m06.f0001"))
        # Mật khẩu tạm chỉ hiển thị một lần trong trang trả về, không đưa vào phiên (cookie)
        return _trang_tai_khoan(db, mk_tam)
    return _trang_tai_khoan(db, None)


def _trang_tai_khoan(db, mk_tam):
    users = db.execute("SELECT n.*, h.ten_nhom FROM NGUOIDUNG n JOIN NHOMNGUOIDUNG h "
                       "ON h.ma_nhom=n.ma_nhom ORDER BY n.ma_nd").fetchall()
    nhom = db.execute("SELECT * FROM NHOMNGUOIDUNG ORDER BY ma_nhom").fetchall()
    return page("m06/f0001.html", users=users, nhom=nhom, mk_tam=mk_tam, mo_ta_vai_tro=MO_TA_VAI_TRO)


def _sua_thong_tin_tai_khoan(db):
    ident = form_str("ma_nd")
    data = {name: form_str(name) for name in ("ten_nd", "chucvu", "sdt")}
    if not (0 < len(data["ten_nd"]) <= 50 and 0 < len(data["chucvu"]) <= 50 and SDT_RE.fullmatch(data["sdt"])):
        flash("Cần nhập họ tên, chức vụ và số điện thoại hợp lệ.", "loi")
        return
    db.execute("BEGIN IMMEDIATE")
    if not db.execute("UPDATE NGUOIDUNG SET ten_nd=?,chucvu=?,sdt=? WHERE ma_nd=?",
                      (*data.values(), ident)).rowcount:
        db.rollback()
        flash("Không có tài khoản này.", "loi")
        return
    log("Sửa", "NGUOIDUNG", {"ma_nd": ident, "noi_dung": "Cập nhật thông tin tài khoản"})
    db.commit()
    flash("Đã cập nhật thông tin tài khoản.", "ok")


def _them_tai_khoan(db):
    data = {k: form_str(k) for k in ("ma_nd", "ten_nd", "tendangnhap", "sdt", "chucvu", "ma_nhom")}
    if not data["ma_nd"]:   # người dùng không cần biết mã nội bộ: tự sinh ND kế tiếp
        data["ma_nd"] = core.next_id(db, "NGUOIDUNG", "ma_nd", "ND", 2)
    loi = []
    if not MA_ND_RE.fullmatch(data["ma_nd"]):
        loi.append("Mã người dùng dạng ND + chữ số (vd ND05).")
    if not TDN_RE.fullmatch(data["tendangnhap"]):
        loi.append("Tên đăng nhập 3–30 ký tự: chữ thường, số, dấu chấm, gạch dưới.")
    if not SDT_RE.fullmatch(data["sdt"]):
        loi.append("Số điện thoại 9–15 chữ số.")
    if not data["ten_nd"] or not data["chucvu"]:
        loi.append("Thiếu tên hoặc chức vụ.")
    if not db.execute("SELECT 1 FROM NHOMNGUOIDUNG WHERE ma_nhom=?", (data["ma_nhom"],)).fetchone():
        loi.append("Nhóm người dùng không hợp lệ.")
    if db.execute("SELECT 1 FROM NGUOIDUNG WHERE tendangnhap=?", (data["tendangnhap"],)).fetchone():
        loi.append(f"Tên đăng nhập “{data['tendangnhap']}” đã có người dùng, hãy chọn tên khác.")
    elif db.execute("SELECT 1 FROM NGUOIDUNG WHERE ma_nd=?", (data["ma_nd"],)).fetchone():
        loi.append("Mã người dùng này đã có; để trống để hệ thống tự cấp.")
    if loi:
        for e in loi:
            flash(e, "loi")
        return None
    mk = _mat_khau_tam()
    db.execute("INSERT INTO NGUOIDUNG VALUES (?,?,?,?,?,?,'Hoạt động',0,NULL,NULL,?)",
               (data["ma_nd"], data["ten_nd"], data["tendangnhap"], core.hash_pw(mk), data["sdt"],
                data["chucvu"], data["ma_nhom"]))
    log("Thêm", "NGUOIDUNG", {"ma_nd": data["ma_nd"], "tendangnhap": data["tendangnhap"],
                              "ma_nhom": data["ma_nhom"]})
    db.commit()
    return {"tendangnhap": data["tendangnhap"], "ten_nd": data["ten_nd"], "mat_khau": mk, "viec": "Đã tạo tài khoản cho"}


def _cap_nhat_tai_khoan(db, ma_nd: str, hanh_dong: str):
    u = db.execute("SELECT * FROM NGUOIDUNG WHERE ma_nd=?", (ma_nd,)).fetchone()
    if u is None:
        flash("Không có người dùng này.", "loi")
        return None
    if hanh_dong == "khoa" and ma_nd == g.user["ma_nd"]:
        flash("Bạn không thể tự khóa tài khoản mình đang dùng.", "loi")
        return None
    if hanh_dong == "khoa":
        db.execute("UPDATE NGUOIDUNG SET tinhtrang='Khóa' WHERE ma_nd=?", (ma_nd,))
        log("Sửa", "NGUOIDUNG", {"ma_nd": ma_nd, "tinhtrang_truoc": u["tinhtrang"], "tinhtrang_sau": "Khóa"})
        flash(f"Đã khóa tài khoản của {u['ten_nd']}. Người này không đăng nhập được cho đến khi mở lại.", "ok")
    elif hanh_dong == "mo":
        db.execute("UPDATE NGUOIDUNG SET tinhtrang='Hoạt động', solansai=0, tg_khoa=NULL WHERE ma_nd=?", (ma_nd,))
        log("Sửa", "NGUOIDUNG", {"ma_nd": ma_nd, "tinhtrang_truoc": u["tinhtrang"], "tinhtrang_sau": "Hoạt động",
                                 "solansai_truoc": u["solansai"], "solansai_sau": 0})
        flash(f"Đã mở lại tài khoản của {u['ten_nd']}.", "ok")
    else:
        mk = _mat_khau_tam()
        db.execute("UPDATE NGUOIDUNG SET matkhau=?, ngaydoimk=NULL, solansai=0, tg_khoa=NULL WHERE ma_nd=?",
                   (core.hash_pw(mk), ma_nd))
        log("Sửa", "NGUOIDUNG", {"ma_nd": ma_nd, "noi_dung": "Đặt lại mật khẩu, bắt đổi ở lần đăng nhập sau"})
        db.commit()
        return {"tendangnhap": u["tendangnhap"], "ten_nd": u["ten_nd"], "mat_khau": mk, "viec": "Đã đặt lại mật khẩu cho"}
    db.commit()
    return None


# ---------------------------------------------------------------- 00.02
@bp.route("/phan-quyen", methods=["GET", "POST"])
@need("00.02")
def f0002():
    db = get_db()
    nhom = db.execute("SELECT * FROM NHOMNGUOIDUNG ORDER BY ma_nhom").fetchall()
    if request.method == "POST" and form_str("hanh_dong") == "luu":
        return _luu_vai_tro(db, form_str("ma_nhom"), set(request.form.getlist("quyen")))
    if request.method == "POST":
        ma_nhom, ma_quyen = form_str("ma_nhom"), form_str("ma_quyen")
        ton_tai = (db.execute("SELECT 1 FROM NHOMNGUOIDUNG WHERE ma_nhom=?", (ma_nhom,)).fetchone()
                   and db.execute("SELECT 1 FROM QUYEN WHERE ma_quyen=?", (ma_quyen,)).fetchone())
        if not ton_tai:
            flash("Nhóm hoặc quyền không hợp lệ.", "loi")
        elif ma_nhom == g.user["ma_nhom"] and ma_quyen == rights.ma_quyen("00.02"):
            flash(TU_KHOA_PHAN_QUYEN, "loi")
        else:
            co = db.execute("SELECT 1 FROM PHANQUYEN WHERE ma_nhom=? AND ma_quyen=?", (ma_nhom, ma_quyen)).fetchone()
            if co:
                db.execute("DELETE FROM PHANQUYEN WHERE ma_nhom=? AND ma_quyen=?", (ma_nhom, ma_quyen))
            else:
                db.execute("INSERT INTO PHANQUYEN VALUES (?,?)", (ma_nhom, ma_quyen))
            log("Sửa", "PHANQUYEN", {"ma_nhom": ma_nhom, "ma_quyen": ma_quyen,
                                     "truoc": "A" if co else "nA", "sau": "nA" if co else "A"})
            db.commit()
            ten_nhom = db.execute("SELECT ten_nhom FROM NHOMNGUOIDUNG WHERE ma_nhom=?", (ma_nhom,)).fetchone()[0]
            ten_cn = next((c.ten for c in rights.CHUC_NANG if c.ma_quyen == ma_quyen), "Tra cứu hồ sơ công dân")
            flash(f"Đã {'tắt' if co else 'bật'} “{ten_cn}” cho vai trò {ten_nhom}.", "ok")
        return redirect(url_for("m06.f0002", nhom=ma_nhom))
    quyen = db.execute("SELECT * FROM QUYEN ORDER BY CASE WHEN ma_quyen='QHS' THEN 1 ELSE 0 END, ma_quyen").fetchall()
    cap = {(r["ma_nhom"], r["ma_quyen"]) for r in db.execute("SELECT * FROM PHANQUYEN")}
    ma_nhom = request.args.get("nhom", "")
    chon = next((n for n in nhom if n["ma_nhom"] == ma_nhom), nhom[0] if nhom else None)
    return page("m06/f0002.html", nhom=nhom, chon=chon, cap=cap, nhom_quyen=_nhom_quyen(quyen),
                so_cap={n["ma_nhom"]: sum(1 for c in cap if c[0] == n["ma_nhom"]) for n in nhom}, tong=len(quyen),
                mo_ta=MO_TA_VAI_TRO, khoa_qp=rights.ma_quyen("00.02") if chon and chon["ma_nhom"] == g.user["ma_nhom"] else "")


TU_KHOA_PHAN_QUYEN = "Không tắt được “Phân quyền cho nhóm” của chính vai trò bạn đang dùng – bạn sẽ tự khóa mình khỏi trang này."
MO_TA_VAI_TRO = {
    "N1": "Lập danh sách, giấy triệu tập, hồ sơ đăng ký, lệnh gọi nhập ngũ và báo cáo",
    "N2": "Xét đề nghị tạm hoãn, miễn; xác minh chính trị; xét duyệt và thông qua danh sách",
    "N3": "Ghi kết quả sơ tuyển, khám và phúc tra sức khỏe",
    "N4": "Quản lý tài khoản, phân quyền, nhật ký, danh mục, sao lưu",
}


def _nhom_quyen(quyen) -> list[dict]:
    """Quyền chia theo phân hệ để hiển thị: [{ma_nhom_cn, ten, ds: [{ma_quyen, ten}]}]; tra cứu hồ sơ ở nhóm "Chung"."""
    theo_quyen = {c.ma_quyen: c for c in rights.CHUC_NANG}
    nhom: dict[str, dict] = {}
    for q in quyen:
        cn = theo_quyen.get(q["ma_quyen"])
        khoa = cn.nhom_cn if cn else "zz"
        muc = nhom.setdefault(khoa, {"ma_nhom_cn": khoa if cn else "", "ten": giaodien.ten_nhom(khoa) if cn else "Chung",
                                     "ds": []})
        muc["ds"].append({"ma_quyen": q["ma_quyen"], "ten": cn.ten if cn else q["ten_quyen"]})
    return [nhom[k] for k in sorted(nhom, key=lambda k: ("1" if k == "00" else "0") + k)]


def _luu_vai_tro(db, ma_nhom: str, chon: set[str]):
    """Lưu toàn bộ chức năng của một vai trò: so với hiện tại, thêm/bớt phần khác, ghi nhật ký từng thay đổi."""
    if not db.execute("SELECT 1 FROM NHOMNGUOIDUNG WHERE ma_nhom=?", (ma_nhom,)).fetchone():
        flash("Vai trò không hợp lệ.", "loi")
        return redirect(url_for("m06.f0002"))
    hop_le = {r[0] for r in db.execute("SELECT ma_quyen FROM QUYEN")}
    chon &= hop_le
    hien = {r[0] for r in db.execute("SELECT ma_quyen FROM PHANQUYEN WHERE ma_nhom=?", (ma_nhom,))}
    qp = rights.ma_quyen("00.02")
    if ma_nhom == g.user["ma_nhom"] and qp in hien and qp not in chon:
        flash(TU_KHOA_PHAN_QUYEN, "loi")
        chon.add(qp)
    them, bot = sorted(chon - hien), sorted(hien - chon)
    for q in them:
        db.execute("INSERT INTO PHANQUYEN VALUES (?,?)", (ma_nhom, q))
        log("Sửa", "PHANQUYEN", {"ma_nhom": ma_nhom, "ma_quyen": q, "truoc": "nA", "sau": "A"})
    for q in bot:
        db.execute("DELETE FROM PHANQUYEN WHERE ma_nhom=? AND ma_quyen=?", (ma_nhom, q))
        log("Sửa", "PHANQUYEN", {"ma_nhom": ma_nhom, "ma_quyen": q, "truoc": "A", "sau": "nA"})
    db.commit()
    if them or bot:
        flash(f"Đã lưu: bật {len(them)}, tắt {len(bot)} chức năng. Người dùng thấy thay đổi ở lần mở trang kế tiếp.", "ok")
    else:
        flash("Không có thay đổi nào.", "canh")
    return redirect(url_for("m06.f0002", nhom=ma_nhom))


# ---------------------------------------------------------------- 00.03
def _nhat_ky_query(db, sql, params, time_column, id_column):
    """Lọc nhật ký từ SQLite trước khi giới hạn số dòng hiển thị."""
    filters = {key: request.args.get(key, "").strip()[:80]
               for key in ("q", "tu_ngay", "den_ngay", "sap_xep")}
    for word in core.text_search(filters["q"]).split():
        sql += " AND instr(tim_text(n.ten_nd || ' ' || n.tendangnhap),?) > 0"
        params.append(word)
    for key, operator, suffix in (("tu_ngay", ">=", " 00:00:00"), ("den_ngay", "<=", " 23:59:59")):
        day = core.parse_date(filters[key])
        if day and filters[key] == day.isoformat():
            sql += f" AND {time_column} {operator} ?"
            params.append(filters[key] + suffix)
        else:
            filters[key] = ""
    count = db.execute("SELECT count(*) FROM (" + sql + ")", params).fetchone()[0]
    direction = "ASC" if filters["sap_xep"] == "cu" else "DESC"
    rows = db.execute(
        sql + f" ORDER BY {time_column} {direction},{id_column} {direction} LIMIT ?",
        [*params, GIOI_HAN_NHAT_KY],
    ).fetchall()
    return rows, filters, count


@bp.route("/nhat-ky-dang-nhap")
@need("00.03")
def f0003():
    ketqua = request.args.get("ketqua", "")
    sql = ("SELECT d.*, n.ten_nd, n.tendangnhap FROM NHATKY_DANGNHAP d JOIN NGUOIDUNG n ON n.ma_nd=d.ma_nd WHERE 1=1")
    params = []
    if ketqua in ("Thành công", "Thất bại"):
        sql += " AND d.ketqua = ?"
        params.append(ketqua)
    rows, filters, count = _nhat_ky_query(get_db(), sql, params, "d.tg_dangnhap", "d.ma_dangnhap")
    return page("m06/f0003.html", rows=rows, ketqua=ketqua, filters=filters, total=count)


# ---------------------------------------------------------------- 00.04
HANH_DONG = ["Thêm", "Sửa", "Duyệt", "Xuất báo cáo", "Sao lưu", "Phục hồi", "Kiểm tra"]


@bp.route("/nhat-ky-hoat-dong")
@need("00.04")
def f0004():
    hd = request.args.get("hanhdong", "")
    bang = (request.args.get("bang") or "").strip()
    sql = "SELECT h.*, n.ten_nd FROM NHATKY_HOATDONG h JOIN NGUOIDUNG n ON n.ma_nd=h.ma_nd WHERE 1=1"
    params = []
    if hd in HANH_DONG:
        sql += " AND h.hanhdong = ?"
        params.append(hd)
    if bang:
        sql += " AND h.bang_tacdong = ?"
        params.append(bang.upper())
    db = get_db()
    rows, filters, count = _nhat_ky_query(db, sql, params, "h.tg_thuchien", "h.ma_hoatdong")
    from backend.kiemsoat import audit_ids
    role_names = {code: name for code, name, _description in rights.NHOM}

    def safe_detail(raw, table):
        if table in {"NGUOIDUNG","PHANQUYEN"}:
            try:
                record = json.loads(raw)
                subset = {k:v for k,v in record.items() if k in {"ma_nd","ma_nhom","ma_quyen","truoc","sau","tinhtrang_truoc","tinhtrang_sau"} and v in ("A","nA","Hoạt động","Khóa","N1","N2","N3","N4")}
                return _chi_tiet(json.dumps(subset), role_names)
            except (ValueError,AttributeError):
                return []
        try:
            # Khóa nội bộ không có nhãn (mã chứng từ, phiên bản trước) thì không hiện tên trường kỹ thuật
            return [(_nhan_khoa(key), _gia_tri(value, role_names))
                    for key, value in audit_ids(json.loads(raw)).items() if _nhan_khoa(key)]
        except (TypeError, ValueError):
            return []
    muc = [{"ngay": r["tg_thuchien"][:10], "gio": r["tg_thuchien"][11:16], "nguoi": r["ten_nd"], "hanh_dong": r["hanhdong"],
            "doi_tuong": ", ".join(TEN_BANG.get(b, b.title()) for b in r["bang_tacdong"].split(",")),
            "chi_tiet": safe_detail(r["noidung"],r["bang_tacdong"])} for r in rows]
    co_bang = [b for (b,) in db.execute("SELECT DISTINCT bang_tacdong FROM NHATKY_HOATDONG ORDER BY 1")]
    return page("m06/f0004.html", muc=muc, hd=hd, bang=bang.upper(), ds_hanh_dong=HANH_DONG,
                filters=filters, total=count,
                ds_bang=[(b, ", ".join(TEN_BANG.get(x, x.title()) for x in b.split(","))) for b in co_bang])


# Nhật ký lưu khóa kỹ thuật (đúng KS04); khi hiển thị đổi sang lời cho người đọc
TEN_BANG = {
    "THON": "Thôn, tổ dân phố", "DOTTUYENQUAN": "Đợt tuyển quân", "TRUONGHOP": "Trường hợp miễn, tạm hoãn",
    "CHITIEUSK": "Chỉ tiêu sức khỏe", "CONGDAN": "Hồ sơ công dân", "GIAYTRIEUTAP": "Giấy triệu tập", "LYLICH": "Lý lịch",
    "CT_LYLICH": "Thân nhân trong lý lịch", "GIAYCHUNGNHAN": "Giấy chứng nhận đăng ký", "BIENDONG": "Biến động",
    "DONTAMHOAN": "Đơn xin tạm hoãn", "DONTINHNGUYEN": "Đơn tình nguyện", "PHIEUSUCKHOE": "Phiếu sức khỏe",
    "CT_PHIEUSUCKHOE": "Điểm khám sức khỏe", "XETDUYET": "Kết quả xét duyệt", "LENHGOI": "Lệnh gọi nhập ngũ",
    "NGUOIDUNG": "Tài khoản người dùng", "PHANQUYEN": "Phân quyền", "NHATKY_DANGNHAP": "Nhật ký đăng nhập",
    "NHATKY_HOATDONG": "Nhật ký hoạt động", "DOICHIEU": "Đối chiếu dân cư", "CANHBAO": "Cảnh báo",
    "XACMINH": "Xác minh tại địa bàn", "CSDL": "Toàn bộ dữ liệu",
}
NHAN_KHOA = {
    "so_van_ban": "Số văn bản", "ngay_van_ban": "Ngày văn bản", "ngay_nhan": "Ngày nhận",
    "co_quan": "Cơ quan cung cấp", "chuc_danh": "Chức danh người ký", "nguoi_ky": "Người ký",
    "phien_ban": "Phiên bản", "truoc_id": None, "id": None,
    # Chương 11: nhật ký cho quản trị dùng mã công dân (giả danh hóa), không hiện họ tên
    "ma_cd": "Công dân", "ma_nd": "Người dùng", "ma_nhom": "Vai trò", "ma_quyen": "Chức năng", "ma_dot": "Đợt",
    "dot_nhap": "Đợt", "phuc_tra_dot": "Đợt phúc tra", "truoc": "Trước", "sau": "Sau", "thay_doi": "Thay đổi",
    "tinhtrang_truoc": "Trước", "tinhtrang_sau": "Sau", "tinh_trang": "Tình trạng", "trang_thai": "Trạng thái",
    "noi_dung": "Nội dung", "tep": "Tệp", "ban_an_toan": "Bản lưu trước khi phục hồi", "so_giay": "Số giấy",
    "so_lenh": "Số lệnh", "so_lenh_thay": "Thay cho lệnh", "so_gcn": "Số giấy chứng nhận", "mau": "Mẫu",
    "ten_thon": "Tên thôn", "ten_ctsk": "Chỉ tiêu", "tendangnhap": "Tên đăng nhập", "so_than_nhan": "Số thân nhân",
    "so_phieu": "Số phiếu", "so_ket_qua": "Số kết quả", "so_dong": "Số dòng", "so_cong_dan": "Số công dân",
    "so_cccd": "Số CCCD", "sai_ma": "Hồ sơ bị sửa trái phép", "kiem_tra": "Đã kiểm tra", "moi": "Cảnh báo mới",
    "tu_dong": "Tự động", "ngay_bd": "Ngày", "loai_giay": "Loại giấy", "loai_cb": "Loại cảnh báo",
    "loai_bd": "Loại biến động", "han_xm": "Hạn", "giay_to_kem": "Giấy tờ kèm", "dua_ra_khoi_ds": "Đưa ra khỏi danh sách",
    "du_dieu_kien": "Đủ điều kiện", "dong_loi": "Dòng lỗi", "diem": "Điểm", "da_xet": "Đã xét", "cuoi_ky": "Cuối kỳ",
    "bo_qua": "Bỏ qua", "solansai_truoc": "Số lần sai trước", "solansai_sau": "Số lần sai sau",
    "ma_thon": "Thôn", "ma_th": "Trường hợp", "can_cu": "Căn cứ", "ly_do": "Lý do", "so_bc": "Số báo cáo",
    "tt_xet_duyet": "Trạng thái xét duyệt", "ly_do_khong_du": "Lý do không đủ", "dien_goi": "Diện gọi",
    "de_nghi_hd": "Đề nghị của Hội đồng", "tt_tam_hoan": "Tạm hoãn, miễn", "so_qd_th_mien": "Số quyết định",
    "kl_chinh_tri": "Kết luận chính trị", "nhan_xet_xa": "Nhận xét mục IV", "nguoi_nhan_xet": "Người ký nhận xét",
    "ngay_nhan_xet": "Ngày nhận xét", "kl_so_tuyen": "Kết luận sơ tuyển", "tien_su_gd": "Tiền sử gia đình",
    "tien_su_bt": "Tiền sử bản thân", "chieu_cao": "Chiều cao", "can_nang": "Cân nặng", "phan_loai_sk": "Loại sức khỏe",
    "ngay_ket_luan": "Ngày kết luận", "da_chot": "Đã chốt", "co_mat": "Có mặt", "kq_giao_nhan": "Kết quả giao nhận",
    "kq_phuc_tra": "Kết quả phúc tra", "don_vi_nhan": "Đơn vị nhận", "chi_tieu": "Chỉ tiêu",
    "so_qd_chi_tieu": "Số quyết định chỉ tiêu", "ngay_kham_tu": "Khám từ ngày", "ngay_kham_den": "Khám đến ngày",
    "ngay_giao_quan": "Ngày giao quân", "thoi_gian_co_mat": "Thời gian có mặt", "ngay_ky": "Ngày ký",
    "ket_qua_xm": "Kết quả xác minh", "noi_dung_xm": "Nội dung xác minh", "nguoi_thuc_hien": "Người thực hiện",
    "ho_ten": "Họ tên", "ngay_sinh": "Ngày sinh", "noi_di_den": "Nơi đi, đến", "tinhtrang": "Tình trạng",
}
GIA_TRI = {"A": "Được dùng", "nA": "Không được dùng"}
SO_MUC_TOI_DA = 6


def _bang_ten(db) -> dict:
    """Tên người cho các mã trong nhật ký: công dân, người dùng, vai trò, chức năng."""
    ten = {r[0]: r[1] for r in db.execute("SELECT ma_cd, ho_ten FROM CONGDAN")}
    ten.update({r[0]: r[1] for r in db.execute("SELECT ma_nd, ten_nd FROM NGUOIDUNG")})
    ten.update({r[0]: r[1] for r in db.execute("SELECT ma_nhom, ten_nhom FROM NHOMNGUOIDUNG")})
    ten.update({c.ma_quyen: c.ten for c in rights.CHUC_NANG})
    ten.update({r[0]: r[1] for r in db.execute("SELECT ma_thon, ten_thon FROM THON")})
    ten.update({r[0]: f"{r[1]} – {r[2]}" for r in db.execute("SELECT ma_th, can_cu, noi_dung FROM TRUONGHOP")})
    ten[rights.QHS] = "Tra cứu hồ sơ công dân"
    return ten


def _nhan_khoa(k: str) -> str | None:
    """Nhãn bằng lời của một khóa trong nhật ký; mã định danh nội bộ (ma_xd, ma_phieu…) không có nhãn thì ẩn."""
    if k in NHAN_KHOA:
        return NHAN_KHOA[k]
    if re.fullmatch(r"CD[0-9]+", k):  # tình trạng theo từng công dân: không hiện mã công dân
        return "Công dân"
    if k.isupper():  # loại cảnh báo, trạng thái: CHUA_DK, TRA_VE…
        return views.NHAN.get(k, k)
    if k.startswith("ma_"):
        return None
    return k.replace("_", " ").capitalize()


def _gia_tri(v, ten: dict) -> str:
    if isinstance(v, dict):
        if set(v) == {"truoc", "sau"}:  # giá trị trước, sau một thay đổi
            return f"{_gia_tri(v['truoc'], ten)} → {_gia_tri(v['sau'], ten)}"
        return ", ".join(f"{_nhan_khoa(k)}: {_gia_tri(x, ten)}" for k, x in v.items() if _nhan_khoa(k))
    if isinstance(v, bool):
        return "Có" if v else "Không"
    if isinstance(v, str) and v in GIA_TRI:  # chỉ khớp chuỗi: tránh 1 == True biến số đếm thành "Có"
        return GIA_TRI[v]
    if v is None:
        return "trống"
    if isinstance(v, list):
        ds = [_gia_tri(x, ten) for x in v]
        return ", ".join(ds[:SO_MUC_TOI_DA]) + (f" và {len(ds) - SO_MUC_TOI_DA} mục khác" if len(ds) > SO_MUC_TOI_DA else "") if ds else "không có"
    v = str(v)
    if re.fullmatch(r"DOT\d{4}", v):
        return "Đợt " + v[3:]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return views.f_ngay(v)
    return ten.get(v) or views.NHAN.get(v) or views.TINH_TRANG.get(v) or v


def _chi_tiet(noidung: str, ten: dict) -> list[tuple[str, str]]:
    """Nội dung nhật ký (JSON) → các cặp (nhãn, giá trị) bằng lời; mã nội bộ không có nhãn thì bỏ qua."""
    try:
        du_lieu = json.loads(noidung)
    except (TypeError, ValueError):
        # nhật ký dài bị cắt ở MAX_NOIDUNG ký tự nên không còn đọc được: không hiện chuỗi thô
        return [("Chi tiết", "Nội dung quá dài, hệ thống chỉ lưu một phần")] if noidung else []
    if not isinstance(du_lieu, dict):
        return [("Nội dung", _gia_tri(du_lieu, ten))]
    if "truoc" in du_lieu and "sau" in du_lieu:  # một thay đổi phẳng → "Thay đổi: trước → sau"
        thay_doi = {"truoc": du_lieu["truoc"], "sau": du_lieu["sau"]}
        du_lieu = {**{k: v for k, v in du_lieu.items() if k not in thay_doi}, "thay_doi": thay_doi}
    return [(_nhan_khoa(k), _gia_tri(v, ten)) for k, v in du_lieu.items() if _nhan_khoa(k) and v not in (None, "")]


# ---------------------------------------------------------------- 00.05
CATALOGS = {
    "thon": ("THON", "ma_thon", "Thôn, tổ dân phố", {"ten_thon": ("Tên thôn, tổ dân phố", 100)}),
    "ctsk": ("CHITIEUSK", "ma_ctsk", "Chỉ tiêu sức khỏe", {"ten_ctsk": ("Tên chỉ tiêu", 60)}),
    "th": ("TRUONGHOP", "ma_th", "Trường hợp miễn, tạm hoãn và đăng ký",
           {"can_cu": ("Căn cứ pháp lý", 60), "noi_dung": ("Nội dung", 300)}),
}


@bp.route("/danh-muc", methods=["GET", "POST"])
@need("00.05")
def f0005():
    db = get_db()
    if request.method == "POST":
        loai = form_str("loai")
        action = form_str("hanh_dong", "them")
        try:
            db.execute("BEGIN IMMEDIATE")
            if action == "them":
                _them_danh_muc(db, loai)
            elif action in ("sua", "xoa"):
                _sua_danh_muc(db, loai, form_str("ma"), action)
            else:
                abort(400)
        except sqlite3.IntegrityError:
            db.rollback()
            flash("Mục này đang được sử dụng trong hồ sơ và không thể xóa." if action == "xoa"
                  else "Tên này đã tồn tại hoặc nội dung danh mục chưa hợp lệ.", "loi")
        return redirect(url_for("m06.f0005"))
    if request.args.get("sua"):
        loai = request.args.get("loai")
        if loai not in CATALOGS:
            abort(404)
        table, key, title, fields = CATALOGS[loai]
        current = db.execute(f"SELECT * FROM {table} WHERE {key}=?", (request.args["sua"],)).fetchone()
        if current is None:
            abort(404)
        return page("m06/sua_danh_muc.html", current=current, loai=loai, key=key, title=title, fields=fields)
    return page("m06/f0005.html",
                thon=db.execute("SELECT t.*, (SELECT COUNT(*) FROM CONGDAN c WHERE c.ma_thon=t.ma_thon) so_cd "
                                "FROM THON t ORDER BY ma_thon").fetchall(),
                ctsk=db.execute("SELECT * FROM CHITIEUSK ORDER BY ma_ctsk").fetchall(),
                th=db.execute("SELECT * FROM TRUONGHOP ORDER BY loai_th, ma_th").fetchall())


def _sua_danh_muc(db, loai, ident, action):
    if loai not in CATALOGS:
        abort(400)
    table, key, _, fields = CATALOGS[loai]
    current = db.execute(f"SELECT * FROM {table} WHERE {key}=?", (ident,)).fetchone()
    if current is None:
        db.rollback()
        flash("Không tìm thấy mục này.", "loi")
        return
    if action == "xoa":
        db.execute(f"DELETE FROM {table} WHERE {key}=?", (ident,))
        log("Xóa", table, dict(current))
    else:
        data = {name: form_str(name) for name in fields}
        if any(not 0 < len(value) <= fields[name][1] for name, value in data.items()):
            db.rollback()
            flash("Điền đầy đủ nội dung theo độ dài quy định.", "loi")
            return
        assignments = ",".join(f"{name}=?" for name in data)
        db.execute(f"UPDATE {table} SET {assignments} WHERE {key}=?", (*data.values(), ident))
        log("Sửa", table, {key: ident, "truoc": {name: current[name] for name in fields}, "sau": data})
    db.commit()
    flash("Đã xóa mục khỏi danh mục." if action == "xoa" else "Đã cập nhật danh mục.", "ok")


def _them_danh_muc(db, loai: str):
    if loai == "thon":
        ten = form_str("ten_thon")
        if not ten:
            flash("Thiếu tên thôn.", "loi")
            return
        ma = core.next_id(db, "THON", "ma_thon", "T", 2)
        db.execute("INSERT INTO THON VALUES (?,?)", (ma, ten))
        log("Thêm", "THON", {"ma_thon": ma, "ten_thon": ten})
    elif loai == "ctsk":
        ten = form_str("ten_ctsk")
        if not ten:
            flash("Thiếu tên chỉ tiêu.", "loi")
            return
        ma = core.next_id(db, "CHITIEUSK", "ma_ctsk", "CT", 2)
        db.execute("INSERT INTO CHITIEUSK VALUES (?,?)", (ma, ten))
        log("Thêm", "CHITIEUSK", {"ma_ctsk": ma, "ten_ctsk": ten})
    elif loai == "th":
        data = {k: form_str(k) for k in ("ma_th", "loai_th", "can_cu", "noi_dung")}
        if data["loai_th"] not in TIEN_TO_TH:
            flash("Loại trường hợp không hợp lệ.", "loi")
            return
        if not data["ma_th"]:   # mã nội bộ tự sinh theo loại, người dùng không phải nghĩ ra
            data["ma_th"] = _ma_th_moi(db, data["loai_th"])
        if not (re.fullmatch(r"[A-Z0-9_]{2,10}", data["ma_th"]) and data["can_cu"] and data["noi_dung"]):
            flash("Cần nhập căn cứ pháp lý và nội dung của trường hợp.", "loi")
            return
        db.execute("INSERT INTO TRUONGHOP VALUES (?,?,?,?)",
                   (data["ma_th"], data["loai_th"], data["can_cu"], data["noi_dung"]))
        log("Thêm", "TRUONGHOP", data)
    else:
        flash("Loại danh mục không hợp lệ.", "loi")
        return
    db.commit()
    flash("Đã thêm vào danh mục.", "ok")


TIEN_TO_TH = {"KHONG_DK": "KDK", "MIEN_DK": "MDK", "TAM_HOAN": "TH", "MIEN_GOI": "MG"}


def _ma_th_moi(db, loai: str) -> str:
    tien_to = TIEN_TO_TH[loai]
    co = {r[0] for r in db.execute("SELECT ma_th FROM TRUONGHOP")}
    return next(m for m in (f"{tien_to}_{i:02d}" for i in range(1, 1000)) if m not in co)


# ---------------------------------------------------------------- 00.06
def _backup_dir() -> Path:
    d = Path(current_app.config["BACKUP_DIR"])
    d.mkdir(parents=True, exist_ok=True)
    return d


@bp.route("/sao-luu", methods=["GET", "POST"])
@need("00.06")
def f0006():
    db = get_db()
    thu_muc = _backup_dir()
    if request.method == "POST":
        if form_str("hanh_dong") == "phuc_hoi":
            return _phuc_hoi(db, thu_muc, form_str("tep"))
        try:
            ten = sao_luu(db, thu_muc)
        except sqlite3.Error as e:
            current_app.logger.error("Sao lưu thất bại: %s", e)
            flash("Sao lưu thất bại, thử lại sau.", "loi")
            return redirect(url_for("m06.f0006"))
        log("Sao lưu", "CSDL", {"tep": ten})
        db.commit()
        flash("Đã sao lưu toàn bộ dữ liệu. Bản sao lưu mới nằm đầu danh sách.", "ok")
        return redirect(url_for("m06.f0006"))
    teps = sorted((p for p in thu_muc.glob("nvqs_*.db") if BACKUP_RE.fullmatch(p.name)), reverse=True)
    ds = [{"ten": p.name, "kb": p.stat().st_size // 1024,
           "tg": datetime.fromtimestamp(p.stat().st_mtime).strftime("%H:%M ngày %d/%m/%Y")} for p in teps]
    return page("m06/f0006.html", ds=ds, thu_muc=thu_muc)


def sao_luu(db, thu_muc: Path) -> str:
    """KS13: sao lưu trực tuyến bằng SQLite backup API. Tên tệp theo giờ thật của máy chủ
    (không theo NVQS_TODAY) để không trùng, không sai thứ tự."""
    ten = f"nvqs_{datetime.now():%Y%m%d_%H%M%S}.db"
    while (thu_muc / ten).exists():
        ten = f"nvqs_{datetime.now():%Y%m%d_%H%M%S}.db"
        time.sleep(0.2)
    dich = sqlite3.connect(str(thu_muc / ten))
    try:
        db.backup(dich)
    finally:
        dich.close()
    return ten


NHAT_KY = ("NHATKY_DANGNHAP", "NHATKY_HOATDONG")


def _phuc_hoi(db, thu_muc: Path, ten: str):
    """Phục hồi từ bản sao lưu. Trước khi ghi đè: tự sao lưu dữ liệu hiện tại; sau khi ghi đè:
    giữ lại nhật ký đăng nhập, hoạt động phát sinh sau bản sao lưu (không làm mất dấu vết KS04)."""
    nguon_path = thu_muc / ten
    if not BACKUP_RE.fullmatch(ten) or not nguon_path.is_file():
        flash("Tệp sao lưu không hợp lệ.", "loi")
        return redirect(url_for("m06.f0006"))
    ma_nd = g.user["ma_nd"]
    try:
        an_toan = sao_luu(db, thu_muc)
        nguon = sqlite3.connect(f"file:{nguon_path}?mode=ro", uri=True)
        try:
            if nguon.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise sqlite3.DatabaseError("tệp sao lưu hỏng")
            from database.upgrade import upgrade
            staged = sqlite3.connect(":memory:")
            try:
                nguon.backup(staged)
                upgrade(staged)
                staged.backup(db)
            finally:
                staged.close()
        finally:
            nguon.close()
        db.execute("ATTACH DATABASE ? AS cu", (str(thu_muc / an_toan),))
        try:
            for bang in NHAT_KY:  # tên bảng là hằng trong mã
                db.execute(f"INSERT OR IGNORE INTO main.{bang} SELECT * FROM cu.{bang} "
                           f"WHERE ma_nd IN (SELECT ma_nd FROM main.NGUOIDUNG)")
            db.commit()
        finally:
            db.execute("DETACH DATABASE cu")
    except (ValueError, sqlite3.Error) as e:
        current_app.logger.error("Phục hồi thất bại từ %s: %s", ten, e)
        flash("Phục hồi thất bại: tệp sao lưu không đọc được hoặc CSDL đang bận. Dữ liệu hiện tại không đổi.", "loi")
        return redirect(url_for("m06.f0006"))
    _ghi_tep_phuc_hoi(thu_muc, ma_nd, ten, an_toan)
    if db.execute("SELECT 1 FROM NGUOIDUNG WHERE ma_nd=?", (ma_nd,)).fetchone():
        log("Phục hồi", "CSDL", {"tep": ten, "ban_an_toan": an_toan})
        db.commit()
    flash("Đã phục hồi dữ liệu. Dữ liệu ngay trước khi phục hồi cũng được tự sao lưu – có thể quay lại nếu cần.", "ok")
    return redirect(url_for("m06.f0006"))


def _ghi_tep_phuc_hoi(thu_muc: Path, ma_nd: str, ten: str, an_toan: str):
    """Luôn ghi lại lần phục hồi ra tệp riêng, kể cả khi CSDL đã phục hồi không có người dùng này."""
    with (thu_muc / "phuc_hoi.log").open("a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\t{ma_nd}\t{ten}\tban_an_toan={an_toan}\n")


# ---------------------------------------------------------------- 00.07
def kiem_tra_toan_ven(db) -> tuple[int, list[dict]]:
    """KS06, KS08: tính lại mã kiểm tra của B12 (đã chốt) và B13 (đã xét duyệt)."""
    sai, tong = [], 0
    for r in db.execute("SELECT * FROM PHIEUSUCKHOE WHERE da_chot=1"):
        tong += 1
        if not core.psk_dung_ma(db, r):
            sai.append({"bang": "PHIEUSUCKHOE", "ma": r["ma_phieu"], "ma_cd": r["ma_cd"]})
    for r in db.execute("SELECT * FROM XETDUYET WHERE tt_xet_duyet IS NOT NULL"):
        tong += 1
        if not core.xd_dung_ma(db, r):
            sai.append({"bang": "XETDUYET", "ma": r["ma_xd"], "ma_cd": r["ma_cd"]})
    return tong, sai


@bp.route("/toan-ven", methods=["GET", "POST"])
@need("00.07")
def f0007():
    if request.method == "GET":
        return page("m06/f0007.html", tong=None, sai=[])
    db = get_db()
    tong, sai = kiem_tra_toan_ven(db)
    log("Kiểm tra", "PHIEUSUCKHOE,XETDUYET", {"kiem_tra": tong, "sai_ma": [s["ma"] for s in sai]})
    db.commit()
    ten = {}
    sai_hien = [{**s, "ho_ten": ten.get(s["ma_cd"], ""), "loai": TEN_BANG.get(s["bang"], s["bang"])} for s in sai]
    return page("m06/f0007.html", tong=tong, sai=sai_hien)
