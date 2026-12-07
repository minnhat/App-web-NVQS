"""HTTT quản lý, điều hành công dân thực hiện NVQS cấp xã – ứng dụng Flask.

Đăng nhập (KS01), phân quyền (KS02), nhật ký (KS04); trang chủ; tra cứu hồ sơ (QHS).
Các chức năng nghiệp vụ, quản trị, ISR nằm trong các tệp phân hệ m01 … m07 (Blueprint).

Chạy:  python seed.py  rồi  python app.py   → http://127.0.0.1:5000
"""
from __future__ import annotations

import importlib
import json
import os
import sqlite3
from datetime import timedelta

from flask import Flask, abort, current_app, flash, g, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect

from backend import core, hoso
from backend import kiemsoat
from backend import m07
from backend import thongke, tongquan
from backend import views
from backend.kiemsoat import get_db, need

MODULES = ["m06", "m01", "m02", "m03", "m04", "m05", "m07", "printing", "chungtu"]
csrf = CSRFProtect()


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__, template_folder=str(core.ROOT / "frontend/templates"),
                static_folder=str(core.ROOT / "frontend/static"), static_url_path="/static")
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
        app.register_blueprint(importlib.import_module(f"backend.{name}").bp)
    app.register_error_handler(CSRFError, handle_csrf_error)
    app.register_error_handler(404, lambda e: (render_template("loi.html", ma=404, cn=None,
                                                               thong_bao="Không tìm thấy trang."), 404))
    return app


# ---------------------------------------------------------------- phiên đăng nhập
OPEN_ENDPOINTS = {"dang_nhap", "dang_xuat", "static"}


