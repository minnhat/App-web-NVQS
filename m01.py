"""M01 – Quản lý nguồn nhập ngũ (bước 1): 01.01 – 01.05. KS03, KS04, KS09, KS11."""
from __future__ import annotations

import sqlite3

from flask import Blueprint, flash, redirect, request, url_for

import core
from kiemsoat import form_int, form_str, get_db, log, need, page, stamp

bp = Blueprint("m01", __name__, url_prefix="/nguon")

NOI_DK = "Ban CHQS xã giả lập"
SO_THAN_NHAN = 3
TRUONG_LY_LICH = ("dan_toc", "ton_giao", "noi_o_hien_tai", "thanh_phan_gd", "nganh_dao_tao", "khen_thuong",
                  "ky_luat", "noi_lam_viec", "qua_trinh_ban_than")
DA_DANG_KY = ("DA_DK", "TAM_HOAN", "MIEN", "DU_DK", "DA_NHAP_NGU")


def _thon(db):
    return db.execute("SELECT * FROM THON ORDER BY ma_thon").fetchall()


def _nam() -> int:
    return core.today().year


# ---------------------------------------------------------------- 01.01
@bp.route("/0101", methods=["GET", "POST"])
@need("01.01")
def f0101():
    """Lọc công dân nam đủ 17 tuổi trong năm chưa đăng ký; bổ sung công dân mới (KS03);
    đối chiếu Điều 13, 14: không được đăng ký, miễn đăng ký → danh sách riêng."""
    db = get_db()
    if request.method == "POST":
        _them_cong_dan(db)
        return redirect(url_for("m01.f0101"))
    nam = _nam()
    rows = db.execute(
        "SELECT c.*, t.ten_thon, (SELECT COUNT(*) FROM GIAYTRIEUTAP g WHERE g.ma_cd=c.ma_cd "
        "AND g.loai_giay='DANG_KY') co_giay FROM CONGDAN c JOIN THON t ON t.ma_thon=c.ma_thon "
        "WHERE c.tinh_trang='TRONG_DIEN' AND c.gioi_tinh='Nam' ORDER BY c.ma_cd").fetchall()
    trong_dien = [r for r in rows if core.trong_do_tuoi_dang_ky(r["ngay_sinh"], r["trinh_do_vh"], nam)]
    rieng = db.execute(
        "SELECT c.*, t.ten_thon FROM CONGDAN c JOIN THON t ON t.ma_thon=c.ma_thon "
        "WHERE c.tinh_trang IN ('MIEN','RA_KHOI_DS') AND NOT EXISTS "
        "(SELECT 1 FROM GIAYCHUNGNHAN g WHERE g.ma_cd=c.ma_cd) ORDER BY c.ma_cd").fetchall()
    th = db.execute("SELECT * FROM TRUONGHOP WHERE loai_th IN ('KHONG_DK','MIEN_DK') ORDER BY ma_th").fetchall()
    return page("m01/f0101.html", rows=trong_dien, rieng=rieng, thon=_thon(db), th=th, nam=nam)


