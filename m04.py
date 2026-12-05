"""M04 – Gọi nhập ngũ, giao nhận quân (bước 6 – 9): 04.01 – 04.04. KS08, KS09, KS10, KS11."""
from __future__ import annotations

import sqlite3

from flask import Blueprint, flash, redirect, request, url_for

import core
from kiemsoat import chon_dot, form_str, get_db, la_dot_hien_tai, log, need, page, stamp

bp = Blueprint("m04", __name__, url_prefix="/goi-nhap-ngu")

DIEN_GOI = ("CHINH_THUC", "DU_PHONG")
KQ_GIAO_NHAN = ("DA_GIAO", "VANG")
NGUOI_KY = "Chủ tịch UBND xã"
DIA_DIEM = "Điểm giao nhận quân"


def _dots(db):
    return db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()


def _dot(db):
    d = chon_dot(db)
    if d is None:
        flash("Chưa có đợt tuyển quân (K01).", "loi")
    return d


def _ve(endpoint: str, d):
    return redirect(url_for(endpoint, dot=d["ma_dot"]))


def _chi_dot(db, d, ma_dot_cho_phep: str | None, thong_bao: str) -> bool:
    if d["ma_dot"] == ma_dot_cho_phep:
        return True
    flash(thong_bao, "loi")
    return False


def _cap_nhat_ma(db, ma_xd: str):
    db.execute("UPDATE XETDUYET SET ma_kiem_tra=? WHERE ma_xd=?", (core.ma_kiem_tra_xd(db, ma_xd), ma_xd))


# ---------------------------------------------------------------- 04.01
@bp.route("/0401", methods=["GET", "POST"])
@need("04.01")
def f0401():
    """Chốt quân số chính thức, dự phòng theo quyết định danh sách của cấp tỉnh (khoản 3 Điều 34), KS09."""
    db = get_db()
    d = _dot(db)
    if d is None:
        return redirect(url_for("trang_chu"))
    if request.method == "POST":
        if _chi_dot(db, d, core.dot_hien_tai(db)["ma_dot"], "Chỉ chốt quân số cho đợt tuyển quân đang thực hiện."):
            _chot_quan_so(db, d)
        return _ve("m04.f0401", d)
    rows = db.execute(
        "SELECT x.*, c.ho_ten, c.ngay_sinh, p.phan_loai_sk FROM XETDUYET x JOIN CONGDAN c ON c.ma_cd=x.ma_cd "
        "LEFT JOIN PHIEUSUCKHOE p ON p.ma_cd=x.ma_cd AND p.ma_dot=x.ma_dot WHERE x.ma_dot=? AND x.du_dieu_kien=1 "
        "AND x.tt_xet_duyet IN ('HD_THONG_QUA','TINH_PD') ORDER BY p.phan_loai_sk, x.ma_cd", (d["ma_dot"],)).fetchall()
    co_lenh = db.execute("SELECT 1 FROM LENHGOI WHERE ma_dot=?", (d["ma_dot"],)).fetchone() is not None
    return page("m04/f0401.html", dots=_dots(db), d=d, rows=rows, co_lenh=co_lenh, dien=DIEN_GOI,
                hien_tai=la_dot_hien_tai(db, d))


def _kiem_chot(db, d, so_qd: str, chon: dict, ung_vien: dict) -> str | None:
    if not so_qd:
        return "KS09: bắt buộc số quyết định danh sách gọi nhập ngũ của Chủ tịch UBND cấp tỉnh."
    if len(so_qd) > 20:
        return "Số quyết định tối đa 20 ký tự."
    if db.execute("SELECT 1 FROM LENHGOI WHERE ma_dot=?", (d["ma_dot"],)).fetchone():
        return "Đã lập lệnh gọi nhập ngũ, không chốt lại quân số (bù đổi ở 04.04)."
    if any(v not in DIEN_GOI for v in chon.values()):
        return "Diện gọi phải là CHINH_THUC hoặc DU_PHONG."
    la = [m for m in chon if m not in ung_vien]
    if la:
        return f"KS09: {', '.join(la[:5])} không thuộc danh sách đủ điều kiện đã được Hội đồng thông qua."
    so_ct = sum(1 for v in chon.values() if v == "CHINH_THUC")
    if so_ct > d["chi_tieu"]:
        return f"KS09: số chính thức ({so_ct}) vượt chỉ tiêu ({d['chi_tieu']}) (khoản 3 Điều 34)."
    sai = [m for m, x in ung_vien.items() if (m in chon or x["dien_goi"]) and not core.xd_dung_ma(db, x)]
    if sai:
        return f"KS08: kết quả xét duyệt của {', '.join(sai[:5])} bị sửa ngoài quy trình (sai mã kiểm tra); không chốt."
    return None


