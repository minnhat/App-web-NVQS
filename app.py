"""HTTT quản lý, điều hành công dân thực hiện NVQS cấp xã – ứng dụng Flask.

Đăng nhập (KS01), phân quyền (KS02), nhật ký (KS04); trang chủ; tra cứu hồ sơ (QHS).
Các chức năng nghiệp vụ, quản trị, ISR nằm trong các tệp phân hệ m01 … m07 (Blueprint).

Chạy:  python seed.py  rồi  python app.py   → http://127.0.0.1:5000
"""
from __future__ import annotations

import importlib
import os
import sqlite3
from datetime import timedelta

from flask import Flask, current_app, flash, g, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect

import core
import kiemsoat
import m07
import views
from kiemsoat import get_db, need

MODULES = ["m06", "m01", "m02", "m03", "m04", "m05", "m07", "printing"]
csrf = CSRFProtect()


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=core.derive_key("flask-session").hex(),
        DATABASE=str(core.db_path()),
        BACKUP_DIR=str(core.ROOT / "backups"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
    )
    if config:
        app.config.update(config)
    csrf.init_app(app)
    views.init_app(app)
    app.teardown_appcontext(kiemsoat.close_db)
    app.before_request(load_user)
    app.after_request(security_headers)
    register_routes(app)
    for name in MODULES:
        app.register_blueprint(importlib.import_module(name).bp)
    app.register_error_handler(404, lambda e: (render_template("loi.html", ma=404, cn=None,
                                                               thong_bao="Không tìm thấy trang."), 404))
    return app


# ---------------------------------------------------------------- phiên đăng nhập
OPEN_ENDPOINTS = {"dang_nhap", "static"}


def load_user():
    g.user = None
    ma_nd = session.get("ma_nd")
    if ma_nd:
        user = get_db().execute(
            "SELECT n.*, h.ten_nhom FROM NGUOIDUNG n JOIN NHOMNGUOIDUNG h ON h.ma_nhom = n.ma_nhom "
            "WHERE n.ma_nd = ?", (ma_nd,)).fetchone()
        if user is None or user["tinhtrang"] != "Hoạt động":
            session.clear()
        else:
            g.user = user
    if request.endpoint in OPEN_ENDPOINTS:
        return None
    if g.user is None:
        return redirect(url_for("dang_nhap", next=request.path))
    # KS01: bắt đổi mật khẩu ở lần đăng nhập đầu (ngaydoimk trống)
    if g.user["ngaydoimk"] is None and request.endpoint not in ("doi_mat_khau", "dang_xuat"):
        return redirect(url_for("doi_mat_khau"))
    return None