def _them_cong_dan(db):
    data = {k: form_str(k) for k in ("ho_ten", "ngay_sinh", "so_cccd", "ma_thon", "noi_thuong_tru",
                                     "trinh_do_vh", "nghe_nghiep", "que_quan", "ma_th")}
    loi = core.check_cd(db, data)
    if not loi and not core.trong_do_tuoi_dang_ky(data["ngay_sinh"], data["trinh_do_vh"], _nam()):
        loi.append(f"KS03: Công dân chưa đủ 17 tuổi trong năm {_nam()} hoặc đã quá tuổi thực hiện NVQS (Điều 12).")
    if not loi and not db.execute("SELECT 1 FROM THON WHERE ma_thon=?", (data["ma_thon"],)).fetchone():
        loi.append("KS03: Thôn không có trong danh mục.")
    th = None
    if data["ma_th"]:
        th = db.execute("SELECT * FROM TRUONGHOP WHERE ma_th=? AND loai_th IN ('KHONG_DK','MIEN_DK')",
                        (data["ma_th"],)).fetchone()
        if th is None:
            loi.append("Trường hợp không được đăng ký/miễn đăng ký không hợp lệ.")
    if loi:
        for e in loi:
            flash(e, "loi")
        return
    # Điều 13 → ra khỏi danh sách quản lý; Điều 14 → miễn; còn lại → trong diện đăng ký
    tinh_trang = "TRONG_DIEN" if th is None else ("RA_KHOI_DS" if th["loai_th"] == "KHONG_DK" else "MIEN")
    ma = core.next_id(db, "CONGDAN", "ma_cd", "CD", 4)
    db.execute("INSERT INTO CONGDAN (ma_cd, so_cccd, ho_ten, ngay_sinh, gioi_tinh, quoc_tich, que_quan, "
               "noi_thuong_tru, nghe_nghiep, trinh_do_vh, ma_thon, tinh_trang) "
               "VALUES (?,?,?,?,'Nam','Việt Nam',?,?,?,?,?,?)",
               (ma, data["so_cccd"], data["ho_ten"], data["ngay_sinh"], data["que_quan"] or None,
                data["noi_thuong_tru"], data["nghe_nghiep"] or None, data["trinh_do_vh"] or None,
                data["ma_thon"], tinh_trang))
    log("Thêm", "CONGDAN", {"ma_cd": ma, "so_cccd": data["so_cccd"], "tinh_trang": tinh_trang,
                            "ma_th": data["ma_th"] or None, "can_cu": th["can_cu"] if th else None})
    db.commit()
    if th:
        flash(f"Đã thêm {ma} vào danh sách riêng ({th['can_cu']}: {th['loai_th']}).", "ok")
    else:
        flash(f"Đã thêm {ma} vào danh sách trong diện đăng ký NVQS.", "ok")


# ---------------------------------------------------------------- 01.02
@bp.route("/0102", methods=["GET", "POST"])
@need("01.02")
def f0102():
    """Lập giấy triệu tập đăng ký (MB02) cho công dân trong diện; kiểm tra giao trước 15 ngày (KS09)."""
    db = get_db()
    if request.method == "POST":
        _lap_giay_dang_ky(db)
        return redirect(url_for("m01.f0102"))
    chua = db.execute(
        "SELECT c.*, t.ten_thon FROM CONGDAN c JOIN THON t ON t.ma_thon=c.ma_thon WHERE c.tinh_trang='TRONG_DIEN' "
        "AND NOT EXISTS (SELECT 1 FROM GIAYTRIEUTAP g WHERE g.ma_cd=c.ma_cd AND g.loai_giay='DANG_KY') "
        "ORDER BY c.ma_cd").fetchall()
    da = db.execute(
        "SELECT g.*, c.ho_ten FROM GIAYTRIEUTAP g JOIN CONGDAN c ON c.ma_cd=g.ma_cd "
        "WHERE g.loai_giay='DANG_KY' ORDER BY g.ngay_ky DESC, g.so_giay DESC LIMIT 50").fetchall()
    return page("m01/f0102.html", chua=chua, da=da)


