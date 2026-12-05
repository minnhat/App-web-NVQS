"""M02 – Quản lý tuyển chọn sức khỏe (bước 2, 3, 9): 02.01 – 02.05. KS03, KS06, KS09, KS11."""
from __future__ import annotations

import re
import sqlite3
from datetime import timedelta

from flask import Blueprint, flash, redirect, request, url_for

import core
import views
from kiemsoat import chon_dot, form_float, form_int, form_str, get_db, la_dot_hien_tai, log, need, page, stamp
from m01 import lap_giay

bp = Blueprint("m02", __name__, url_prefix="/suc-khoe")

KL_SO_TUYEN = ("DAT", "KHONG_DAT", "MIEN")
HUYET_AP_RE = re.compile(r"[0-9]{2,3}/[0-9]{2,3}")
NGUOI_KET_LUAN = "Chủ tịch HĐKSK khu vực"
SO_NGAY_CONG_KHAI = 20  # khoản 6 Điều 40: công khai kết quả phân loại sức khỏe
TOI_DA_TIEN_SU = 300
THANG_KHAM_TU, THANG_KHAM_DEN = (11, 1), (12, 31)  # khoản 4 Điều 40: 01/11 – 31/12


def _ve(endpoint: str, d):
    return redirect(url_for(endpoint, dot=d["ma_dot"]))


def _chi_dot_hien_tai(db, d) -> bool:
    if la_dot_hien_tai(db, d):
        return True
    flash("Chỉ cập nhật cho đợt tuyển quân đang thực hiện.", "loi")
    return False


def _khong_co_dot():
    flash("Chưa có đợt tuyển quân (K01). Quản trị thêm đợt trước khi thực hiện bước 2, 3.", "loi")
    return redirect(url_for("trang_chu"))


def _dots(db):
    return db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()


# ---------------------------------------------------------------- 02.01
@bp.route("/0201", methods=["GET", "POST"])
@need("02.01")
def f0201():
    """Ghi chỉ tiêu (K01); lọc nguồn sơ tuyển (Điều 30); lập giấy triệu tập sơ tuyển (MB02), KS09."""
    db = get_db()
    d = chon_dot(db)
    if d is None:
        return _khong_co_dot()
    if request.method == "POST":
        if _chi_dot_hien_tai(db, d):
            if form_str("hanh_dong") == "chi_tieu":
                _ghi_chi_tieu(db, d)
            else:
                nguon = {r["ma_cd"] for r in _nguon_chua_giay(db, d)}
                chon = request.form.getlist("ma_cd")
                for m in [m for m in chon if m not in nguon]:
                    flash(f"KS09: {m} không thuộc nguồn sơ tuyển (đã đăng ký, trong độ tuổi, chưa có giấy).", "loi")
                hop_le = [m for m in chon if m in nguon]
                if hop_le or not chon:
                    lap_giay(db, "SO_TUYEN", hop_le, d["ma_dot"], "GTT-SO-")
        return _ve("m02.f0201", d)
    da = db.execute("SELECT g.*, c.ho_ten FROM GIAYTRIEUTAP g JOIN CONGDAN c ON c.ma_cd=g.ma_cd "
                    "WHERE g.loai_giay='SO_TUYEN' AND g.ma_dot=? ORDER BY g.so_giay", (d["ma_dot"],)).fetchall()
    return page("m02/f0201.html", dots=_dots(db), d=d, nguon=_nguon_chua_giay(db, d), da=da,
                hien_tai=la_dot_hien_tai(db, d))


def _nguon_chua_giay(db, d):
    co_giay = {r[0] for r in db.execute("SELECT ma_cd FROM GIAYTRIEUTAP WHERE loai_giay='SO_TUYEN' AND ma_dot=?",
                                        (d["ma_dot"],))}
    return [r for r in core.nguon_so_tuyen(db, d["ma_dot"]) if r["ma_cd"] not in co_giay]


def _kiem_chi_tieu(d, chi_tieu, tu, den, giao) -> str | None:
    nam_kham = d["nam_tuyen_quan"] - 1
    if chi_tieu is None or chi_tieu <= 0:
        return "Chỉ tiêu phải là số nguyên dương (khoản 3 Điều 34)."
    if tu is None or den is None or giao is None:
        return "Thiếu ngày khám hoặc ngày giao quân."
    if not (core.date(nam_kham, *THANG_KHAM_TU) <= tu <= den <= core.date(nam_kham, *THANG_KHAM_DEN)):
        return f"Thời gian khám phải trong 01/11 – 31/12/{nam_kham} (khoản 4 Điều 40)."
    if giao <= den:
        return "Ngày giao quân phải sau thời gian khám."
    return None


