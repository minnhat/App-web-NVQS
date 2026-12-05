"""M05 – Báo cáo (số liệu cho bước 10): 05.01 MB08, 05.02 MB10. KS04, KS08, KS12."""
from __future__ import annotations

from datetime import date

from flask import Blueprint, flash, redirect, request, url_for

import core
from kiemsoat import chon_dot, form_str, get_db, log, need, page

bp = Blueprint("m05", __name__, url_prefix="/bao-cao")

TEN_XA = core.TEN_XA
QUY_THANG_CUOI = {1: 3, 2: 6, 3: 9, 4: 12}
NGAY_CUOI_THANG = {3: 31, 6: 30, 9: 30, 12: 31}


# ---------------------------------------------------------------- 05.01 MB08
@bp.route("/0501", methods=["GET", "POST"])
@need("05.01")
def f0501():
    """MB08: chỉ gồm kết quả đủ điều kiện Hội đồng đã thông qua, đúng mã kiểm tra (KS08, KS12)."""
    db = get_db()
    d = chon_dot(db)
    if d is None:
        flash("Chưa có đợt tuyển quân (K01).", "loi")
        return redirect(url_for("trang_chu"))
    bc = bao_cao_mb08(db, d)
    da_xuat = False
    if request.method == "POST":
        log("Xuất báo cáo", "XETDUYET", {"mau": "MB08", "ma_dot": d["ma_dot"], "so_cong_dan": len(bc["ds"]),
                                         "sai_ma": bc["sai_ma"], "so_bc": form_str("so_bc")[:20]})
        db.commit()
        da_xuat = True
    return page("m05/f0501.html", dots=_dots(db), d=d, bc=bc, da_xuat=da_xuat, so_bc=form_str("so_bc")[:20],
                ten_xa=TEN_XA)


def _dots(db):
    return db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()


def bao_cao_mb08(db, d) -> dict:
    ds, sai = [], []
    for x in db.execute(
            "SELECT x.*, c.ho_ten, c.ngay_sinh, c.trinh_do_vh, t.ten_thon, p.phan_loai_sk, p.ma_phieu, "
            "p.ma_kiem_tra psk_ma, "
            "EXISTS (SELECT 1 FROM DONTINHNGUYEN n WHERE n.ma_cd=x.ma_cd AND n.ma_dot=x.ma_dot) tinh_nguyen "
            "FROM XETDUYET x JOIN CONGDAN c ON c.ma_cd=x.ma_cd JOIN THON t ON t.ma_thon=c.ma_thon "
            "LEFT JOIN PHIEUSUCKHOE p ON p.ma_cd=x.ma_cd AND p.ma_dot=x.ma_dot WHERE x.ma_dot=? AND x.du_dieu_kien=1 "
            "AND x.tt_xet_duyet IN ('HD_THONG_QUA','TINH_PD') ORDER BY p.phan_loai_sk, c.ho_ten", (d["ma_dot"],)):
        (ds if _dung_ma(db, x) else sai).append(x)
    da_kham = db.execute("SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_dot=? AND phan_loai_sk IS NOT NULL",
                         (d["ma_dot"],)).fetchone()[0]
    return {"ds": ds, "sai_ma": [x["ma_xd"] for x in sai], "sai_ten": [x["ho_ten"] for x in sai], "da_kham": da_kham,
            "tinh_nguyen": sum(1 for x in ds if x["tinh_nguyen"])}


def _dung_ma(db, x) -> bool:
    """KS08, KS12: cả kết quả xét duyệt lẫn kết quả khám (phân loại sức khỏe in ra) phải đúng mã kiểm tra."""
    if not core.xd_dung_ma(db, x) or x["ma_phieu"] is None:
        return False
    return core.psk_dung_ma(db, {"ma_phieu": x["ma_phieu"], "ma_kiem_tra": x["psk_ma"]})


