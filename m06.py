"""M06 – Quản trị (N4): 00.01 – 00.07 (KS01, KS02, KS04, KS06, KS08, KS13)."""
from __future__ import annotations

import re
import secrets
import sqlite3
import time
from datetime import datetime
from pathlib import Path

from flask import Blueprint, current_app, flash, g, redirect, request, url_for

import core
import rights
from kiemsoat import form_str, get_db, log, need, page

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
    return page("m06/f0001.html", users=users, nhom=nhom, mk_tam=mk_tam)


def _them_tai_khoan(db):
    data = {k: form_str(k) for k in ("ma_nd", "ten_nd", "tendangnhap", "sdt", "chucvu", "ma_nhom")}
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
    if db.execute("SELECT 1 FROM NGUOIDUNG WHERE ma_nd=? OR tendangnhap=?",
                  (data["ma_nd"], data["tendangnhap"])).fetchone():
        loi.append("Mã người dùng hoặc tên đăng nhập đã tồn tại.")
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
    return {"tendangnhap": data["tendangnhap"], "mat_khau": mk, "viec": "Đã thêm tài khoản"}


def _cap_nhat_tai_khoan(db, ma_nd: str, hanh_dong: str):
    u = db.execute("SELECT * FROM NGUOIDUNG WHERE ma_nd=?", (ma_nd,)).fetchone()
    if u is None:
        flash("Không có người dùng này.", "loi")
        return None
    if hanh_dong == "khoa" and ma_nd == g.user["ma_nd"]:
        flash("Không tự khóa tài khoản đang đăng nhập.", "loi")
        return None
    if hanh_dong == "khoa":
        db.execute("UPDATE NGUOIDUNG SET tinhtrang='Khóa' WHERE ma_nd=?", (ma_nd,))
        log("Sửa", "NGUOIDUNG", {"ma_nd": ma_nd, "tinhtrang_truoc": u["tinhtrang"], "tinhtrang_sau": "Khóa"})
        flash(f"Đã khóa {u['tendangnhap']}.", "ok")
    elif hanh_dong == "mo":
        db.execute("UPDATE NGUOIDUNG SET tinhtrang='Hoạt động', solansai=0, tg_khoa=NULL WHERE ma_nd=?", (ma_nd,))
        log("Sửa", "NGUOIDUNG", {"ma_nd": ma_nd, "tinhtrang_truoc": u["tinhtrang"], "tinhtrang_sau": "Hoạt động",
                                 "solansai_truoc": u["solansai"], "solansai_sau": 0})
        flash(f"Đã mở {u['tendangnhap']}.", "ok")
    else:
        mk = _mat_khau_tam()
        db.execute("UPDATE NGUOIDUNG SET matkhau=?, ngaydoimk=NULL, solansai=0, tg_khoa=NULL WHERE ma_nd=?",
                   (core.hash_pw(mk), ma_nd))
        log("Sửa", "NGUOIDUNG", {"ma_nd": ma_nd, "noi_dung": "Đặt lại mật khẩu, bắt đổi ở lần đăng nhập sau"})
        db.commit()
        return {"tendangnhap": u["tendangnhap"], "mat_khau": mk, "viec": "Đã đặt lại mật khẩu"}
    db.commit()
    return None


# ---------------------------------------------------------------- 00.02
@bp.route("/phan-quyen", methods=["GET", "POST"])
@need("00.02")
def f0002():
    db = get_db()
    nhom = db.execute("SELECT * FROM NHOMNGUOIDUNG ORDER BY ma_nhom").fetchall()
    if request.method == "POST":
        ma_nhom, ma_quyen = form_str("ma_nhom"), form_str("ma_quyen")
        ton_tai = (db.execute("SELECT 1 FROM NHOMNGUOIDUNG WHERE ma_nhom=?", (ma_nhom,)).fetchone()
                   and db.execute("SELECT 1 FROM QUYEN WHERE ma_quyen=?", (ma_quyen,)).fetchone())
        if not ton_tai:
            flash("Nhóm hoặc quyền không hợp lệ.", "loi")
        elif ma_nhom == g.user["ma_nhom"] and ma_quyen == rights.ma_quyen("00.02"):
            flash("Không thu hồi quyền phân quyền của chính nhóm đang dùng (tránh khóa hệ thống).", "loi")
        else:
            co = db.execute("SELECT 1 FROM PHANQUYEN WHERE ma_nhom=? AND ma_quyen=?", (ma_nhom, ma_quyen)).fetchone()
            if co:
                db.execute("DELETE FROM PHANQUYEN WHERE ma_nhom=? AND ma_quyen=?", (ma_nhom, ma_quyen))
            else:
                db.execute("INSERT INTO PHANQUYEN VALUES (?,?)", (ma_nhom, ma_quyen))
            log("Sửa", "PHANQUYEN", {"ma_nhom": ma_nhom, "ma_quyen": ma_quyen,
                                     "truoc": "A" if co else "nA", "sau": "nA" if co else "A"})
            db.commit()
            flash(f"{ma_nhom} – {ma_quyen}: {'thu hồi (nA)' if co else 'cấp (A)'}.", "ok")
        return redirect(url_for("m06.f0002"))
    quyen = db.execute("SELECT * FROM QUYEN ORDER BY CASE WHEN ma_quyen='QHS' THEN 1 ELSE 0 END, ma_quyen").fetchall()
    cap = {(r["ma_nhom"], r["ma_quyen"]) for r in db.execute("SELECT * FROM PHANQUYEN")}
    return page("m06/f0002.html", nhom=nhom, quyen=quyen, cap=cap)