def _kiem_da_dung(db, d, chi_tieu, tu, den, giao) -> str | None:
    """Không sửa chỉ tiêu, thời gian khi các bước sau đã dùng (KS09: số chính thức không vượt chỉ tiêu)."""
    ma = d["ma_dot"]
    if db.execute("SELECT 1 FROM LENHGOI WHERE ma_dot=?", (ma,)).fetchone():
        return "Đã lập lệnh gọi nhập ngũ, không sửa chỉ tiêu, thời gian của đợt."
    chinh_thuc = db.execute("SELECT COUNT(*) FROM XETDUYET WHERE ma_dot=? AND dien_goi='CHINH_THUC'",
                            (ma,)).fetchone()[0]
    if chi_tieu < chinh_thuc:
        return f"KS09: đã có {chinh_thuc} người diện gọi chính thức, chỉ tiêu không được nhỏ hơn."
    doi_kham = (tu.isoformat(), den.isoformat()) != (d["ngay_kham_tu"], d["ngay_kham_den"])
    if doi_kham and db.execute("SELECT 1 FROM GIAYTRIEUTAP WHERE ma_dot=? AND loai_giay='KHAM_SK'", (ma,)).fetchone():
        return "Đã lập giấy triệu tập khám, không đổi thời gian khám của đợt."
    if giao.isoformat() != d["ngay_giao_quan"] and db.execute(
            "SELECT 1 FROM GIAYTRIEUTAP WHERE ma_dot=?", (ma,)).fetchone():
        return "Đã lập giấy triệu tập theo độ tuổi tại ngày giao quân, không đổi ngày giao quân."
    return None


def _ghi_chi_tieu(db, d):
    chi_tieu, so_qd = form_int("chi_tieu"), form_str("so_qd_chi_tieu")
    tu, den = core.parse_date(form_str("ngay_kham_tu")), core.parse_date(form_str("ngay_kham_den"))
    giao = core.parse_date(form_str("ngay_giao_quan"))
    loi = _kiem_chi_tieu(d, chi_tieu, tu, den, giao)
    if not loi and not so_qd:
        loi = "Thiếu số quyết định giao chỉ tiêu."
    if not loi:
        loi = _kiem_da_dung(db, d, chi_tieu, tu, den, giao)
    if loi:
        flash(loi, "loi")
        return
    cot = ("chi_tieu", "so_qd_chi_tieu", "ngay_kham_tu", "ngay_kham_den", "ngay_giao_quan")
    sau = dict(zip(cot, (chi_tieu, so_qd, tu.isoformat(), den.isoformat(), giao.isoformat())))
    db.execute("UPDATE DOTTUYENQUAN SET chi_tieu=?, so_qd_chi_tieu=?, ngay_kham_tu=?, ngay_kham_den=?, "
               "ngay_giao_quan=? WHERE ma_dot=?", (*sau.values(), d["ma_dot"]))
    log("Sửa", "DOTTUYENQUAN", {"ma_dot": d["ma_dot"], "truoc": {k: d[k] for k in cot}, "sau": sau})
    db.commit()
    flash(f"Đã ghi chỉ tiêu {chi_tieu} theo quyết định {so_qd}.", "ok")


# ---------------------------------------------------------------- 02.02
@bp.route("/0202", methods=["GET", "POST"])
@need("02.02")
def f0202():
    """Ghi phần I Phiếu sức khỏe (MB07): tiền sử tự khai, kết luận sơ tuyển; ghi có mặt."""
    db = get_db()
    d = chon_dot(db)
    if d is None:
        return _khong_co_dot()
    if request.method == "POST":
        if _chi_dot_hien_tai(db, d):
            _so_tuyen(db, d)
        return _ve("m02.f0202", d)
    rows = db.execute(
        "SELECT g.so_giay, g.ma_cd, g.co_mat, g.thoi_gian_co_mat, c.ho_ten, p.ma_phieu, p.tien_su_gd, p.tien_su_bt, "
        "p.kl_so_tuyen FROM GIAYTRIEUTAP g JOIN CONGDAN c ON c.ma_cd=g.ma_cd "
        "LEFT JOIN PHIEUSUCKHOE p ON p.ma_cd=g.ma_cd AND p.ma_dot=g.ma_dot "
        "WHERE g.loai_giay='SO_TUYEN' AND g.ma_dot=? ORDER BY g.ma_cd", (d["ma_dot"],)).fetchall()
    return page("m02/f0202.html", dots=_dots(db), d=d, rows=rows, kl=KL_SO_TUYEN)