# ---------------------------------------------------------------- 05.02 MB10
@bp.route("/0502", methods=["GET", "POST"])
@need("05.02")
def f0502():
    """MB10: công dân đã nhập ngũ còn trong thời hạn phục vụ 24 tháng (Điều 21) tính đến cuối kỳ."""
    db = get_db()
    ky = _ky_bao_cao()
    ky_hop_le = ky is not None
    if not ky_hop_le:
        flash("Kỳ báo cáo không hợp lệ (quý 1 – 4, năm 2000 – 2100).", "loi")
        ky = _ky_bao_cao(mac_dinh=True)
    bc = bao_cao_mb10(db, ky["cuoi_ky"])
    da_xuat = False
    if request.method == "POST" and ky_hop_le:
        log("Xuất báo cáo", "LENHGOI,CONGDAN", {"mau": "MB10", "cuoi_ky": ky["cuoi_ky"].isoformat(),
                                                "so_cong_dan": len(bc["ds"]), "so_bc": form_str("so_bc")[:20]})
        db.commit()
        da_xuat = True
    return page("m05/f0502.html", ky=ky, ky_hop_le=ky_hop_le, bc=bc, da_xuat=da_xuat, so_bc=form_str("so_bc")[:20], ten_xa=TEN_XA)


def _ky_bao_cao(mac_dinh: bool = False) -> dict | None:
    hom_nay = core.today()
    loai = "nam" if mac_dinh else (request.values.get("loai") or "nam")
    try:
        nam = hom_nay.year if mac_dinh else int(request.values.get("nam") or hom_nay.year)
        quy = 0 if loai == "nam" else int(request.values.get("quy") or (hom_nay.month - 1) // 3 + 1)
    except ValueError:
        return None
    if loai not in ("nam", "quy") or not 2000 <= nam <= 2100 or (loai == "quy" and quy not in QUY_THANG_CUOI):
        return None
    thang = 12 if loai == "nam" else QUY_THANG_CUOI[quy]
    return {"loai": loai, "nam": nam, "quy": quy, "cuoi_ky": date(nam, thang, NGAY_CUOI_THANG[thang])}


def bao_cao_mb10(db, cuoi_ky: date) -> dict:
    """Tính theo lệnh gọi đã giao nhận (LENHGOI.kq_giao_nhan = DA_GIAO) và ngày giao nhận, không theo tình trạng
    hiện tại của công dân, để báo cáo kỳ cũ in lại vẫn cho cùng kết quả. Lệnh bị trả về (TRA_VE) không tính."""
    ds, thieu_ngay = [], []
    for r in db.execute(
            "SELECT c.ma_cd, c.ho_ten, c.ngay_sinh, c.don_vi_nhap_ngu, t.ten_thon, l.so_lenh, l.ngay_giao_nhan "
            "FROM LENHGOI l JOIN CONGDAN c ON c.ma_cd=l.ma_cd JOIN THON t ON t.ma_thon=c.ma_thon "
            "WHERE l.kq_giao_nhan='DA_GIAO' ORDER BY l.ngay_giao_nhan, c.ho_ten"):
        vao = core.parse_date(r["ngay_giao_nhan"])
        if vao is None:
            thieu_ngay.append(r["so_lenh"])
            continue
        ra = core.add_months(vao, core.THANG_PHUC_VU)
        if vao <= cuoi_ky < ra:
            ds.append({**dict(r), "nam_nhap_ngu": vao.year, "ngay_nhap_ngu": vao, "xuat_ngu": ra})
    theo_nam: dict[int, dict] = {}
    for r in ds:
        n = theo_nam.setdefault(r["nam_nhap_ngu"], {"so": 0, "xuat_ngu": set()})
        n["so"] += 1
        n["xuat_ngu"].add(r["xuat_ngu"])
    tong_hop = [{"nam": k, "so": v["so"], "xuat_ngu": sorted(v["xuat_ngu"])} for k, v in sorted(theo_nam.items())]
    return {"ds": ds, "tong_hop": tong_hop, "thieu_ngay": thieu_ngay}