def lap_giay(db, loai: str, ds_ma_cd: list[str], ma_dot: str | None, prefix: str) -> list[str]:
    """Lập giấy triệu tập (MB02) cho danh sách công dân; dùng chung cho 01.02, 02.01, 02.03.
    Trả về danh sách số giấy đã lập; lỗi được flash. Điều kiện riêng do nơi gọi kiểm tra trước."""
    ngay_ky, tg = form_str("ngay_ky"), form_str("thoi_gian_co_mat")
    nguoi_ky, dia_diem = form_str("nguoi_ky"), form_str("dia_diem")
    loi = core.kiem_15(ngay_ky, tg)
    if not loi and core.parse_datetime(tg) is None:
        loi = "Thời gian có mặt không hợp lệ."
    if not loi and core.parse_date(ngay_ky) < core.today():
        loi = "Ngày ký (giao giấy) không được trước ngày hiện tại."
    if not loi and (not nguoi_ky or not dia_diem):
        loi = "Thiếu người ký hoặc địa điểm có mặt."
    if not loi and not ds_ma_cd:
        loi = "Chưa chọn công dân nào."
    if loi:
        flash(loi, "loi")
        return []
    tg_dt = core.parse_datetime(tg)
    ma_nd, ten_nd = stamp()
    da_lap = []
    for ma_cd in ds_ma_cd:
        so = core.next_id(db, "GIAYTRIEUTAP", "so_giay", prefix, 4)
        try:
            db.execute("INSERT INTO GIAYTRIEUTAP VALUES (?,?,?,?,?,?,?,?,NULL,?,?)",
                       (so, loai, ma_cd, ma_dot, ngay_ky, nguoi_ky, tg_dt.strftime("%Y-%m-%d %H:%M:%S"),
                        dia_diem, ma_nd, ten_nd))
        except sqlite3.IntegrityError:
            pham_vi = "trong đợt này" if ma_dot else "(giấy đăng ký chỉ lập một lần)"
            flash(f"{ma_cd} đã có giấy triệu tập {loai} {pham_vi}.", "loi")
            continue
        da_lap.append(so)
    if da_lap:
        log("Thêm", "GIAYTRIEUTAP", {"loai_giay": loai, "ma_dot": ma_dot, "so_giay": da_lap})
        db.commit()
        flash(f"Đã lập {len(da_lap)} giấy triệu tập ({da_lap[0]}…).", "ok")
    return da_lap


def _lap_giay_dang_ky(db):
    chon = request.form.getlist("ma_cd")
    hop_le = [m for m in chon if db.execute(
        "SELECT 1 FROM CONGDAN WHERE ma_cd=? AND tinh_trang='TRONG_DIEN'", (m,)).fetchone()]
    for m in set(chon) - set(hop_le):
        flash(f"{m} không thuộc danh sách trong diện đăng ký.", "loi")
    lap_giay(db, "DANG_KY", hop_le, None, "GTT-DK-")


# ---------------------------------------------------------------- 01.03
@bp.route("/0103", methods=["GET", "POST"])
@need("01.03")
def f0103():
    """Đăng ký lần đầu: kiểm tra giấy triệu tập (K05), tình trạng trong diện, lý lịch đầy đủ;
    lưu LYLICH, CT_LYLICH, cấp GIAYCHUNGNHAN (MB04); ghi có mặt theo giấy triệu tập."""
    db = get_db()
    ma_cd = request.values.get("ma_cd", "")
    if request.method == "POST":
        if _dang_ky(db, ma_cd):
            return redirect(url_for("m01.f0103", ma_cd=ma_cd))
    ds = db.execute("SELECT ma_cd, ho_ten, ngay_sinh, tinh_trang FROM CONGDAN WHERE tinh_trang IN ('TRONG_DIEN','DA_DK') "
                    "ORDER BY CASE tinh_trang WHEN 'TRONG_DIEN' THEN 0 ELSE 1 END, ma_cd DESC").fetchall()
    cd = db.execute("SELECT * FROM CONGDAN WHERE ma_cd=?", (ma_cd,)).fetchone() if ma_cd else None
    ctx = {}
    if cd:
        ctx["giay"] = db.execute("SELECT * FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay='DANG_KY'", (ma_cd,)).fetchone()
        ctx["ll"] = db.execute("SELECT * FROM LYLICH WHERE ma_cd=?", (ma_cd,)).fetchone()
        ctx["tn"] = db.execute("SELECT * FROM CT_LYLICH WHERE ma_ll=? ORDER BY stt",
                               (ctx["ll"]["ma_ll"],)).fetchall() if ctx["ll"] else []
        ctx["gcn"] = db.execute("SELECT * FROM GIAYCHUNGNHAN WHERE ma_cd=?", (ma_cd,)).fetchone()
    return page("m01/f0103.html", ds=ds, cd=cd, form=request.form, so_tn=SO_THAN_NHAN, **ctx)