def _chot_quan_so(db, d):
    ung_vien = {r["ma_cd"]: r for r in db.execute(
        "SELECT * FROM XETDUYET WHERE ma_dot=? AND du_dieu_kien=1 AND tt_xet_duyet IN ('HD_THONG_QUA','TINH_PD')",
        (d["ma_dot"],))}
    chon = {k[len("dien_"):]: v for k, v in request.form.items() if k.startswith("dien_") and v}
    so_qd = form_str("so_qd_ds_tinh")
    loi = _kiem_chot(db, d, so_qd, chon, ung_vien)
    if loi:
        flash(loi, "loi")
        return
    for ma_cd, x in ung_vien.items():
        moi = chon.get(ma_cd)
        tt = "TINH_PD" if moi else "HD_THONG_QUA"
        truoc = {"dien_goi": x["dien_goi"], "tt_xet_duyet": x["tt_xet_duyet"], "so_qd_ds_tinh": x["so_qd_ds_tinh"]}
        sau = {"dien_goi": moi, "tt_xet_duyet": tt, "so_qd_ds_tinh": so_qd if moi else None}
        if truoc == sau:
            continue
        db.execute("UPDATE XETDUYET SET dien_goi=?, tt_xet_duyet=?, so_qd_ds_tinh=? WHERE ma_xd=?",
                   (*sau.values(), x["ma_xd"]))
        _cap_nhat_ma(db, x["ma_xd"])
        log("Sửa", "XETDUYET", {"ma_xd": x["ma_xd"], "ma_cd": ma_cd, "truoc": truoc, "sau": sau})
    db.commit()
    so_ct = sum(1 for v in chon.values() if v == "CHINH_THUC")
    flash(f"Đã chốt quân số theo QĐ {so_qd}: {so_ct} chính thức, {len(chon) - so_ct} dự phòng "
          f"(chỉ tiêu {d['chi_tieu']}).", "ok")


# ---------------------------------------------------------------- 04.02
@bp.route("/0402", methods=["GET", "POST"])
@need("04.02")
def f0402():
    """Lập lệnh gọi nhập ngũ (MB09) cho diện chính thức chưa có lệnh; giao trước 15 ngày (khoản 6 Điều 34)."""
    db = get_db()
    d = _dot(db)
    if d is None:
        return redirect(url_for("trang_chu"))
    if request.method == "POST":
        if _chi_dot(db, d, core.dot_hien_tai(db)["ma_dot"], "Chỉ lập lệnh cho đợt tuyển quân đang thực hiện."):
            chua = {r["ma_cd"] for r in _chinh_thuc_chua_lenh(db, d)}
            chon = request.form.getlist("ma_cd")
            for m in [m for m in chon if m not in chua]:
                flash(f"KS09: {m} không thuộc diện chính thức hoặc đã có lệnh gọi.", "loi")
            hop_le = [m for m in chon if m in chua]
            if hop_le or not chon:
                lap_lenh(db, d, hop_le)
        return _ve("m04.f0402", d)
    lenh = db.execute("SELECT l.*, c.ho_ten FROM LENHGOI l JOIN CONGDAN c ON c.ma_cd=l.ma_cd WHERE l.ma_dot=? "
                      "ORDER BY l.so_lenh", (d["ma_dot"],)).fetchall()
    return page("m04/f0402.html", dots=_dots(db), d=d, chua=_chinh_thuc_chua_lenh(db, d), lenh=lenh,
                hien_tai=la_dot_hien_tai(db, d), nguoi_ky=NGUOI_KY, dia_diem=DIA_DIEM)