# ---------------------------------------------------------------- 00.03
@bp.route("/nhat-ky-dang-nhap")
@need("00.03")
def f0003():
    ketqua = request.args.get("ketqua", "")
    sql = ("SELECT d.*, n.ten_nd, n.tendangnhap FROM NHATKY_DANGNHAP d JOIN NGUOIDUNG n ON n.ma_nd=d.ma_nd")
    params = []
    if ketqua in ("Thành công", "Thất bại"):
        sql += " WHERE d.ketqua = ?"
        params.append(ketqua)
    rows = get_db().execute(sql + f" ORDER BY d.ma_dangnhap DESC LIMIT {GIOI_HAN_NHAT_KY}", params).fetchall()
    return page("m06/f0003.html", rows=rows, ketqua=ketqua)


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
    rows = get_db().execute(sql + f" ORDER BY h.ma_hoatdong DESC LIMIT {GIOI_HAN_NHAT_KY}", params).fetchall()
    return page("m06/f0004.html", rows=rows, hd=hd, bang=bang, ds_hanh_dong=HANH_DONG)


# ---------------------------------------------------------------- 00.05
@bp.route("/danh-muc", methods=["GET", "POST"])
@need("00.05")
def f0005():
    db = get_db()
    if request.method == "POST":
        loai = form_str("loai")
        try:
            _them_danh_muc(db, loai)
        except sqlite3.IntegrityError:
            db.rollback()
            flash("Mã hoặc tên đã tồn tại, hoặc giá trị không hợp lệ.", "loi")
        return redirect(url_for("m06.f0005"))
    return page("m06/f0005.html",
                thon=db.execute("SELECT t.*, (SELECT COUNT(*) FROM CONGDAN c WHERE c.ma_thon=t.ma_thon) so_cd "
                                "FROM THON t ORDER BY ma_thon").fetchall(),
                ctsk=db.execute("SELECT * FROM CHITIEUSK ORDER BY ma_ctsk").fetchall(),
                th=db.execute("SELECT * FROM TRUONGHOP ORDER BY loai_th, ma_th").fetchall())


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
        if not (re.fullmatch(r"[A-Z0-9_]{2,10}", data["ma_th"]) and data["can_cu"] and data["noi_dung"]):
            flash("Mã trường hợp (chữ hoa, số, _; tối đa 10), căn cứ, nội dung là bắt buộc.", "loi")
            return
        db.execute("INSERT INTO TRUONGHOP VALUES (?,?,?,?)",
                   (data["ma_th"], data["loai_th"], data["can_cu"], data["noi_dung"]))
        log("Thêm", "TRUONGHOP", data)
    else:
        flash("Loại danh mục không hợp lệ.", "loi")
        return
    db.commit()
    flash("Đã thêm vào danh mục.", "ok")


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
        flash(f"Đã sao lưu: {ten}", "ok")
        return redirect(url_for("m06.f0006"))
    teps = sorted((p for p in thu_muc.glob("nvqs_*.db") if BACKUP_RE.fullmatch(p.name)), reverse=True)
    ds = [{"ten": p.name, "kb": p.stat().st_size // 1024,
           "tg": datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")} for p in teps]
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
            nguon.backup(db)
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
    except sqlite3.Error as e:
        current_app.logger.error("Phục hồi thất bại từ %s: %s", ten, e)
        flash("Phục hồi thất bại: tệp sao lưu không đọc được hoặc CSDL đang bận. Dữ liệu hiện tại không đổi.", "loi")
        return redirect(url_for("m06.f0006"))
    _ghi_tep_phuc_hoi(thu_muc, ma_nd, ten, an_toan)
    if db.execute("SELECT 1 FROM NGUOIDUNG WHERE ma_nd=?", (ma_nd,)).fetchone():
        log("Phục hồi", "CSDL", {"tep": ten, "ban_an_toan": an_toan})
        db.commit()
    flash(f"Đã phục hồi dữ liệu từ {ten}. Dữ liệu trước khi phục hồi lưu ở {an_toan}.", "ok")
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
    return page("m06/f0007.html", tong=tong, sai=sai)