def _dang_ky(db, ma_cd: str) -> bool:
    cd = db.execute("SELECT * FROM CONGDAN WHERE ma_cd=?", (ma_cd,)).fetchone()
    if cd is None:
        flash("Chưa chọn công dân.", "loi")
        return False
    loi = []
    giay = db.execute("SELECT * FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay='DANG_KY'", (ma_cd,)).fetchone()
    if giay is None:
        loi.append("Công dân chưa có giấy triệu tập đăng ký (01.02).")
    if cd["tinh_trang"] != "TRONG_DIEN":
        loi.append("Công dân không ở tình trạng trong diện đăng ký (đã đăng ký hoặc đã đưa ra khỏi danh sách).")
    data = {k: form_str(k) for k in ("ho_ten", "ngay_sinh", "so_cccd", "que_quan", "noi_thuong_tru",
                                     "trinh_do_vh", "nghe_nghiep")}
    data["ma_thon"] = cd["ma_thon"]
    loi += core.check_cd(db, data, ma_cd)
    if core.parse_date(data["ngay_sinh"]) and not core.trong_do_tuoi_dang_ky(
            data["ngay_sinh"], data["trinh_do_vh"], core.today().year):
        loi.append(f"KS03: Công dân chưa đủ 17 tuổi trong năm {core.today().year} hoặc đã quá tuổi (Điều 12).")
    ll = {k: form_str(k) or None for k in TRUONG_LY_LICH}
    if not ll["dan_toc"]:
        loi.append("Lý lịch (MB03) thiếu dân tộc.")
    if not ll["qua_trinh_ban_than"]:
        loi.append("Lý lịch (MB03) thiếu quá trình bản thân (mục III).")
    than_nhan = []
    for i in range(1, SO_THAN_NHAN + 1):
        ten, qh = form_str(f"tn{i}_ho_ten"), form_str(f"tn{i}_quan_he")
        if ten or qh:
            if not (ten and qh):
                loi.append(f"Thân nhân {i}: cần họ tên và quan hệ.")
            nam_sinh = form_int(f"tn{i}_nam_sinh")
            if form_str(f"tn{i}_nam_sinh") and nam_sinh is None:
                loi.append(f"Thân nhân {i}: năm sinh phải là số.")
            than_nhan.append((ten, qh, nam_sinh, form_str(f"tn{i}_nghe") or None))
    if not than_nhan:
        loi.append("Lý lịch (MB03) phải khai ít nhất một thân nhân.")
    if loi:
        for e in loi:
            flash(e, "loi")
        flash("Hướng dẫn công dân bổ sung thông tin còn thiếu.", "canh")
        return False
    ma_nd, ten_nd = stamp()
    hom_nay = core.today().isoformat()
    truoc = {k: cd[k] for k in ("ho_ten", "ngay_sinh", "so_cccd", "que_quan", "noi_thuong_tru", "trinh_do_vh",
                                "nghe_nghiep", "tinh_trang")}
    db.execute("UPDATE CONGDAN SET ho_ten=?, ngay_sinh=?, so_cccd=?, que_quan=?, noi_thuong_tru=?, trinh_do_vh=?, "
               "nghe_nghiep=?, tinh_trang='DA_DK' WHERE ma_cd=?",
               (data["ho_ten"], data["ngay_sinh"], data["so_cccd"], data["que_quan"] or None, data["noi_thuong_tru"],
                data["trinh_do_vh"] or None, data["nghe_nghiep"] or None, ma_cd))
    ma_ll = "LL" + ma_cd[2:]
    db.execute(f"INSERT INTO LYLICH (ma_ll, ma_cd, ngay_khai, {', '.join(TRUONG_LY_LICH)}, ma_nd, ten_nd) "
               f"VALUES (?,?,?,{','.join('?' * len(TRUONG_LY_LICH))},?,?)",
               (ma_ll, ma_cd, hom_nay, *[ll[k] for k in TRUONG_LY_LICH], ma_nd, ten_nd))
    for stt, (ten, qh, nam_sinh, nghe) in enumerate(than_nhan, start=1):
        db.execute("INSERT INTO CT_LYLICH VALUES (?,?,?,?,?,?,NULL)", (ma_ll, stt, ten, qh, nam_sinh, nghe))
    so_gcn = f"GCN-{core.today().year}-{ma_cd[2:]}"
    db.execute("INSERT INTO GIAYCHUNGNHAN VALUES (?,?,?,?,?,?,?,?)",
               (so_gcn, ma_cd, hom_nay, NOI_DK, hom_nay, form_str("nguoi_ky_gcn") or giay["nguoi_ky"], ma_nd, ten_nd))
    db.execute("UPDATE GIAYTRIEUTAP SET co_mat=1 WHERE so_giay=?", (giay["so_giay"],))
    log("Sửa", "CONGDAN", {"ma_cd": ma_cd, "truoc": truoc,
                           "sau": {**{k: data[k] or None for k in truoc if k in data}, "tinh_trang": "DA_DK"}})
    log("Thêm", "LYLICH,GIAYCHUNGNHAN", {"ma_ll": ma_ll, "so_than_nhan": len(than_nhan), "so_gcn": so_gcn})
    db.commit()
    flash(f"Đã đăng ký NVQS lần đầu cho {ma_cd}, cấp giấy chứng nhận số {so_gcn}.", "ok")
    return True


