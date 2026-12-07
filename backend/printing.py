"""Trang in mẫu biểu: MB02 giấy triệu tập (Hình 1.2), MB04 giấy chứng nhận đăng ký NVQS (Hình 1.7),
MB09 lệnh gọi nhập ngũ (Hình 1.13). Kiểm tra quyền theo chức năng lập văn bản (KS02), ghi nhật ký khi in (KS04)."""
from __future__ import annotations

import unicodedata

from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from backend import core
from backend import rights
from backend.kiemsoat import get_db, has, khong_quyen, log, page

bp = Blueprint("printing", __name__, url_prefix="/in")

# Chức năng lập từng loại văn bản (Bảng 2.2): người có quyền chức năng đó mới được in
CN_GIAY = {"DANG_KY": "01.01.02", "SO_TUYEN": "02.02.01", "KHAM_SK": "02.02.03"}
CN_GCN = "01.01.03"
CN_LENH = ("04.04.02",)   # gồm cả lệnh gọi bổ sung
MUC_DICH = {
    "DANG_KY": "Đăng ký nghĩa vụ quân sự lần đầu",
    "SO_TUYEN": "Sơ tuyển sức khỏe nghĩa vụ quân sự",
    "KHAM_SK": "Khám sức khỏe nghĩa vụ quân sự",
}
# Quan hệ nhập tự do ở 01.03 ("Cha đẻ", "Bố", "Mẹ đẻ"…): so theo từ đầu tiên đã chuẩn hóa NFC
CHA, ME = ("cha", "bố", "ba"), ("mẹ", "má")


def _quyen(*ma_cn: str):
    """KS02 cho trang in: cần đăng nhập và có quyền một trong các chức năng lập văn bản."""
    if g.get("user") is None:
        return redirect(url_for("dang_nhap", next=request.path))
    co = next((m for m in ma_cn if has(m)), None)
    if co is None:
        return khong_quyen(ma_cn[0])
    g.cn = rights.BY_MA[co]
    return None


def _cha_me(db, ma_cd: str) -> dict:
    tn = db.execute("SELECT ct.ho_ten_tn, ct.quan_he FROM CT_LYLICH ct JOIN LYLICH l ON l.ma_ll=ct.ma_ll "
                    "WHERE l.ma_cd=? ORDER BY ct.stt", (ma_cd,)).fetchall()
    def tu_dau(qh: str) -> str:
        tu = unicodedata.normalize("NFC", qh or "").casefold().split()
        return tu[0] if tu else ""

    def tim(nhom):
        return next((r["ho_ten_tn"] for r in tn if tu_dau(r["quan_he"]) in nhom), "")
    return {"cha": tim(CHA), "me": tim(ME)}


def _in(template: str, bang: str, noidung: dict, **ctx):
    log("Xuất báo cáo", bang, noidung)
    get_db().commit()
    return page(template, ten_xa=core.TEN_XA, **ctx)


@bp.route("/mb02/<so_giay>")
def mb02(so_giay: str):
    if g.get("user") is None:
        return redirect(url_for("dang_nhap", next=request.path))
    db = get_db()
    gt = db.execute(
        "SELECT g.*, c.ho_ten, c.ngay_sinh, c.noi_thuong_tru, c.so_cccd, t.ten_thon, d.nam_tuyen_quan "
        "FROM GIAYTRIEUTAP g JOIN CONGDAN c ON c.ma_cd=g.ma_cd JOIN THON t ON t.ma_thon=c.ma_thon "
        "LEFT JOIN DOTTUYENQUAN d ON d.ma_dot=g.ma_dot WHERE g.so_giay=?", (so_giay,)).fetchone()
    if gt is None:  # không tiết lộ sự tồn tại của văn bản cho người không có quyền lập giấy triệu tập
        chan = _quyen(*CN_GIAY.values())
        return chan or abort(404)
    chan = _quyen(CN_GIAY[gt["loai_giay"]])
    if chan:
        return chan
    from backend.chungtu import SUMMONS_TYPES, linked_summons

    code = {kind: ma_cn for ma_cn, kind in SUMMONS_TYPES.items()}[gt["loai_giay"]]
    linked = linked_summons(db, code, so_giay)
    if linked:
        return redirect(url_for("chungtu.detail", ident=linked["id"]))
    return page("in/mb02.html", ten_xa=core.TEN_XA,
               gt=gt, ngay_ky=core.parse_date(gt["ngay_ky"]), muc_dich=MUC_DICH[gt["loai_giay"]], giay_to=[],
               draft=True, edit_url=url_for(g.cn.endpoint, dot=gt["ma_dot"], giay_goc=so_giay),
               fields={},
               tg=core.parse_datetime(gt["thoi_gian_co_mat"]), **_cha_me(db, gt["ma_cd"]))


