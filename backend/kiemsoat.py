"""Lớp kiểm soát dùng chung cho mọi phân hệ (Hình 4.1):
kết nối CSDL theo request, phân quyền need() (KS02), nhật ký log() (KS04), người lập stamp() (KS11)."""
from __future__ import annotations

import json
import re
from functools import wraps

from flask import abort, current_app, g, make_response, redirect, render_template, request, url_for

from backend import core
from backend import rights

MAX_NOIDUNG = 500


def get_db():
    if "db" not in g:
        g.db = core.connect(current_app.config["DATABASE"])
        from database.upgrade import upgrade
        upgrade(g.db)
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def quyen() -> set[str]:
    """Tập mã quyền (A) của nhóm người dùng đang đăng nhập, đọc từ PHANQUYEN."""
    if "quyen" not in g:
        user = g.get("user")
        if user is None:
            g.quyen = set()
        else:
            rows = get_db().execute("SELECT ma_quyen FROM PHANQUYEN WHERE ma_nhom = ?", (user["ma_nhom"],))
            g.quyen = {r["ma_quyen"] for r in rows} & set(rights.PHANQUYEN_MAC_DINH[user["ma_nhom"]])
    return g.quyen


def has(ma_cn: str) -> bool:
    """ma_cn là mã chức năng ('03.05') hoặc mã quyền ('QHS')."""
    code = ma_cn if ma_cn.startswith("Q") else rights.ma_quyen(ma_cn)
    return code in quyen()


def khong_quyen(ma_cn: str):
    if ma_cn.startswith("Q"):
        ten = "tra cứu hồ sơ công dân" if ma_cn == rights.QHS else ma_cn
    else:
        cn = rights.BY_MA[ma_cn]
        ten = f"{cn.ma} {cn.ten}"
    return render_template("khongquyen.html", ten=ten, cn=None), 403


def need(ma_cn: str):
    """Decorator KS02: kiểm tra đăng nhập và quyền A/nA trong PHANQUYEN trước khi xử lý."""
    def deco(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if g.get("user") is None:
                return redirect(url_for("dang_nhap", next=request.path))
            if not has(ma_cn):
                return khong_quyen(ma_cn)
            g.cn = rights.BY_MA.get(ma_cn)
            return view(*args, **kwargs)
        return wrapper
    return deco


def stamp() -> tuple[str, str]:
    """KS11: người lập giao dịch lấy từ phiên đăng nhập, người dùng không nhập tay."""
    return g.user["ma_nd"], g.user["ten_nd"]


def audit_ids(payload):
    if not isinstance(payload, dict):
        return {}
    return {k:v for k,v in payload.items() if k in {"ma_cd","ma_dot","ma_nd","ma_phieu","ma_xd","ma_don","id","mau","ma_nhom","so_cong_dan","kiem_tra","cuoi_ky","so_lenh","so_giay","so_gcn","MOI","KHOP","LECH","dong_loi","ma_xm","ma_cb"} and re.fullmatch(r"[A-Z0-9_-]{1,24}",str(v))}


def log(hanhdong: str, bang: str, noidung: dict | str, conn=None, ma_nd: str | None = None):
    """KS04: ghi nhật ký hoạt động; noidung gồm khóa bản ghi, giá trị trước, sau."""
    db = conn or get_db()
    if bang not in {"PHANQUYEN","NGUOIDUNG","CSDL","THON","DOTTUYENQUAN","TRUONGHOP","CHITIEUSK"}:
        noidung = audit_ids(noidung)
    text = noidung if isinstance(noidung, str) else json.dumps(noidung, ensure_ascii=False, default=str)
    if len(text) > MAX_NOIDUNG:
        text = text[:MAX_NOIDUNG - 3] + "..."
    ma = core.next_id(db, "NHATKY_HOATDONG", "ma_hoatdong", "HD", 8)
    db.execute("INSERT INTO NHATKY_HOATDONG VALUES (?,?,?,?,?,?)",
               (ma, ma_nd or g.user["ma_nd"], core.now_str(), hanhdong, bang, text))
    return ma


def page(template: str, **ctx):
    """Hiển thị trang chức năng; g.cn (mã BFD, bước) do need() gán."""
    return render_template(template, cn=g.get("cn"), **ctx)


def form_str(name: str, default: str = "") -> str:
    return (request.form.get(name) or default).strip()


def form_int(name: str) -> int | None:
    try:
        return int(request.form.get(name, ""))
    except (TypeError, ValueError):
        return None


def form_float(name: str) -> float | None:
    try:
        return float(request.form.get(name, "").replace(",", "."))
    except (TypeError, ValueError):
        return None


def chon_dot(db):
    """Đợt tuyển quân đang chọn (?dot= hoặc trường dot của form); mặc định đợt hiện tại.
    Mã đợt gửi lên mà không tồn tại thì báo lỗi 404, không lặng lẽ chuyển sang đợt khác."""
    ma = request.values.get("dot", "")
    if not ma:
        return core.dot_hien_tai(db)
    d = core.dot(db, ma)
    if d is None:
        abort(make_response(render_template("loi.html", ma=404, cn=None,
                                            thong_bao="Không có đợt tuyển quân này."), 404))
    return d


def la_dot_hien_tai(db, d) -> bool:
    hien_tai = core.dot_hien_tai(db)
    return d is not None and hien_tai is not None and d["ma_dot"] == hien_tai["ma_dot"]