# ---------------------------------------------------------------- 01.04
LOAI_BD = ("BO_SUNG", "CHUYEN_DI", "CHUYEN_DEN", "TAM_VANG")


@bp.route("/0104", methods=["GET", "POST"])
@need("01.04")
def f0104():
    """Ghi biến động (Điều 17) vào BIENDONG; cập nhật nơi cư trú, tình trạng ở CONGDAN."""
    db = get_db()
    if request.method == "POST":
        _bien_dong(db)
        return redirect(url_for("m01.f0104"))
    ds = db.execute("SELECT c.ma_cd, c.ho_ten, c.ngay_sinh, c.tinh_trang FROM CONGDAN c WHERE EXISTS "
                    "(SELECT 1 FROM GIAYCHUNGNHAN g WHERE g.ma_cd=c.ma_cd) ORDER BY c.ma_cd").fetchall()
    bd = db.execute("SELECT b.*, c.ho_ten FROM BIENDONG b JOIN CONGDAN c ON c.ma_cd=b.ma_cd "
                    "ORDER BY b.ma_bd DESC LIMIT 50").fetchall()
    return page("m01/f0104.html", ds=ds, bd=bd, loai=LOAI_BD, thon=_thon(db))


CHUYEN_DI_DUOC = ("DA_DK", "TAM_HOAN", "MIEN")