def _kiem_so_tuyen(db, giay, phieu, co_mat: bool, kl: str) -> str | None:
    if giay is None:
        return "Công dân không có giấy triệu tập sơ tuyển trong đợt này."
    if core.parse_date(giay["thoi_gian_co_mat"]) > core.today():
        return "Chưa đến thời gian sơ tuyển ghi trên giấy triệu tập."
    if phieu is not None and (phieu["da_chot"] or phieu["phan_loai_sk"] is not None):
        return "KS06: đã có kết quả khám sức khỏe, không sửa kết luận sơ tuyển."
    if phieu is not None and phieu["kl_so_tuyen"] == "DAT" and kl != "DAT" and db.execute(
            "SELECT 1 FROM GIAYTRIEUTAP WHERE ma_cd=? AND ma_dot=? AND loai_giay='KHAM_SK'",
            (giay["ma_cd"], giay["ma_dot"])).fetchone():
        return "Đã lập giấy triệu tập khám sức khỏe, không đổi kết luận sơ tuyển."
    if co_mat and kl not in KL_SO_TUYEN:
        return "Kết luận sơ tuyển phải là DAT, KHONG_DAT hoặc MIEN."
    if not co_mat and phieu is not None:
        return "Đã có phiếu sức khỏe, không ghi vắng."
    if any(len(form_str(k)) > TOI_DA_TIEN_SU for k in ("tien_su_gd", "tien_su_bt")):
        return f"KS03: tiền sử ghi tối đa {TOI_DA_TIEN_SU} ký tự."
    return None


def _so_tuyen(db, d):
    ma_cd, kl = form_str("ma_cd"), form_str("kl_so_tuyen")
    co_mat = form_str("co_mat", "1") == "1"
    giay = db.execute("SELECT * FROM GIAYTRIEUTAP WHERE ma_cd=? AND ma_dot=? AND loai_giay='SO_TUYEN'",
                      (ma_cd, d["ma_dot"])).fetchone()
    phieu = db.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot=?", (ma_cd, d["ma_dot"])).fetchone()
    loi = _kiem_so_tuyen(db, giay, phieu, co_mat, kl)
    if loi:
        flash(loi, "loi")
        return
    db.execute("UPDATE GIAYTRIEUTAP SET co_mat=? WHERE so_giay=?", (int(co_mat), giay["so_giay"]))
    if not co_mat:
        log("Sửa", "GIAYTRIEUTAP", {"so_giay": giay["so_giay"], "truoc": giay["co_mat"], "sau": 0})
        db.commit()
        flash(f"Đã ghi {ma_cd} vắng sơ tuyển.", "canh")
        return
    gd, bt = form_str("tien_su_gd") or "Không", form_str("tien_su_bt") or "Không"
    ma_nd, ten_nd = stamp()
    if phieu is None:
        ma_phieu = core.next_id(db, "PHIEUSUCKHOE", "ma_phieu", "PSK", 5)
        db.execute("INSERT INTO PHIEUSUCKHOE (ma_phieu, ma_cd, ma_dot, ngay_khai, tien_su_gd, tien_su_bt, kl_so_tuyen, "
                   "ma_nd, ten_nd) VALUES (?,?,?,?,?,?,?,?,?)",
                   (ma_phieu, ma_cd, d["ma_dot"], core.today().isoformat(), gd, bt, kl, ma_nd, ten_nd))
        truoc = None
    else:
        ma_phieu = phieu["ma_phieu"]
        truoc = {k: phieu[k] for k in ("tien_su_gd", "tien_su_bt", "kl_so_tuyen")}
        db.execute("UPDATE PHIEUSUCKHOE SET tien_su_gd=?, tien_su_bt=?, kl_so_tuyen=?, ma_nd=?, ten_nd=? "
                   "WHERE ma_phieu=?", (gd, bt, kl, ma_nd, ten_nd, ma_phieu))
    log("Thêm" if truoc is None else "Sửa", "PHIEUSUCKHOE",
        {"ma_phieu": ma_phieu, "ma_cd": ma_cd, "truoc": truoc,
         "sau": {"tien_su_gd": gd, "tien_su_bt": bt, "kl_so_tuyen": kl}})
    db.commit()
    tiep = {"DAT": "đưa vào danh sách đạt sơ tuyển (02.03)", "MIEN": "chuyển Hội đồng NVQS xét miễn (03.02)",
            "KHONG_DAT": "không gọi khám"}[kl]
    flash(f"Đã ghi kết luận sơ tuyển {views.f_nhan(kl).lower()} cho {ma_cd}: {tiep}.", "ok")