@bp.route("/mb04/<ma_cd>")
def mb04(ma_cd: str):
    chan = _quyen(CN_GCN)
    if chan:
        return chan
    db = get_db()
    gcn = db.execute("SELECT n.*, c.ho_ten, c.ngay_sinh, c.so_cccd, c.noi_thuong_tru FROM GIAYCHUNGNHAN n "
                     "JOIN CONGDAN c ON c.ma_cd=n.ma_cd WHERE n.ma_cd=?", (ma_cd,)).fetchone()
    if gcn is None:
        abort(404)
    source = db.execute(
        "SELECT v.id,v.ma_dot,v.co_quan,json_extract(v.noi_dung,'$.Cơ quan cấp') AS issuer "
        "FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) WHERE v.ma_cn='0103' AND c.ma_cd=? "
        "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) ORDER BY v.id DESC LIMIT 1",
        (ma_cd,),
    ).fetchone()
    correction = url_for("m01.f0103", dot=source["ma_dot"], sua=source["id"], in_gcn=1) if source else None
    return _in("in/mb04.html", "GIAYCHUNGNHAN", {"mau": "MB04", "so_gcn": gcn["so_gcn"], "ma_cd": ma_cd},
               source=source, correction=correction, gcn=gcn, ngay_cap=core.parse_date(gcn["ngay_cap"]))


@bp.route("/mb09/<so_lenh>")
def mb09(so_lenh: str):
    chan = _quyen(*CN_LENH)
    if chan:
        return chan
    db = get_db()
    lg = db.execute(
        "SELECT l.*, c.ho_ten, c.ngay_sinh, c.noi_thuong_tru, c.nghe_nghiep, ll.noi_lam_viec, x.so_qd_ds_tinh, "
        "d.nam_tuyen_quan FROM LENHGOI l JOIN CONGDAN c ON c.ma_cd=l.ma_cd JOIN DOTTUYENQUAN d ON d.ma_dot=l.ma_dot "
        "LEFT JOIN LYLICH ll ON ll.ma_cd=l.ma_cd LEFT JOIN XETDUYET x ON x.ma_cd=l.ma_cd AND x.ma_dot=l.ma_dot "
        "WHERE l.so_lenh=?", (so_lenh,)).fetchone()
    if lg is None:
        abort(404)
    thay = db.execute("SELECT so_lenh FROM LENHGOI WHERE so_lenh_thay=?", (so_lenh,)).fetchone()
    if lg["kq_giao_nhan"] == "TRA_VE" or thay:
        thong_bao = (f"Lệnh {so_lenh} đã bị trả về sau phúc tra"
                     + (f", đã được thay bằng lệnh {thay['so_lenh']}" if thay else "") + "; không in lại (KS10).")
        return render_template("loi.html", ma=409, cn=g.cn, thong_bao=thong_bao), 409
    return page("in/mb09.html", ten_xa=core.TEN_XA,
               lg=lg, ngay_ky=core.parse_date(lg["ngay_ky"]), tg=core.parse_datetime(lg["thoi_gian_co_mat"]), **_cha_me(db, lg["ma_cd"]))