def _kiem_bien_dong(db, cd, loai: str, ngay: str, ma_thon: str) -> str | None:
    """Điều kiện ghi biến động (Điều 17, 19); trả về lỗi hoặc None."""
    if cd is None:
        return "Chưa chọn công dân."
    if not db.execute("SELECT 1 FROM GIAYCHUNGNHAN WHERE ma_cd=?", (cd["ma_cd"],)).fetchone():
        return "Công dân chưa có giấy chứng nhận đăng ký NVQS (K07), không ghi biến động."
    if loai not in LOAI_BD:
        return "Loại biến động không hợp lệ."
    nd = core.parse_date(ngay)
    if nd is None or nd > core.today():
        return "Ngày biến động không hợp lệ (không sau ngày hiện tại)."
    cuoi = db.execute("SELECT loai_bd, ngay_bd FROM BIENDONG WHERE ma_cd=? ORDER BY ngay_bd DESC, ma_bd DESC LIMIT 1",
                      (cd["ma_cd"],)).fetchone()
    if cuoi and nd < core.parse_date(cuoi["ngay_bd"]):
        return f"Ngày biến động không được trước biến động gần nhất ({cuoi['ngay_bd']})."
    if ma_thon and loai in ("BO_SUNG", "CHUYEN_DEN") and not db.execute(
            "SELECT 1 FROM THON WHERE ma_thon=?", (ma_thon,)).fetchone():
        return "Thôn không có trong danh mục."
    if loai == "CHUYEN_DI" and cd["tinh_trang"] not in CHUYEN_DI_DUOC:
        return (f"Không ghi chuyển đi cho công dân đang ở tình trạng {cd['tinh_trang']} "
                "(đã ra khỏi danh sách, đang xét duyệt hoặc đã nhập ngũ).")
    if loai == "CHUYEN_DEN":
        if cd["tinh_trang"] != "RA_KHOI_DS" or not cuoi or cuoi["loai_bd"] != "CHUYEN_DI":
            return "Chỉ ghi chuyển đến cho công dân đã chuyển đi khỏi xã (biến động gần nhất là chuyển đi)."
        if not core.trong_do_tuoi_dang_ky(cd["ngay_sinh"], cd["trinh_do_vh"], core.today().year):
            return "Công dân đã quá tuổi thực hiện NVQS, không đưa trở lại danh sách (Điều 19)."
    return None


def _bien_dong(db):
    ma_cd, loai, ngay = form_str("ma_cd"), form_str("loai_bd"), form_str("ngay_bd")
    ma_thon = form_str("ma_thon")
    cd = db.execute("SELECT * FROM CONGDAN WHERE ma_cd=?", (ma_cd,)).fetchone()
    loi = _kiem_bien_dong(db, cd, loai, ngay, ma_thon)
    if loi:
        flash(loi, "loi")
        return
    noi, noi_dung = form_str("noi_di_den") or None, form_str("noi_dung") or None
    ma_nd, ten_nd = stamp()
    db.execute("INSERT INTO BIENDONG (ma_cd, loai_bd, ngay_bd, noi_di_den, noi_dung, ma_nd, ten_nd) "
               "VALUES (?,?,?,?,?,?,?)", (ma_cd, loai, ngay, noi, noi_dung, ma_nd, ten_nd))
    truoc = {"tinh_trang": cd["tinh_trang"], "noi_thuong_tru": cd["noi_thuong_tru"], "ma_thon": cd["ma_thon"]}
    sau = dict(truoc)
    if loai == "CHUYEN_DI":
        sau["tinh_trang"] = "RA_KHOI_DS"
    elif loai == "CHUYEN_DEN":
        # Chuyển đến: đăng ký lại tại xã; tạm hoãn, miễn (nếu có) phải xét lại ở 03.02
        sau["tinh_trang"] = "DA_DK"
    if loai in ("BO_SUNG", "CHUYEN_DEN"):
        sau["ma_thon"] = ma_thon or truoc["ma_thon"]
        sau["noi_thuong_tru"] = form_str("noi_thuong_tru") or truoc["noi_thuong_tru"]
    if sau != truoc:
        db.execute("UPDATE CONGDAN SET tinh_trang=?, noi_thuong_tru=?, ma_thon=? WHERE ma_cd=?",
                   (sau["tinh_trang"], sau["noi_thuong_tru"], sau["ma_thon"], ma_cd))
    log("Thêm", "BIENDONG", {"ma_cd": ma_cd, "loai_bd": loai, "ngay_bd": ngay, "truoc": truoc, "sau": sau})
    db.commit()
    flash(f"Đã ghi biến động {loai} cho {ma_cd}.", "ok")