def security_headers(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    resp.headers.setdefault("Content-Security-Policy",
                            "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'")
    return resp


def _ghi_dang_nhap(db, ma_nd: str, ketqua: str) -> str:
    ma = core.next_id(db, "NHATKY_DANGNHAP", "ma_dangnhap", "DN", 8)
    db.execute("INSERT INTO NHATKY_DANGNHAP VALUES (?,?,?,NULL,?,?)",
               (ma, ma_nd, core.now_str(), ketqua, (request.remote_addr or "0.0.0.0")[:45]))
    return ma


def xu_ly_dang_nhap(tendangnhap: str, matkhau: str) -> tuple[bool, str]:
    """KS01: đếm số lần sai, khóa tạm PHUT_KHOA phút sau MAX_SAI lần, ghi NHATKY_DANGNHAP."""
    db = get_db()
    user = db.execute("SELECT * FROM NGUOIDUNG WHERE tendangnhap = ?", (tendangnhap,)).fetchone()
    if user is None:
        return False, "Sai tên đăng nhập hoặc mật khẩu."
    if user["tinhtrang"] != "Hoạt động":
        _ghi_dang_nhap(db, user["ma_nd"], "Thất bại")
        db.commit()
        return False, "Tài khoản đã bị khóa. Liên hệ quản trị hệ thống."
    bay_gio = core.now()
    tg_khoa = core.parse_datetime(user["tg_khoa"])
    solansai = user["solansai"]
    if tg_khoa and tg_khoa > bay_gio:
        _ghi_dang_nhap(db, user["ma_nd"], "Thất bại")
        db.commit()
        return False, f"Tài khoản bị khóa tạm đến {tg_khoa:%H:%M %d/%m/%Y} do nhập sai {core.MAX_SAI} lần (KS01)."
    if tg_khoa:  # hết thời gian khóa: đếm lại từ đầu
        solansai = 0
    if not core.check_pw(user["matkhau"], matkhau):
        solansai = min(solansai + 1, core.MAX_SAI)
        khoa = (bay_gio + timedelta(minutes=core.PHUT_KHOA)).strftime("%Y-%m-%d %H:%M:%S") \
            if solansai >= core.MAX_SAI else None
        db.execute("UPDATE NGUOIDUNG SET solansai = ?, tg_khoa = ? WHERE ma_nd = ?",
                   (solansai, khoa, user["ma_nd"]))
        _ghi_dang_nhap(db, user["ma_nd"], "Thất bại")
        db.commit()
        if khoa:
            return False, (f"Sai mật khẩu {core.MAX_SAI} lần. Tài khoản bị khóa tạm "
                           f"{core.PHUT_KHOA} phút (KS01).")
        return False, f"Sai mật khẩu ({solansai}/{core.MAX_SAI})."
    db.execute("UPDATE NGUOIDUNG SET solansai = 0, tg_khoa = NULL WHERE ma_nd = ?", (user["ma_nd"],))
    ma_dn = _ghi_dang_nhap(db, user["ma_nd"], "Thành công")
    db.commit()
    try:  # S – giám sát: quét khi đăng nhập (Bảng 6.1); lỗi quét không chặn đăng nhập
        m07.quet_khi_dang_nhap(db, user["ma_nd"], user["ma_nhom"])
    except sqlite3.Error:
        db.rollback()
        current_app.logger.exception("Quét cảnh báo khi đăng nhập thất bại (ma_nd=%s)", user["ma_nd"])
    session.clear()
    session.permanent = True
    session["ma_nd"] = user["ma_nd"]
    session["ma_dangnhap"] = ma_dn
    return True, ""


def _next_url() -> str:
    target = request.args.get("next") or ""
    # Chỉ cho phép đường dẫn nội bộ
    if target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return url_for("trang_chu")


def register_routes(app: Flask):
    @app.route("/dang-nhap", methods=["GET", "POST"])
    def dang_nhap():
        loi = ""
        if request.method == "POST":
            ok, loi = xu_ly_dang_nhap(kiemsoat.form_str("tendangnhap"), request.form.get("matkhau", ""))
            if ok:
                return redirect(_next_url())
        return render_template("dangnhap.html", loi=loi)

    @app.route("/dang-xuat", methods=["POST"])
    def dang_xuat():
        ma_dn = session.get("ma_dangnhap")
        if ma_dn:
            db = get_db()
            db.execute("UPDATE NHATKY_DANGNHAP SET tg_dangxuat = ? WHERE ma_dangnhap = ?", (core.now_str(), ma_dn))
            db.commit()
        session.clear()
        return redirect(url_for("dang_nhap"))

    @app.route("/doi-mat-khau", methods=["GET", "POST"])
    def doi_mat_khau():
        loi = ""
        if request.method == "POST":
            cu, moi, lai = (request.form.get(k, "") for k in ("matkhau_cu", "matkhau_moi", "nhap_lai"))
            if not core.check_pw(g.user["matkhau"], cu):
                loi = "Mật khẩu hiện tại không đúng."
            elif moi != lai:
                loi = "Mật khẩu nhập lại không khớp."
            elif moi == cu:
                loi = "Mật khẩu mới phải khác mật khẩu cũ."
            else:
                loi = core.mat_khau_hop_le(moi) or ""
            if not loi:
                db = get_db()
                db.execute("UPDATE NGUOIDUNG SET matkhau = ?, ngaydoimk = ? WHERE ma_nd = ?",
                           (core.hash_pw(moi), core.now_str(), g.user["ma_nd"]))
                kiemsoat.log("Sửa", "NGUOIDUNG", {"ma_nd": g.user["ma_nd"], "noi_dung": "Đổi mật khẩu"})
                db.commit()
                flash("Đã đổi mật khẩu.", "ok")
                return redirect(url_for("trang_chu"))
        return render_template("doimatkhau.html", loi=loi, cn=None, bat_buoc=g.user["ngaydoimk"] is None)

    @app.route("/")
    def trang_chu():
        db = get_db()
        dots = db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()
        ma_dot = request.args.get("dot") or (dots[0]["ma_dot"] if dots else "")
        d = core.dot(db, ma_dot) or (dots[0] if dots else None)
        # Số liệu công dân chỉ hiện cho nhóm có quyền tra cứu hồ sơ (QHS); cảnh báo cho nhóm có 07.03
        xem_so_lieu = kiemsoat.has("QHS")
        dem = {r["tinh_trang"]: r["n"] for r in db.execute(
            "SELECT tinh_trang, COUNT(*) n FROM CONGDAN GROUP BY tinh_trang")} if xem_so_lieu else {}
        buoc = {}
        if d and xem_so_lieu:
            q = lambda sql: db.execute(sql, (d["ma_dot"],)).fetchone()[0]  # noqa: E731
            buoc = {
                "Bước 2: đạt sơ tuyển": q("SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_dot=? AND kl_so_tuyen='DAT'"),
                "Bước 3: có kết quả khám": q("SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_dot=? AND phan_loai_sk IS NOT NULL"),
                "Bước 4: đã có KL chính trị": q(
                    "SELECT COUNT(*) FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd "
                    "WHERE p.ma_dot=? AND p.phan_loai_sk IS NOT NULL AND l.kl_chinh_tri IS NOT NULL"),
                "Bước 5: đủ điều kiện": q("SELECT COUNT(*) FROM XETDUYET WHERE ma_dot=? AND du_dieu_kien=1"),
            }
        xem_canh_bao = kiemsoat.has("07.03")
        canh_bao = db.execute("SELECT loai_cb, COUNT(*) n FROM CANHBAO WHERE trang_thai='MO' "
                              "GROUP BY loai_cb ORDER BY loai_cb").fetchall() if xem_canh_bao else []
        return render_template("trangchu.html", cn=None, dots=dots, d=d, dem=dem, buoc=buoc, canh_bao=canh_bao,
                               xem_so_lieu=xem_so_lieu, xem_canh_bao=xem_canh_bao)

    @app.route("/ho-so")
    @need("QHS")
    def ho_so():
        db = get_db()
        tu_khoa = (request.args.get("q") or "").strip()
        sql, params = "SELECT c.*, t.ten_thon FROM CONGDAN c JOIN THON t ON t.ma_thon=c.ma_thon", []
        if tu_khoa:
            sql += " WHERE c.ma_cd LIKE ? OR c.so_cccd LIKE ? OR c.ho_ten LIKE ?"
            params = [f"%{tu_khoa}%"] * 3
        rows = db.execute(sql + " ORDER BY c.ma_cd LIMIT 200", params).fetchall()
        return render_template("hoso.html", cn=None, rows=rows, q=tu_khoa)

    @app.route("/ho-so/<ma_cd>")
    @need("QHS")
    def ho_so_chi_tiet(ma_cd):
        db = get_db()
        cd = db.execute("SELECT c.*, t.ten_thon FROM CONGDAN c JOIN THON t ON t.ma_thon=c.ma_thon "
                        "WHERE c.ma_cd=?", (ma_cd,)).fetchone()
        if cd is None:
            return render_template("loi.html", ma=404, cn=None, thong_bao="Không có công dân này."), 404
        ctx = {
            "ll": db.execute("SELECT * FROM LYLICH WHERE ma_cd=?", (ma_cd,)).fetchone(),
            "giay": db.execute("SELECT * FROM GIAYTRIEUTAP WHERE ma_cd=? ORDER BY ngay_ky", (ma_cd,)).fetchall(),
            "psk": db.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_cd=? ORDER BY ma_dot", (ma_cd,)).fetchall(),
            "xd": db.execute("SELECT * FROM XETDUYET WHERE ma_cd=? ORDER BY ma_dot", (ma_cd,)).fetchall(),
            "lenh": db.execute("SELECT * FROM LENHGOI WHERE ma_cd=? ORDER BY ma_dot", (ma_cd,)).fetchall(),
            "bd": db.execute("SELECT * FROM BIENDONG WHERE ma_cd=? ORDER BY ngay_bd", (ma_cd,)).fetchall(),
        }
        return render_template("hoso_chitiet.html", cn=None, cd=cd, **ctx)


if __name__ == "__main__":
    # Chỉ chạy trong mạng nội bộ; debug tắt mặc định (bật bằng NVQS_DEBUG=1 khi phát triển)
    create_app().run(host=os.environ.get("NVQS_HOST", "127.0.0.1"), port=int(os.environ.get("NVQS_PORT", "5000")),
                     debug=os.environ.get("NVQS_DEBUG") == "1")