# ---------------------------------------------------------------- 02.03
@bp.route("/0203", methods=["GET", "POST"])
@need("02.03")
def f0203():
    """Lập giấy triệu tập khám sức khỏe (MB02) cho người đạt sơ tuyển, không tạm hoãn, miễn (KS09)."""
    db = get_db()
    d = chon_dot(db)
    if d is None:
        return _khong_co_dot()
    if request.method == "POST":
        if _chi_dot_hien_tai(db, d):
            _lap_giay_kham(db, d)
        return _ve("m02.f0203", d)
    da = db.execute("SELECT g.*, c.ho_ten FROM GIAYTRIEUTAP g JOIN CONGDAN c ON c.ma_cd=g.ma_cd "
                    "WHERE g.loai_giay='KHAM_SK' AND g.ma_dot=? ORDER BY g.so_giay", (d["ma_dot"],)).fetchall()
    return page("m02/f0203.html", dots=_dots(db), d=d, nguon=_dat_so_tuyen(db, d), da=da,
                hien_tai=la_dot_hien_tai(db, d))


def _dat_so_tuyen(db, d):
    return db.execute(
        "SELECT c.*, p.ma_phieu FROM PHIEUSUCKHOE p JOIN CONGDAN c ON c.ma_cd=p.ma_cd "
        "WHERE p.ma_dot=? AND p.kl_so_tuyen='DAT' AND c.tinh_trang='DA_DK' AND NOT EXISTS "
        "(SELECT 1 FROM GIAYTRIEUTAP g WHERE g.ma_cd=p.ma_cd AND g.ma_dot=p.ma_dot AND g.loai_giay='KHAM_SK') "
        "ORDER BY c.ma_cd", (d["ma_dot"],)).fetchall()


def _lap_giay_kham(db, d):
    tg = core.parse_date(form_str("thoi_gian_co_mat"))
    tu, den = core.parse_date(d["ngay_kham_tu"]), core.parse_date(d["ngay_kham_den"])
    if tu is None or den is None:
        flash("Đợt chưa có thời gian khám; ghi chỉ tiêu, thời gian khám ở 02.01 trước.", "loi")
        return
    if tg and not (tu <= tg <= den):
        flash(f"Thời gian có mặt khám phải trong thời gian khám của đợt ({tu:%d/%m/%Y} – {den:%d/%m/%Y}).", "loi")
        return
    nguon = {r["ma_cd"] for r in _dat_so_tuyen(db, d)}
    chon = request.form.getlist("ma_cd")
    for m in [m for m in chon if m not in nguon]:
        flash(f"KS09: {m} chưa đạt sơ tuyển, đã tạm hoãn, miễn hoặc đã có giấy khám.", "loi")
    hop_le = [m for m in chon if m in nguon]
    if hop_le or not chon:
        lap_giay(db, "KHAM_SK", hop_le, d["ma_dot"], "GTT-KH-")