# ---------------------------------------------------------------- 01.05
@bp.route("/0105", methods=["GET", "POST"])
@need("01.05")
def f0105():
    """Phúc tra nguồn: tuổi tại ngày giao quân (Điều 30); đưa ra khỏi danh sách (Điều 19)."""
    db = get_db()
    dots = db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()
    ma_dot = request.values.get("dot") or (dots[0]["ma_dot"] if dots else "")
    d = core.dot(db, ma_dot)
    if d is None:
        flash("Chưa có đợt tuyển quân.", "loi")
        return page("m01/f0105.html", dots=dots, d=None, rows=[], tong={})
    if core.parse_date(d["ngay_giao_quan"]) is None:
        flash(f"Đợt {d['ma_dot']} chưa có ngày giao quân, chưa tính được độ tuổi gọi nhập ngũ (Điều 30).", "loi")
        return page("m01/f0105.html", dots=dots, d=None, rows=[], tong={})
    if request.method == "POST":
        if d["ma_dot"] != core.dot_hien_tai(db)["ma_dot"]:
            flash("Chỉ phúc tra nguồn cho đợt tuyển quân đang thực hiện.", "loi")
        else:
            _phuc_tra(db, d)
        return redirect(url_for("m01.f0105", dot=d["ma_dot"]))
    rows = []
    for r in db.execute(
            "SELECT c.*, (SELECT loai_bd FROM BIENDONG b WHERE b.ma_cd=c.ma_cd ORDER BY ngay_bd DESC, ma_bd DESC "
            "LIMIT 1) bd FROM CONGDAN c WHERE c.tinh_trang IN ('DA_DK','TAM_HOAN','DU_DK') ORDER BY c.ma_cd"):
        rows.append({**dict(r), "tuoi": core.tuoi(r["ngay_sinh"], d["ngay_giao_quan"]),
                     "trong_tuoi": core.trong_do_tuoi_goi(r["ngay_sinh"], r["trinh_do_vh"], d["ngay_giao_quan"])})
    tong = {"nguon": sum(1 for r in rows if r["trong_tuoi"] and r["tinh_trang"] == "DA_DK"),
            "ngoai": sum(1 for r in rows if not r["trong_tuoi"])}
    return page("m01/f0105.html", dots=dots, d=d, rows=rows, tong=tong)


def _phuc_tra(db, d):
    """Đưa ra khỏi danh sách (Điều 19): quá tuổi gọi nhập ngũ tại ngày giao quân; đã chuyển đi."""
    ra = []
    for r in db.execute("SELECT c.*, EXISTS (SELECT 1 FROM BIENDONG b WHERE b.ma_cd=c.ma_cd AND b.loai_bd='CHUYEN_DI' "
                        "AND NOT EXISTS (SELECT 1 FROM BIENDONG b2 WHERE b2.ma_cd=c.ma_cd AND b2.loai_bd='CHUYEN_DEN' "
                        "AND b2.ngay_bd >= b.ngay_bd)) chuyen_di "
                        "FROM CONGDAN c WHERE c.tinh_trang IN ('DA_DK','TAM_HOAN')").fetchall():
        qua_tuoi = core.tuoi(r["ngay_sinh"], d["ngay_giao_quan"]) > core.tuoi_goi_toi_da(r["trinh_do_vh"])
        if qua_tuoi or r["chuyen_di"]:
            ly_do = "quá tuổi gọi nhập ngũ (Điều 30)" if qua_tuoi else "đã chuyển đi (Điều 17)"
            db.execute("UPDATE CONGDAN SET tinh_trang='RA_KHOI_DS' WHERE ma_cd=?", (r["ma_cd"],))
            log("Sửa", "CONGDAN", {"ma_cd": r["ma_cd"], "truoc": r["tinh_trang"], "sau": "RA_KHOI_DS",
                                   "ly_do": f"Điều 19 – {ly_do}"})
            ra.append(r["ma_cd"])
    log("Duyệt", "CONGDAN", {"phuc_tra_dot": d["ma_dot"], "dua_ra_khoi_ds": len(ra)})
    db.commit()
    flash(f"Phúc tra xong: đưa {len(ra)} công dân ra khỏi danh sách"
          + (f" ({', '.join(ra)})" if ra else "") + ". Báo cáo kết quả với Chỉ huy trưởng.", "ok")