def handle_csrf_error(error):
    if request.endpoint != "dang_xuat":
        return error.get_response()
    if not session.get("ma_nd"):
        return redirect(url_for("dang_nhap"), code=303)
    flash("Trang đã hết hiệu lực. Vui lòng bấm Đăng xuất lại.", "loi")
    return redirect(url_for("trang_chu"), code=303)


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
        return redirect(url_for("dang_nhap"), code=303)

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
        xem_so_lieu = g.user["ma_nhom"] in ("N1", "N2") and kiemsoat.has("QHS")
        dem = {r["tinh_trang"]: r["n"] for r in db.execute(
            "SELECT tinh_trang, COUNT(*) n FROM CONGDAN GROUP BY tinh_trang")} if xem_so_lieu else {}
        buoc = tongquan.tien_do(db, d, kiemsoat.has) if d and xem_so_lieu and g.user["ma_nhom"] == "N1" else []
        viec = tongquan.viec_can_lam(buoc) if buoc else []
        xem_canh_bao = kiemsoat.has("07.03")
        canh_bao = db.execute("SELECT loai_cb, COUNT(*) n FROM CANHBAO WHERE trang_thai='MO' "
                              "GROUP BY loai_cb ORDER BY n DESC, loai_cb").fetchall() if xem_canh_bao else []
        role = g.user["ma_nhom"]
        dates = thongke.period()
        if role == "N1":
            dashboard = thongke.department(db, dates, kiemsoat.has)
        elif role == "N2":
            dashboard = thongke.receipt_dashboard(db, dates, kiemsoat.has, "Thống kê xét duyệt", thongke.REVIEW_RECEIPTS)
        elif role == "N3":
            dashboard = thongke.receipt_dashboard(db, dates, kiemsoat.has, "Thống kê sức khỏe", thongke.HEALTH_RECEIPTS)
        elif role == "N4":
            dashboard = thongke.administration(db, dates, kiemsoat.has)
        else:
            dashboard = None
        return render_template("trangchu.html", cn=None, dots=dots, d=d, dem=dem, buoc=buoc, viec=viec,
                               canh_bao=canh_bao, quy_tac=m07.QUY_TAC, xem_so_lieu=xem_so_lieu,
                               xem_canh_bao=xem_canh_bao, dashboard=dashboard, period=dates)

    @app.get("/ket-qua-nhan")
    @need("QHS")
    def ket_qua_nhan():
        if g.user["ma_nhom"] != "N1":
            abort(403)
        db = get_db()
        dot = kiemsoat.chon_dot(db)
        results = {}
        if dot:
            for row in db.execute(
                "SELECT c.ma_cd,c.ho_ten,p.kl_so_tuyen,p.phan_loai_sk,p.kq_phuc_tra,p.da_chot,p.ma_phieu,p.ma_kiem_tra,x.du_dieu_kien,x.tt_xet_duyet "
                "FROM CONGDAN c LEFT JOIN PHIEUSUCKHOE p ON p.ma_cd=c.ma_cd AND p.ma_dot=? "
                "LEFT JOIN XETDUYET x ON x.ma_cd=c.ma_cd AND x.ma_dot=? "
                "WHERE p.kl_so_tuyen IS NOT NULL OR p.da_chot=1 OR p.kq_phuc_tra IS NOT NULL "
                "OR x.tt_xet_duyet IN ('HD_THONG_QUA','TINH_PD')",
                (dot["ma_dot"], dot["ma_dot"]),
            ):
                results[row["ma_cd"]] = {
                    "ma_cd": row["ma_cd"], "ho_ten": row["ho_ten"],
                    "so_tuyen": views.NHAN.get(row["kl_so_tuyen"], ""),
                    "kham": row["phan_loai_sk"] if row["da_chot"] and core.psk_dung_ma(db, row) else "",
                    "phuc_tra": views.NHAN.get(row["kq_phuc_tra"], ""),
                    "xet": {1: "Đủ điều kiện", 0: "Không đủ điều kiện"}.get(row["du_dieu_kien"], "")
                           if row["tt_xet_duyet"] in ("HD_THONG_QUA", "TINH_PD") else "",
                }
            columns = {"0202": ("so_tuyen", "Kết luận sơ tuyển"), "0204": ("kham", "Phân loại theo kết luận"),
                       "0205": ("phuc_tra", "Kết luận phúc tra"), "0305": ("xet", "Kết quả đã xác nhận")}
            for row in db.execute(
                "SELECT v.ma_cn,v.noi_dung,c.ma_cd,p.ho_ten FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) "
                "JOIN CONGDAN p USING(ma_cd) WHERE v.ma_dot=? AND v.ma_cn IN ('0202','0204','0205','0305') "
                "AND NOT EXISTS (SELECT 1 FROM CHUNGTU n WHERE n.truoc_id=v.id) ORDER BY v.ngay_van_ban,v.id",
                (dot["ma_dot"],),
            ):
                key, label = columns[row["ma_cn"]]
                result = results.setdefault(row["ma_cd"], {"ma_cd": row["ma_cd"], "ho_ten": row["ho_ten"]})
                result[key] = json.loads(row["noi_dung"]).get(label, "")
        dots = db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()
        return render_template("ket_qua_nhan.html", cn=None, dots=dots, d=dot,
                               results=sorted(results.values(), key=lambda row: row["ho_ten"].casefold()))

    @app.route("/ho-so")
    @need("QHS")
    def ho_so():
        db = get_db()
        filters = {key: request.args.get(key, "").strip()[:80]
                   for key in ("q", "thon", "tinh_trang", "nam_sinh", "sap_xep")}
        role = g.user["ma_nhom"]
        full_cccd = role == "N1"
        result_labels = {"suc_khoe": hoso.HEALTH_LABELS}
        if role in ("N1", "N2"):
            result_labels.update(chinh_tri=hoso.POLITICAL_LABELS, quyet_dinh=hoso.EXEMPT_LABELS)
        for key, labels in result_labels.items():
            value = request.args.get(key, "")
            filters[key] = value if value in labels else ""
        cccd = "c.so_cccd" if full_cccd else "substr(c.so_cccd,-4)"
        dot_code = request.args.get("dot", "all" if any(filters.values()) else "")
        dot = None if dot_code == "all" else kiemsoat.chon_dot(db)
        dots = db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()
        can_remove = set()
        source = " FROM CONGDAN c JOIN THON t ON t.ma_thon=c.ma_thon WHERE 1=1"
        params = {}
        cte = ""
        if dot:
            cte = ("WITH evidence AS (" + hoso.PERIOD_MEMBER_SQL + "), "
                   "members AS (SELECT ma_cd FROM evidence UNION SELECT ma_cd FROM HOSO_DOT WHERE ma_dot=:dot) ")
            source += " AND c.ma_cd IN (SELECT ma_cd FROM members)"
            params["dot"] = dot["ma_dot"]
            params["history"] = False
            if kiemsoat.has("01.01.01"):
                can_remove = hoso.manual_members(db, dot["ma_dot"]) - hoso.period_evidence(db, dot["ma_dot"], include_history=True)
        for index, word in enumerate(core.text_search(filters["q"]).split()):
            key = f"word{index}"
            source += f" AND instr(tim_text(c.ma_cd || ' ' || {cccd} || ' ' || c.ho_ten),:{key}) > 0"
            params[key] = word
        for key, expression in (("thon", "c.ma_thon"), ("tinh_trang", "c.tinh_trang"),
                                ("nam_sinh", "substr(c.ngay_sinh,1,4)")):
            if filters[key]:
                source += f" AND {expression}=:{key}"
                params[key] = filters[key]
        order = {"ten": "tim_text(c.ho_ten),c.ma_cd", "tuoi": "c.ngay_sinh,c.ma_cd",
                 "moi": "c.ngay_sinh DESC,c.ma_cd", "thon": "tim_text(t.ten_thon),tim_text(c.ho_ten),c.ma_cd"}
        total = db.execute(cte + "SELECT count(*)" + source, params).fetchone()[0]
        result_filters = {key: filters[key] for key in result_labels if filters[key]}
        rows = db.execute(
            cte + f"SELECT c.ma_cd,c.ho_ten,c.ngay_sinh,c.tinh_trang,{cccd} AS so_cccd,t.ten_thon" + source +
            " ORDER BY " + order.get(filters["sap_xep"], "c.ma_cd") + ("" if result_filters else " LIMIT 200"), params,
        ).fetchall()
        results = hoso.roster_results(db, rows, dot, role)
        if result_filters:
            rows = [row for row in rows if all(results[row["ma_cd"]].get(key) == value
                                               for key, value in result_filters.items())]
            total, rows = len(rows), rows[:200]
        villages = db.execute("SELECT ma_thon,ten_thon FROM THON ORDER BY tim_text(ten_thon)").fetchall()
        return render_template("hoso.html", cn=None, rows=rows, filters=filters, villages=villages,
                               total=total, full_cccd=full_cccd, dots=dots, d=dot, can_remove=can_remove,
                               result_labels=result_labels, results=results)

    @app.route("/ho-so/<ma_cd>")
    @need("QHS")
    def ho_so_chi_tiet(ma_cd):
        db = get_db()
        role = g.user["ma_nhom"]
        cols = "c.*" if role == "N1" else "c.ma_cd,c.ho_ten,c.ngay_sinh,c.tinh_trang,substr(c.so_cccd,-4) AS so_cccd"
        cd = db.execute(f"SELECT {cols}, t.ten_thon FROM CONGDAN c JOIN THON t ON t.ma_thon=c.ma_thon WHERE ma_cd=?", (ma_cd,)).fetchone()
        if cd is None:
            return render_template("loi.html", ma=404, cn=None, thong_bao="Không có công dân này."), 404
        sections, person, counts = hoso.details(db, cd, role)
        serving = None
        if kiemsoat.has("04.05.02"):
            from backend.m05 import bao_cao_mb10
            serving = bao_cao_mb10(db, core.today(), ma_cd=ma_cd)["theo_doi"]
        return render_template("hoso_chitiet.html", cn=None, cd=cd, sections=sections, person=person, counts=counts,
                               serving=serving,
                               status_source=hoso.status_source(db, cd, role),
                               dossier_dot=request.args.get("dot"))