# ---------------------------------------------------------------- 02.04
@bp.route("/0204", methods=["GET", "POST"])
@need("02.04")
def f0204():
    """Ghi phần II Phiếu sức khỏe: điểm từng chỉ tiêu (B12.1), phân loại 1 – 6; chốt, mã kiểm tra (KS06)."""
    db = get_db()
    d = chon_dot(db)
    if d is None:
        return _khong_co_dot()
    if request.method == "POST":
        if _chi_dot_hien_tai(db, d):
            hd = form_str("hanh_dong")
            if hd == "chot":
                _chot(db, d)
            elif hd == "vang":
                _vang_kham(db, d)
            else:
                _ket_qua_kham(db, d)
        return _ve("m02.f0204", d)
    ct = db.execute("SELECT * FROM CHITIEUSK ORDER BY ma_ctsk").fetchall()
    rows = db.execute(
        "SELECT p.*, c.ho_ten, g.co_mat, g.thoi_gian_co_mat FROM PHIEUSUCKHOE p JOIN CONGDAN c ON c.ma_cd=p.ma_cd "
        "JOIN GIAYTRIEUTAP g ON g.ma_cd=p.ma_cd AND g.ma_dot=p.ma_dot AND g.loai_giay='KHAM_SK' "
        "WHERE p.ma_dot=? ORDER BY p.ma_phieu", (d["ma_dot"],)).fetchall()
    diem = {}
    for r in db.execute("SELECT x.ma_phieu, x.ma_ctsk, x.diem FROM CT_PHIEUSUCKHOE x JOIN PHIEUSUCKHOE p "
                        "ON p.ma_phieu=x.ma_phieu WHERE p.ma_dot=?", (d["ma_dot"],)):
        diem.setdefault(r["ma_phieu"], {})[r["ma_ctsk"]] = r["diem"]
    cho_chot = sum(1 for r in rows if r["phan_loai_sk"] and not r["da_chot"])
    return page("m02/f0204.html", dots=_dots(db), d=d, rows=rows, ct=ct, diem=diem, cho_chot=cho_chot,
                nguoi_kl=NGUOI_KET_LUAN)


def _phieu_kham(db, d):
    """Phiếu của người có giấy triệu tập khám trong đợt; None nếu không hợp lệ."""
    return db.execute(
        "SELECT p.*, g.so_giay, g.thoi_gian_co_mat, g.co_mat FROM PHIEUSUCKHOE p "
        "JOIN GIAYTRIEUTAP g ON g.ma_cd=p.ma_cd AND g.ma_dot=p.ma_dot AND g.loai_giay='KHAM_SK' "
        "WHERE p.ma_phieu=? AND p.ma_dot=?", (form_str("ma_phieu"), d["ma_dot"])).fetchone()


def _doc_ket_qua(db, d, p) -> tuple[dict, dict, list[str]]:
    """Đọc, kiểm tra kết quả khám từ form (KS03). Trả về (trường phiếu, điểm, lỗi)."""
    loi = []
    ct = [r["ma_ctsk"] for r in db.execute("SELECT ma_ctsk FROM CHITIEUSK ORDER BY ma_ctsk")]
    diem = {m: form_int(f"diem_{m}") for m in ct}
    if not ct:
        loi.append("Danh mục chỉ tiêu sức khỏe (B04) trống; quản trị bổ sung ở 00.05.")
    if any(v is None or not 1 <= v <= 6 for v in diem.values()):
        loi.append("KS03: điểm từng chỉ tiêu phải từ 1 đến 6 và nhập đủ các chỉ tiêu.")
    f = {"chieu_cao": form_int("chieu_cao"), "can_nang": form_float("can_nang"), "vong_nguc": form_int("vong_nguc"),
         "mach": form_int("mach"), "huyet_ap": form_str("huyet_ap"), "ket_qua_cls": form_str("ket_qua_cls") or None,
         "ngay_ket_luan": form_str("ngay_ket_luan"), "nguoi_ket_luan": form_str("nguoi_ket_luan") or NGUOI_KET_LUAN}
    if f["chieu_cao"] is None or not 100 <= f["chieu_cao"] <= 250:
        loi.append("KS03: chiều cao phải từ 100 đến 250 cm.")
    if f["can_nang"] is None or not 0 < f["can_nang"] < 300:
        loi.append("KS03: cân nặng không hợp lệ.")
    if f["vong_nguc"] is not None and not 50 <= f["vong_nguc"] <= 150:
        loi.append("KS03: vòng ngực không hợp lệ.")
    if f["mach"] is not None and not 30 <= f["mach"] <= 250:
        loi.append("KS03: mạch không hợp lệ.")
    if f["huyet_ap"] and not HUYET_AP_RE.fullmatch(f["huyet_ap"]):
        loi.append("KS03: huyết áp ghi dạng 120/80.")
    nkl = core.parse_date(f["ngay_ket_luan"])
    tu, den = core.parse_date(d["ngay_kham_tu"]), core.parse_date(d["ngay_kham_den"])
    if nkl is None:
        loi.append("KS03: thiếu ngày kết luận.")
    elif nkl > core.today() or (tu and nkl < tu) or (den and nkl > den):
        loi.append("KS03: ngày kết luận phải trong thời gian khám của đợt và không sau ngày hiện tại (khoản 4 Điều 40).")
    elif nkl < core.parse_date(p["thoi_gian_co_mat"]):
        loi.append("KS03: ngày kết luận trước ngày có mặt khám trên giấy triệu tập.")
    if not loi:
        f["ngay_ket_luan"] = nkl.isoformat()
        f["phan_loai_sk"] = max(diem.values())
        f["huyet_ap"] = f["huyet_ap"] or None
    return f, diem, loi


