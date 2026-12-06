"""M01 – Quản lý nguồn nhập ngũ (bước 1): 01.01 – 01.05. KS03, KS04, KS09, KS11."""
from __future__ import annotations
import io
import json

from flask import Blueprint, abort, flash, redirect, request, send_file, url_for
from backend.chungtu import receive
from backend import core, nhapnguon
from backend.kiemsoat import form_str, get_db, log, need, page
bp = Blueprint("m01", __name__, url_prefix="/nguon")


@bp.route("/0101", methods=["GET", "POST"])
@need("01.01")
def f0101():
    if request.method == "POST" and "so_cccd" in request.form:
        _them_cong_dan(get_db())
        return redirect(url_for("m01.f0101"))
    return receive("0101")


def _them_cong_dan(db):
    db.execute("BEGIN IMMEDIATE")
    data = {k: form_str(k) for k in ("ho_ten", "ngay_sinh", "so_cccd", "ma_thon", "noi_thuong_tru",
                                     "trinh_do_vh", "nghe_nghiep", "que_quan", "ma_th")}
    loi = core.check_cd(db, data)
    if not loi and not db.execute("SELECT 1 FROM THON WHERE ma_thon=?", (data["ma_thon"],)).fetchone():
        loi.append("KS03: Thôn không có trong danh mục.")
    th = None
    if data["ma_th"]:
        th = db.execute("SELECT * FROM TRUONGHOP WHERE ma_th=? AND loai_th IN ('KHONG_DK','MIEN_DK')",
                        (data["ma_th"],)).fetchone()
        if th is None:
            loi.append("Trường hợp không được đăng ký/miễn đăng ký không hợp lệ.")
    if form_str("gioi_tinh","Nam") not in ("Nam","Nữ"):
        loi.append("Giới tính không hợp lệ.")
    if loi:
        db.rollback()
        for e in loi:
            flash(e, "loi")
        return
    tinh_trang = form_str("tinh_trang", "TRONG_DIEN")
    if tinh_trang not in ("TRONG_DIEN","DA_DK","MIEN","RA_KHOI_DS"):
        db.rollback()
        flash("Tình trạng hồ sơ không hợp lệ.", "loi")
        return
    ma = core.next_id(db, "CONGDAN", "ma_cd", "CD", 4)
    db.execute("INSERT INTO CONGDAN (ma_cd, so_cccd, ho_ten, ngay_sinh, gioi_tinh, quoc_tich, que_quan, "
               "noi_thuong_tru, nghe_nghiep, trinh_do_vh, ma_thon, tinh_trang) "
               "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
               (ma, data["so_cccd"], data["ho_ten"], data["ngay_sinh"], ("Nu" if form_str("gioi_tinh", "Nam") == "Nữ" else "Nam"), form_str("quoc_tich","Việt Nam"),data["que_quan"] or None,
                data["noi_thuong_tru"], data["nghe_nghiep"] or None, data["trinh_do_vh"] or None,
                data["ma_thon"], tinh_trang))
    log("Thêm", "CONGDAN", {"ma_cd": ma, "so_cccd": data["so_cccd"], "tinh_trang": tinh_trang,
                            "ma_th": data["ma_th"] or None, "can_cu": th["can_cu"] if th else None})
    db.commit()
    flash(f"Đã lưu hồ sơ công dân {ma}.", "ok")


@bp.route("/0102", methods=["GET", "POST"])
@need("01.02")
def f0102():
    return receive("0102")


@bp.route("/0103", methods=["GET", "POST"])
@need("01.03")
def f0103():
    return receive("0103")


@bp.route("/0104", methods=["GET", "POST"])
@need("01.04")
def f0104():
    return receive("0104")


@bp.route("/0105", methods=["GET", "POST"])
@need("01.05")
def f0105():
    return receive("0105")

@bp.route("/bo-ho-so", methods=["GET", "POST"])
@need("01.01")
def nhap_bo_ho_so():
    return nhapnguon.screen()


@bp.get("/bo-ho-so/<int:ident>")
@bp.get("/bo-ho-so/<int:ident>/tep", endpoint="tep_bo_ho_so")
@need("01.01")
def xem_bo_ho_so(ident):
    db = get_db()
    source = db.execute("SELECT * FROM CHUNGTU WHERE id=? AND ma_cn=?", (ident, nhapnguon.SOURCE_CODE)).fetchone()
    if source is None:
        abort(404)
    if request.endpoint == "m01.tep_bo_ho_so":
        return send_file(io.BytesIO(source["tep"]), mimetype=nhapnguon.XLSX_TYPE, as_attachment=True,
                         download_name=source["ten_tep"])
    members = [(row["ma_cd"], json.loads(row["ban_chup"])) for row in db.execute(
        "SELECT ma_cd,ban_chup FROM CT_CHUNGTU WHERE id=? ORDER BY rowid", (ident,))]
    return page("m01/bo_ho_so.html", source=source, members=members, code="0101")