def _chinh_thuc_chua_lenh(db, d):
    return db.execute(
        "SELECT x.ma_cd, c.ho_ten, c.ngay_sinh FROM XETDUYET x JOIN CONGDAN c ON c.ma_cd=x.ma_cd WHERE x.ma_dot=? "
        "AND x.dien_goi='CHINH_THUC' AND x.tt_xet_duyet='TINH_PD' AND NOT EXISTS (SELECT 1 FROM LENHGOI l "
        "WHERE l.ma_cd=x.ma_cd AND l.ma_dot=x.ma_dot) ORDER BY x.ma_cd", (d["ma_dot"],)).fetchall()


def _kiem_lenh(d, ds: list[str], ngay_ky: str, tg: str, nguoi_ky: str, dia_diem: str, bo_sung: bool) -> str | None:
    if not ds:
        return "Chưa chọn công dân nào."
    loi = core.kiem_15(ngay_ky, tg)
    if loi:
        return loi
    if core.parse_datetime(tg) is None:
        return "Thời gian có mặt không hợp lệ."
    if core.parse_date(ngay_ky) < core.today():
        return "Ngày ký (giao lệnh) không được trước ngày hiện tại."
    giao = core.parse_date(d["ngay_giao_quan"])
    if not bo_sung and giao and core.parse_date(tg) > giao:
        return f"Thời gian có mặt không được sau ngày giao quân ({giao:%d/%m/%Y})."
    if not nguoi_ky or not dia_diem or len(nguoi_ky) > 60 or len(dia_diem) > 150:
        return "Thiếu (hoặc quá dài) người ký, địa điểm có mặt."
    return None


def _xd_sai_ma(db, d, ds: list[str]) -> list[str]:
    """KS08: kết quả xét duyệt của người được gọi phải đúng mã kiểm tra."""
    sai = []
    for ma_cd in ds:
        x = db.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (ma_cd, d["ma_dot"])).fetchone()
        if x is None or not core.xd_dung_ma(db, x):
            sai.append(ma_cd)
    return sai