def _ket_qua_kham(db, d):
    p = _phieu_kham(db, d)
    if p is None:
        flash("Phiếu không thuộc danh sách gọi khám của đợt.", "loi")
        return
    if p["da_chot"]:
        flash("KS06: kết quả khám đã chốt, không được sửa.", "loi")
        return
    f, diem, loi = _doc_ket_qua(db, d, p)
    if loi:
        for e in loi:
            flash(e, "loi")
        return
    truoc = {k: p[k] for k in f}
    ma_nd, ten_nd = stamp()
    nguoi_kham = form_str("nguoi_kham") or f["nguoi_ket_luan"]
    try:
        db.execute(f"UPDATE PHIEUSUCKHOE SET {', '.join(k + '=?' for k in f)}, ma_nd=?, ten_nd=? WHERE ma_phieu=?",
                   (*f.values(), ma_nd, ten_nd, p["ma_phieu"]))
        db.execute("DELETE FROM CT_PHIEUSUCKHOE WHERE ma_phieu=?", (p["ma_phieu"],))
        db.executemany("INSERT INTO CT_PHIEUSUCKHOE VALUES (?,?,?,NULL,?)",
                       [(p["ma_phieu"], m, v, nguoi_kham) for m, v in diem.items()])
        db.execute("UPDATE GIAYTRIEUTAP SET co_mat=1 WHERE so_giay=?", (p["so_giay"],))
    except sqlite3.IntegrityError as e:
        db.rollback()
        flash(f"Không lưu được kết quả khám: {e}", "loi")
        return
    log("Sửa", "PHIEUSUCKHOE", {"ma_phieu": p["ma_phieu"], "truoc": truoc, "sau": f, "diem": diem})
    db.commit()
    flash(f"Đã lưu kết quả khám của {p['ma_cd']}: sức khỏe loại {f['phan_loai_sk']}.", "ok")


def _vang_kham(db, d):
    p = _phieu_kham(db, d)
    if p is None or p["phan_loai_sk"] is not None:
        flash("Chỉ ghi vắng khám cho phiếu chưa có kết quả.", "loi")
        return
    if core.parse_date(p["thoi_gian_co_mat"]) > core.today():
        flash("Chưa đến thời gian khám ghi trên giấy triệu tập.", "loi")
        return
    db.execute("UPDATE GIAYTRIEUTAP SET co_mat=0 WHERE so_giay=?", (p["so_giay"],))
    log("Sửa", "GIAYTRIEUTAP", {"so_giay": p["so_giay"], "truoc": p["co_mat"], "sau": 0})
    db.commit()
    flash(f"Đã ghi {p['ma_cd']} vắng khám sức khỏe.", "canh")


def _chot(db, d):
    """KS06: chốt kết quả khám đã có phân loại; tính mã kiểm tra SHA-256 (HMAC) cho từng phiếu."""
    ds = [r["ma_phieu"] for r in db.execute(
        "SELECT ma_phieu FROM PHIEUSUCKHOE WHERE ma_dot=? AND da_chot=0 AND phan_loai_sk IS NOT NULL",
        (d["ma_dot"],))]
    if not ds:
        flash("Không có kết quả khám nào chờ chốt.", "canh")
        return
    for ma in ds:
        db.execute("UPDATE PHIEUSUCKHOE SET da_chot=1, ma_kiem_tra=? WHERE ma_phieu=?",
                   (core.ma_kiem_tra_psk(db, ma), ma))
    log("Duyệt", "PHIEUSUCKHOE", {"ma_dot": d["ma_dot"], "so_phieu": len(ds), "ma_phieu": ds})
    db.commit()
    flash(f"Đã chốt {len(ds)} kết quả khám; sau khi chốt không được sửa (KS06). In danh sách công khai kết quả "
          f"trong {SO_NGAY_CONG_KHAI} ngày (khoản 6 Điều 40).", "ok")


@bp.route("/0204/cong-khai", methods=["GET", "POST"])
@need("02.04")
def f0204_cong_khai():
    """Danh sách công khai kết quả phân loại sức khỏe trong SO_NGAY_CONG_KHAI ngày (khoản 6 Điều 40): chỉ kết quả đã chốt,
    đúng mã kiểm tra (KS06); chỉ họ tên, năm sinh, thôn, phân loại – không đưa chỉ số khám chi tiết."""
    db = get_db()
    d = chon_dot(db)
    if d is None:
        return _khong_co_dot()
    ck = cong_khai(db, d)
    da_xuat = False
    if request.method == "POST":
        if ck["ds"]:
            log("Xuất báo cáo", "PHIEUSUCKHOE", {"mau": "CONG_KHAI_SK", "ma_dot": d["ma_dot"],
                                                 "so_cong_dan": len(ck["ds"]), "sai_ma": ck["sai_ma"]})
            db.commit()
            da_xuat = True
        else:
            flash("Chưa có kết quả khám đã chốt để công khai.", "loi")
    return page("m02/cong_khai.html", dots=_dots(db), d=d, ck=ck, da_xuat=da_xuat, ten_xa=core.TEN_XA,
                so_ngay=SO_NGAY_CONG_KHAI)


def _like(v: str) -> str:
    return v.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _ngay_chot(db, d):
    """Ngày bắt đầu công khai = lần chốt kết quả khám đầu tiên của đợt (nhật ký "Duyệt" PHIEUSUCKHOE).
    Dữ liệu cũ không có nhật ký thì ước tính theo ngày kết luận muộn nhất của phiếu đã chốt.
    Trả về (ngày, có_phải_ước_tính)."""
    r = db.execute("SELECT MIN(tg_thuchien) FROM NHATKY_HOATDONG WHERE hanhdong='Duyệt' "
                   "AND bang_tacdong='PHIEUSUCKHOE' AND noidung LIKE ? ESCAPE '\\'",  # nhật ký có thể bị cắt ở 500 ký tự
                   (f'%"ma_dot": "{_like(d["ma_dot"])}"%',)).fetchone()[0]
    if r is not None:
        return core.parse_date(str(r)[:10]), False
    r = db.execute("SELECT MAX(ngay_ket_luan) FROM PHIEUSUCKHOE WHERE ma_dot=? AND da_chot=1",
                   (d["ma_dot"],)).fetchone()[0]
    return (core.parse_date(str(r)[:10]), True) if r else (None, False)


def cong_khai(db, d) -> dict:
    ds, sai = [], []
    for p in db.execute(
            "SELECT p.ma_phieu, p.ma_kiem_tra, p.phan_loai_sk, c.ho_ten, c.ngay_sinh, t.ten_thon FROM PHIEUSUCKHOE p "
            "JOIN CONGDAN c ON c.ma_cd=p.ma_cd JOIN THON t ON t.ma_thon=c.ma_thon WHERE p.ma_dot=? AND p.da_chot=1 "
            "AND p.phan_loai_sk IS NOT NULL ORDER BY t.ma_thon, c.ho_ten", (d["ma_dot"],)):
        (ds if core.psk_dung_ma(db, p) else sai).append(p)
    tu, uoc_tinh = _ngay_chot(db, d)
    den = tu + timedelta(days=SO_NGAY_CONG_KHAI - 1) if tu else None   # đủ 20 ngày tính cả ngày đầu và cuối
    con = (den - core.today()).days + 1 if den else None                # số ngày niêm yết còn lại, kể cả hôm nay
    return {"ds": ds, "sai_ma": [p["ma_phieu"] for p in sai], "sai_ten": [p["ho_ten"] for p in sai], "tu": tu, "den": den, "uoc_tinh": uoc_tinh,
            "con_ngay": con, "dat": sum(1 for p in ds if p["phan_loai_sk"] <= core.PHAN_LOAI_DAT_TOI_DA)}