def lap_lenh(db, d, ds: list[str], so_lenh_thay: str | None = None) -> list[str]:
    """Lập lệnh gọi nhập ngũ (MB09); dùng cho 04.02 và lệnh bổ sung 04.04 (so_lenh_thay, KS10)."""
    sai = _xd_sai_ma(db, d, ds)
    if sai:
        flash(f"KS08: kết quả xét duyệt của {', '.join(sai[:5])} bị sửa ngoài quy trình (sai mã kiểm tra); không lập lệnh.", "loi")
        return []
    ngay_ky, tg = form_str("ngay_ky"), form_str("thoi_gian_co_mat")
    nguoi_ky, dia_diem = form_str("nguoi_ky") or NGUOI_KY, form_str("dia_diem") or DIA_DIEM
    loi = _kiem_lenh(d, ds, ngay_ky, tg, nguoi_ky, dia_diem, so_lenh_thay is not None)
    if loi:
        flash(loi, "loi")
        return []
    tg_str = core.parse_datetime(tg).strftime("%Y-%m-%d %H:%M:%S")
    nk = core.parse_date(ngay_ky).isoformat()
    ma_nd, ten_nd = stamp()
    da_lap = []
    for ma_cd in ds:
        so = core.next_id(db, "LENHGOI", "so_lenh", f"LG{d['nam_tuyen_quan']}-", 3)
        try:
            db.execute("INSERT INTO LENHGOI (so_lenh, ma_cd, ma_dot, so_lenh_thay, ngay_ky, nguoi_ky, thoi_gian_co_mat, "
                       "dia_diem, ma_nd, ten_nd) VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (so, ma_cd, d["ma_dot"], so_lenh_thay, nk, nguoi_ky, tg_str, dia_diem, ma_nd, ten_nd))
        except sqlite3.IntegrityError as e:
            flash(f"{ma_cd}: không lập được lệnh ({e}).", "loi")
            continue
        da_lap.append(so)
    if da_lap:
        log("Thêm", "LENHGOI", {"ma_dot": d["ma_dot"], "so_lenh": da_lap, "so_lenh_thay": so_lenh_thay})
        db.commit()
        flash(f"Đã lập {len(da_lap)} lệnh gọi nhập ngũ ({da_lap[0]}…).", "ok")
    return da_lap


# ---------------------------------------------------------------- 04.03
@bp.route("/0403", methods=["GET", "POST"])
@need("04.03")
def f0403():
    """Ghi kết quả giao nhận quân theo biên bản (khoản 2 Điều 35); đã giao → Đã nhập ngũ."""
    db = get_db()
    d = _dot(db)
    if d is None:
        return redirect(url_for("trang_chu"))
    if request.method == "POST":
        if _chi_dot(db, d, core.dot_buoc_9(db), "Chỉ ghi giao nhận cho đợt đã đến ngày giao quân (bước 8)."):
            _giao_nhan(db, d)
        return _ve("m04.f0403", d)
    lenh = db.execute("SELECT l.*, c.ho_ten, c.tinh_trang FROM LENHGOI l JOIN CONGDAN c ON c.ma_cd=l.ma_cd "
                      "WHERE l.ma_dot=? ORDER BY l.kq_giao_nhan IS NOT NULL, l.so_lenh", (d["ma_dot"],)).fetchall()
    return page("m04/f0403.html", dots=_dots(db), d=d, lenh=lenh, kq=KQ_GIAO_NHAN)


def _kiem_giao_nhan(l, cd, kq: str, ngay, don_vi: str) -> str | None:
    if l is None:
        return "Chỉ cập nhật lệnh gọi đã lập trong đợt (Bảng 4.6 bước 8)."
    if l["kq_giao_nhan"]:
        return f"Lệnh đã có kết quả giao nhận ({l['kq_giao_nhan']}); trả về ghi ở 02.05."
    if kq not in KQ_GIAO_NHAN:
        return "Kết quả giao nhận phải là DA_GIAO hoặc VANG."
    if ngay is None or ngay > core.today():
        return "Ngày giao nhận không hợp lệ (không sau ngày hiện tại)."
    if ngay < core.parse_date(l["thoi_gian_co_mat"]):
        return "Ngày giao nhận trước thời gian có mặt ghi trên lệnh."
    if kq == "DA_GIAO" and (not don_vi or len(don_vi) > 100):
        return "Đã giao thì phải ghi đơn vị nhận quân (tối đa 100 ký tự)."
    if kq == "DA_GIAO" and cd["tinh_trang"] != "DA_DK":
        return f"Công dân đang ở tình trạng {cd['tinh_trang']}, không ghi đã giao quân."
    return None


def _giao_nhan(db, d):
    so_lenh, kq, don_vi = form_str("so_lenh"), form_str("kq_giao_nhan"), form_str("don_vi_nhan")
    ngay = core.parse_date(form_str("ngay_giao_nhan"))
    lenh = db.execute("SELECT * FROM LENHGOI WHERE so_lenh=? AND ma_dot=?", (so_lenh, d["ma_dot"])).fetchone()
    cd = db.execute("SELECT tinh_trang, nam_nhap_ngu, don_vi_nhap_ngu FROM CONGDAN WHERE ma_cd=?",
                    (lenh["ma_cd"],)).fetchone() if lenh else None
    loi = _kiem_giao_nhan(lenh, cd, kq, ngay, don_vi)
    if loi:
        flash(loi, "loi")
        return
    da_giao = kq == "DA_GIAO"
    db.execute("UPDATE LENHGOI SET kq_giao_nhan=?, ngay_giao_nhan=?, don_vi_nhan=?, co_mat=? WHERE so_lenh=?",
               (kq, ngay.isoformat(), don_vi or None, int(da_giao), so_lenh))
    noidung = {"so_lenh": so_lenh, "truoc": {"kq_giao_nhan": None},
               "sau": {"kq_giao_nhan": kq, "ngay_giao_nhan": ngay.isoformat(), "don_vi_nhan": don_vi or None}}
    if da_giao:
        db.execute("UPDATE CONGDAN SET tinh_trang='DA_NHAP_NGU', nam_nhap_ngu=?, don_vi_nhap_ngu=? WHERE ma_cd=?",
                   (d["nam_tuyen_quan"], don_vi, lenh["ma_cd"]))
        noidung["congdan"] = {"truoc": dict(cd), "sau": {"tinh_trang": "DA_NHAP_NGU",
                                                          "nam_nhap_ngu": d["nam_tuyen_quan"], "don_vi_nhap_ngu": don_vi}}
    log("Sửa", "LENHGOI,CONGDAN" if da_giao else "LENHGOI", noidung)
    db.commit()
    if da_giao:
        flash(f"Đã ghi giao quân {lenh['ma_cd']} cho {don_vi}; công dân đã nhập ngũ.", "ok")
    else:
        flash(f"Đã ghi {lenh['ma_cd']} vắng mặt khi giao nhận quân; xem xét xử lý, bù đổi.", "canh")


# ---------------------------------------------------------------- 04.04
@bp.route("/0404", methods=["GET", "POST"])
@need("04.04")
def f0404():
    """Bù đổi: lập lệnh gọi bổ sung cho công dân dự phòng thay lệnh bị trả về (KS10)."""
    db = get_db()
    d = _dot(db)
    if d is None:
        return redirect(url_for("trang_chu"))
    if request.method == "POST":
        if _chi_dot(db, d, core.dot_buoc_9(db), "Chỉ bù đổi cho đợt vừa giao quân (bước 9)."):
            _bu_doi(db, d)
        return _ve("m04.f0404", d)
    bo_sung = db.execute(
        "SELECT l.*, c.ho_ten FROM LENHGOI l JOIN CONGDAN c ON c.ma_cd=l.ma_cd WHERE l.ma_dot=? "
        "AND l.so_lenh_thay IS NOT NULL ORDER BY l.so_lenh", (d["ma_dot"],)).fetchall()
    return page("m04/f0404.html", dots=_dots(db), d=d, tra_ve=_lenh_cho_bu(db, d), du_phong=_du_phong(db, d),
                bo_sung=bo_sung, dia_diem=DIA_DIEM)


def _lenh_cho_bu(db, d):
    return db.execute(
        "SELECT l.so_lenh, l.ma_cd, c.ho_ten FROM LENHGOI l JOIN CONGDAN c ON c.ma_cd=l.ma_cd WHERE l.ma_dot=? "
        "AND l.kq_giao_nhan='TRA_VE' AND NOT EXISTS (SELECT 1 FROM LENHGOI t WHERE t.so_lenh_thay=l.so_lenh) "
        "ORDER BY l.so_lenh", (d["ma_dot"],)).fetchall()


def _du_phong(db, d):
    return db.execute(
        "SELECT x.ma_cd, c.ho_ten, c.ngay_sinh FROM XETDUYET x JOIN CONGDAN c ON c.ma_cd=x.ma_cd WHERE x.ma_dot=? "
        "AND x.dien_goi='DU_PHONG' AND c.tinh_trang='DA_DK' AND NOT EXISTS (SELECT 1 FROM LENHGOI l "
        "WHERE l.ma_cd=x.ma_cd AND l.ma_dot=x.ma_dot) ORDER BY x.ma_cd", (d["ma_dot"],)).fetchall()


def _bu_doi(db, d):
    thay, ma_cd = form_str("so_lenh_thay"), form_str("ma_cd")
    if thay not in {r["so_lenh"] for r in _lenh_cho_bu(db, d)}:
        flash("KS10: chỉ bù đổi cho lệnh bị trả về và chưa được bù.", "loi")
        return
    if ma_cd not in {r["ma_cd"] for r in _du_phong(db, d)}:
        flash("KS10: chỉ bù bằng công dân diện dự phòng chưa có lệnh gọi.", "loi")
        return
    lap_lenh(db, d, [ma_cd], so_lenh_thay=thay)