# ---------------------------------------------------------------- 02.05
@bp.route("/0205", methods=["GET", "POST"])
@need("02.05")
def f0205():
    """Ghi kết quả phúc tra của đơn vị nhận quân; trả về thì chuyển danh sách bù đổi (04.04)."""
    db = get_db()
    d = chon_dot(db)
    if d is None:
        return _khong_co_dot()
    if request.method == "POST":
        if d["ma_dot"] != core.dot_buoc_9(db):
            flash("Chỉ ghi phúc tra cho đợt vừa giao quân (bước 9).", "loi")
        else:
            _phuc_tra(db, d)
        return _ve("m02.f0205", d)
    rows = db.execute(
        "SELECT l.so_lenh, l.ma_cd, l.ngay_giao_nhan, l.don_vi_nhan, l.kq_giao_nhan, c.ho_ten, c.tinh_trang, "
        "p.ma_phieu, p.phan_loai_sk, p.kq_phuc_tra FROM LENHGOI l JOIN CONGDAN c ON c.ma_cd=l.ma_cd "
        "LEFT JOIN PHIEUSUCKHOE p ON p.ma_cd=l.ma_cd AND p.ma_dot=l.ma_dot "
        "WHERE l.ma_dot=? AND l.kq_giao_nhan IN ('DA_GIAO','TRA_VE') ORDER BY l.so_lenh", (d["ma_dot"],)).fetchall()
    cho_bu = db.execute(
        "SELECT l.so_lenh, l.ma_cd, c.ho_ten FROM LENHGOI l JOIN CONGDAN c ON c.ma_cd=l.ma_cd WHERE l.ma_dot=? "
        "AND l.kq_giao_nhan='TRA_VE' AND NOT EXISTS (SELECT 1 FROM LENHGOI t WHERE t.so_lenh_thay=l.so_lenh)",
        (d["ma_dot"],)).fetchall()
    return page("m02/f0205.html", dots=_dots(db), d=d, rows=rows, cho_bu=cho_bu)


def _phuc_tra(db, d):
    so_lenh, kq = form_str("so_lenh"), form_str("kq_phuc_tra")
    lenh = db.execute("SELECT * FROM LENHGOI WHERE so_lenh=? AND ma_dot=?", (so_lenh, d["ma_dot"])).fetchone()
    phieu = db.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot=?",
                       (lenh["ma_cd"], d["ma_dot"])).fetchone() if lenh else None
    loi = None
    if lenh is None or lenh["kq_giao_nhan"] != "DA_GIAO":
        loi = "Chỉ phúc tra công dân đã giao cho đơn vị nhận quân (Điều 34, 35)."
    elif phieu is None:
        loi = "Công dân không có phiếu sức khỏe trong đợt."
    elif phieu["kq_phuc_tra"]:
        loi = f"Đã ghi kết quả phúc tra ({phieu['kq_phuc_tra']}), không ghi lại."
    elif kq not in ("DAT", "TRA_VE"):
        loi = "Kết quả phúc tra phải là DAT hoặc TRA_VE."
    elif kq == "TRA_VE" and not form_str("ly_do"):
        loi = "Ghi lý do trả về theo kết quả phúc tra của đơn vị."
    if loi:
        flash(loi, "loi")
        return
    db.execute("UPDATE PHIEUSUCKHOE SET kq_phuc_tra=? WHERE ma_phieu=?", (kq, phieu["ma_phieu"]))
    noidung = {"ma_phieu": phieu["ma_phieu"], "so_lenh": so_lenh, "truoc": None, "sau": kq}
    if kq == "TRA_VE":
        cd = db.execute("SELECT tinh_trang, nam_nhap_ngu, don_vi_nhap_ngu FROM CONGDAN WHERE ma_cd=?",
                        (lenh["ma_cd"],)).fetchone()
        db.execute("UPDATE LENHGOI SET kq_giao_nhan='TRA_VE' WHERE so_lenh=?", (so_lenh,))
        db.execute("UPDATE CONGDAN SET tinh_trang='DA_DK', nam_nhap_ngu=NULL, don_vi_nhap_ngu=NULL WHERE ma_cd=?",
                   (lenh["ma_cd"],))
        noidung.update(ly_do=form_str("ly_do"), lenh={"truoc": "DA_GIAO", "sau": "TRA_VE"},
                       congdan={"truoc": dict(cd), "sau": {"tinh_trang": "DA_DK"}})
    log("Sửa", "PHIEUSUCKHOE,LENHGOI,CONGDAN" if kq == "TRA_VE" else "PHIEUSUCKHOE", noidung)
    db.commit()
    if kq == "TRA_VE":
        flash(f"Đã ghi trả về {lenh['ma_cd']} (lệnh {so_lenh}); chuyển danh sách bù đổi (04.04).", "canh")
    else:
        flash(f"Đã ghi phúc tra đạt cho {lenh['ma_cd']}.", "ok")
