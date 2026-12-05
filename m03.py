"""M03 – Xét duyệt tiêu chuẩn nhập ngũ (bước 4, 5): 03.01 – 03.05. KS05, KS06, KS07, KS08, KS11."""
from __future__ import annotations

from flask import Blueprint, flash, redirect, request, url_for

import core
import views
from kiemsoat import chon_dot, form_str, get_db, la_dot_hien_tai, log, need, page, stamp

bp = Blueprint("m03", __name__, url_prefix="/xet-duyet")

KINH_GUI = "Hội đồng NVQS xã"
NGUOI_NHAN_XET = "Trưởng Công an xã"
PHAN_LOAI_DAT = range(1, core.PHAN_LOAI_DAT_TOI_DA + 1)
TOI_DA_LY_DO = 300
LOAI_TH_DE_NGHI = {"TAM_HOAN": "TAM_HOAN", "MIEN": "MIEN_GOI"}
TINH_TRANG_QD = {"TAM_HOAN": "TAM_HOAN", "MIEN": "MIEN"}
DA_CHOT_XD = ("HD_THONG_QUA", "TINH_PD")
LOI_KS07 = "Phải nhập nhận xét mục IV và người ký nhận xét (Trưởng Công an cấp xã) – KS07."


# ---------------------------------------------------------------- dùng chung
def _dots(db):
    return db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()


def _ve(endpoint: str, d):
    return redirect(url_for(endpoint, dot=d["ma_dot"]))


def _bat_dau(db):
    """Đợt đang chọn; POST chỉ cho đợt hiện tại. Trả về (d, phản hồi chuyển hướng hoặc None)."""
    d = chon_dot(db)
    if d is None:
        flash("Chưa có đợt tuyển quân (K01).", "loi")
        return None, redirect(url_for("trang_chu"))
    if request.method == "POST" and not la_dot_hien_tai(db, d):
        flash("Chỉ cập nhật cho đợt tuyển quân đang thực hiện.", "loi")
        return d, None
    return d, None


def _ghi_duoc(db, d) -> bool:
    return request.method == "POST" and la_dot_hien_tai(db, d)


def _xd(db, ma_cd: str, ma_dot: str):
    return db.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (ma_cd, ma_dot)).fetchone()


def _ma_xd(d, ma_cd: str) -> str:
    return f"XD{d['nam_tuyen_quan']}{ma_cd[2:]}"


def _da_khoa(x) -> bool:
    """Kết quả đủ điều kiện đã được Hội đồng thông qua hoặc đã chốt diện gọi: không xét lại, không sửa."""
    return bool(x) and (bool(x["dien_goi"]) or (x["tt_xet_duyet"] in DA_CHOT_XD and x["du_dieu_kien"] == 1))


def _huy_ket_qua_xet(db, x):
    """Dữ kiện đầu vào đổi → kết quả xét (chưa khóa) không còn đúng, phải xét lại ở 03.05."""
    if x and x["du_dieu_kien"] is not None and not _da_khoa(x):
        db.execute("UPDATE XETDUYET SET du_dieu_kien=NULL, ly_do_khong_du=NULL, tt_xet_duyet=NULL, ma_kiem_tra=NULL "
                   "WHERE ma_xd=?", (x["ma_xd"],))


def _cap_nhat_ma(db, ma_xd: str):
    """KS08: tính lại mã kiểm tra của kết quả xét duyệt đã có trạng thái."""
    db.execute("UPDATE XETDUYET SET ma_kiem_tra=? WHERE ma_xd=? AND tt_xet_duyet IS NOT NULL",
               (core.ma_kiem_tra_xd(db, ma_xd), ma_xd))


# ---------------------------------------------------------------- 03.01
@bp.route("/0301", methods=["GET", "POST"])
@need("03.01")
def f0301():
    """Tiếp nhận đơn xin tạm hoãn (bắt buộc giấy tờ chứng minh, KS05) và đơn tình nguyện."""
    db = get_db()
    d, ve = _bat_dau(db)
    if ve:
        return ve
    if _ghi_duoc(db, d):
        if form_str("loai_don") == "tinh_nguyen":
            _don_tinh_nguyen(db, d)
        else:
            _don_tam_hoan(db, d)
    if request.method == "POST":
        return _ve("m03.f0301", d)
    cds = db.execute("SELECT ma_cd, ho_ten, ngay_sinh FROM CONGDAN WHERE tinh_trang='DA_DK' ORDER BY ho_ten").fetchall()
    th = db.execute("SELECT * FROM TRUONGHOP WHERE loai_th='TAM_HOAN' ORDER BY ma_th").fetchall()
    don_th = db.execute("SELECT d.*, c.ho_ten, t.can_cu FROM DONTAMHOAN d JOIN CONGDAN c ON c.ma_cd=d.ma_cd "
                        "JOIN TRUONGHOP t ON t.ma_th=d.ma_th WHERE d.ma_dot=? ORDER BY d.ma_don", (d["ma_dot"],)).fetchall()
    don_tn = db.execute("SELECT d.*, c.ho_ten FROM DONTINHNGUYEN d JOIN CONGDAN c ON c.ma_cd=d.ma_cd "
                        "WHERE d.ma_dot=? ORDER BY d.ma_don", (d["ma_dot"],)).fetchall()
    return page("m03/f0301.html", dots=_dots(db), d=d, cds=cds, th=th, don_th=don_th, don_tn=don_tn,
                hien_tai=la_dot_hien_tai(db, d), kinh_gui=KINH_GUI)


DO_DAI = {"kinh_gui": 100, "ly_do": 500, "giay_to_kem": 300, "tinh_trang_sk": 100, "hoan_canh": 500}


def _kiem_don(db, d, ma_cd: str, ngay: str) -> str | None:
    cd = db.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma_cd,)).fetchone()
    if cd is None or cd["tinh_trang"] != "DA_DK":
        return "Chỉ tiếp nhận đơn của công dân đã đăng ký NVQS, chưa tạm hoãn, miễn."
    nd = core.parse_date(ngay)
    if nd is None or nd > core.today() or nd < core.dau_dot(d):
        return "Ngày đơn không hợp lệ (trong năm thực hiện của đợt, không sau ngày hiện tại)."
    for k, toi_da in DO_DAI.items():
        if len(form_str(k)) > toi_da:
            return f"Trường {k} tối đa {toi_da} ký tự."
    return None


def _don_tam_hoan(db, d):
    ma_cd, ma_th, ngay = form_str("ma_cd"), form_str("ma_th"), form_str("ngay_don")
    ly_do, giay_to = form_str("ly_do"), form_str("giay_to_kem")
    loi = _kiem_don(db, d, ma_cd, ngay)
    if not loi and not db.execute("SELECT 1 FROM TRUONGHOP WHERE ma_th=? AND loai_th='TAM_HOAN'", (ma_th,)).fetchone():
        loi = "KS05: lý do tạm hoãn phải thuộc một trường hợp trong danh mục (khoản 1 Điều 41)."
    if not loi and not giay_to:
        loi = "KS05: đơn xin tạm hoãn phải kèm giấy tờ chứng minh; hướng dẫn công dân bổ sung."
    if not loi and not ly_do:
        loi = "Thiếu lý do xin tạm hoãn."
    if not loi and db.execute("SELECT 1 FROM DONTAMHOAN WHERE ma_cd=? AND ma_dot=?", (ma_cd, d["ma_dot"])).fetchone():
        loi = "Công dân đã có đơn xin tạm hoãn trong đợt này."
    if not loi and db.execute("SELECT 1 FROM DONTINHNGUYEN WHERE ma_cd=? AND ma_dot=?",
                              (ma_cd, d["ma_dot"])).fetchone():
        loi = "Công dân đã có đơn tình nguyện trong đợt này."
    if loi:
        flash(loi, "loi")
        return
    ma = core.next_id(db, "DONTAMHOAN", "ma_don", "DTH", 4)
    ma_nd, ten_nd = stamp()
    db.execute("INSERT INTO DONTAMHOAN VALUES (?,?,?,?,?,?,?,?,?,?)",
               (ma, ma_cd, d["ma_dot"], ma_th, core.parse_date(ngay).isoformat(), form_str("kinh_gui") or KINH_GUI, ly_do, giay_to,
                ma_nd, ten_nd))
    log("Thêm", "DONTAMHOAN", {"ma_don": ma, "ma_cd": ma_cd, "ma_th": ma_th, "giay_to_kem": giay_to[:100]})
    db.commit()
    flash(f"Đã tiếp nhận đơn xin tạm hoãn của {ma_cd}; chuyển Hội đồng NVQS xét (03.02).", "ok")


def _don_tinh_nguyen(db, d):
    ma_cd, ngay = form_str("ma_cd"), form_str("ngay_don")
    loi = _kiem_don(db, d, ma_cd, ngay)
    if not loi and db.execute("SELECT 1 FROM DONTINHNGUYEN WHERE ma_cd=? AND ma_dot=?",
                              (ma_cd, d["ma_dot"])).fetchone():
        loi = "Công dân đã có đơn tình nguyện trong đợt này."
    x = _xd(db, ma_cd, d["ma_dot"])
    co_don_th = db.execute("SELECT 1 FROM DONTAMHOAN WHERE ma_cd=? AND ma_dot=?", (ma_cd, d["ma_dot"])).fetchone()
    if not loi and ((x and x["tt_tam_hoan"]) or co_don_th):
        loi = "Công dân đang có đơn, đề nghị tạm hoãn, miễn trong đợt; Hội đồng xem xét trước khi nhận đơn tình nguyện."
    if loi:
        flash(loi, "loi")
        return
    ma = core.next_id(db, "DONTINHNGUYEN", "ma_don", "DTN", 4)
    ma_nd, ten_nd = stamp()
    db.execute("INSERT INTO DONTINHNGUYEN VALUES (?,?,?,?,?,?,?,?,?)",
               (ma, ma_cd, d["ma_dot"], core.parse_date(ngay).isoformat(), form_str("kinh_gui") or KINH_GUI,
                form_str("tinh_trang_sk") or None, form_str("hoan_canh") or None, ma_nd, ten_nd))
    log("Thêm", "DONTINHNGUYEN", {"ma_don": ma, "ma_cd": ma_cd})
    db.commit()
    flash(f"Đã tiếp nhận đơn tình nguyện của {ma_cd}; công dân giữ trong diện tuyển chọn.", "ok")


# ---------------------------------------------------------------- 03.02
@bp.route("/0302", methods=["GET", "POST"])
@need("03.02")
def f0302():
    """Hội đồng NVQS xét đơn (03.01) và người sơ tuyển diện miễn (02.02); ghi đề nghị (KS05)."""
    db = get_db()
    d, ve = _bat_dau(db)
    if ve:
        return ve
    if _ghi_duoc(db, d):
        _de_nghi(db, d)
    if request.method == "POST":
        return _ve("m03.f0302", d)
    rows = db.execute(
        "SELECT 'Đơn xin tạm hoãn' AS nguon, dt.ma_cd, c.ho_ten, t.can_cu, dt.ly_do, dt.ma_th, 'TAM_HOAN' AS goi_y, "
        "x.tt_tam_hoan, x.so_qd_th_mien, x.de_nghi_hd FROM DONTAMHOAN dt JOIN CONGDAN c ON c.ma_cd=dt.ma_cd "
        "JOIN TRUONGHOP t ON t.ma_th=dt.ma_th LEFT JOIN XETDUYET x ON x.ma_cd=dt.ma_cd AND x.ma_dot=dt.ma_dot "
        "WHERE dt.ma_dot=:dot UNION ALL "
        "SELECT 'Sơ tuyển: mắc bệnh diện miễn', p.ma_cd, c.ho_ten, t.can_cu, p.tien_su_bt, x.ma_th, 'MIEN', "
        "x.tt_tam_hoan, x.so_qd_th_mien, x.de_nghi_hd FROM PHIEUSUCKHOE p JOIN CONGDAN c ON c.ma_cd=p.ma_cd "
        "LEFT JOIN XETDUYET x ON x.ma_cd=p.ma_cd AND x.ma_dot=p.ma_dot LEFT JOIN TRUONGHOP t ON t.ma_th=x.ma_th "
        "WHERE p.ma_dot=:dot AND p.kl_so_tuyen='MIEN' ORDER BY 1", {"dot": d["ma_dot"]}).fetchall()
    th = db.execute("SELECT * FROM TRUONGHOP WHERE loai_th IN ('TAM_HOAN','MIEN_GOI') ORDER BY ma_th").fetchall()
    return page("m03/f0302.html", dots=_dots(db), d=d, rows=rows, th=th)


def _kiem_de_nghi(db, d, ma_cd: str, de_nghi: str, ma_th: str) -> str | None:
    co_don = db.execute("SELECT 1 FROM DONTAMHOAN WHERE ma_cd=? AND ma_dot=?", (ma_cd, d["ma_dot"])).fetchone()
    mien_st = db.execute("SELECT 1 FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot=? AND kl_so_tuyen='MIEN'",
                         (ma_cd, d["ma_dot"])).fetchone()
    if not (co_don or mien_st):
        return "Công dân không có đơn tạm hoãn (03.01) hoặc kết luận sơ tuyển diện miễn (02.02)."
    if de_nghi not in LOAI_TH_DE_NGHI:
        return "Đề nghị phải là TAM_HOAN hoặc MIEN."
    if not db.execute("SELECT 1 FROM TRUONGHOP WHERE ma_th=? AND loai_th=?", (ma_th, LOAI_TH_DE_NGHI[de_nghi])).fetchone():
        return "KS05: trường hợp không khớp loại đề nghị (khoản 1: tạm hoãn, khoản 2: miễn – Điều 41)."
    if db.execute("SELECT 1 FROM DONTINHNGUYEN WHERE ma_cd=? AND ma_dot=?", (ma_cd, d["ma_dot"])).fetchone():
        return "Công dân có đơn tình nguyện, giữ trong diện tuyển chọn."
    x = _xd(db, ma_cd, d["ma_dot"])
    if x and x["tt_tam_hoan"] == "TINH_QD":
        return "KS05: cấp tỉnh đã quyết định, Hội đồng không sửa đề nghị."
    if _da_khoa(x):
        return "Công dân đã được Hội đồng thông qua danh sách đủ điều kiện, không đề nghị tạm hoãn, miễn."
    return None


def _de_nghi(db, d):
    ma_cd, de_nghi, ma_th = form_str("ma_cd"), form_str("de_nghi_hd"), form_str("ma_th")
    loi = _kiem_de_nghi(db, d, ma_cd, de_nghi, ma_th)
    if loi:
        flash(loi, "loi")
        return
    x = _xd(db, ma_cd, d["ma_dot"])
    ma_nd, ten_nd = stamp()
    sau = {"ma_th": ma_th, "de_nghi_hd": de_nghi, "tt_tam_hoan": "HD_DE_NGHI"}
    if x is None:
        ma_xd = _ma_xd(d, ma_cd)
        db.execute("INSERT INTO XETDUYET (ma_xd, ma_cd, ma_dot, ma_th, de_nghi_hd, tt_tam_hoan, ngay_xet, ma_nd, ten_nd) "
                   "VALUES (?,?,?,?,?,'HD_DE_NGHI',?,?,?)",
                   (ma_xd, ma_cd, d["ma_dot"], ma_th, de_nghi, core.today().isoformat(), ma_nd, ten_nd))
        truoc = None
    else:
        ma_xd = x["ma_xd"]
        truoc = {k: x[k] for k in sau}
        _huy_ket_qua_xet(db, x)
        db.execute("UPDATE XETDUYET SET ma_th=?, de_nghi_hd=?, tt_tam_hoan='HD_DE_NGHI', ma_nd=?, ten_nd=? "
                   "WHERE ma_xd=?", (ma_th, de_nghi, ma_nd, ten_nd, ma_xd))
    log("Thêm" if truoc is None else "Sửa", "XETDUYET", {"ma_xd": ma_xd, "ma_cd": ma_cd, "truoc": truoc, "sau": sau})
    db.commit()
    flash(f"Đã ghi đề nghị {views.f_nhan(de_nghi).lower()} cho {ma_cd}; báo cáo Chủ tịch UBND cấp tỉnh (khoản 2 Điều 39).", "ok")


# ---------------------------------------------------------------- 03.03
@bp.route("/0303", methods=["GET", "POST"])
@need("03.03")
def f0303():
    """Ghi quyết định tạm hoãn, miễn của Chủ tịch UBND cấp tỉnh (bắt buộc số QĐ, KS05); cập nhật tình trạng."""
    db = get_db()
    d, ve = _bat_dau(db)
    if ve:
        return ve
    if _ghi_duoc(db, d):
        _quyet_dinh(db, d)
    if request.method == "POST":
        return _ve("m03.f0303", d)
    rows = db.execute("SELECT x.*, c.ho_ten, c.tinh_trang, t.can_cu FROM XETDUYET x JOIN CONGDAN c ON c.ma_cd=x.ma_cd "
                      "LEFT JOIN TRUONGHOP t ON t.ma_th=x.ma_th WHERE x.ma_dot=? AND x.tt_tam_hoan IS NOT NULL "
                      "ORDER BY x.tt_tam_hoan, x.ma_cd", (d["ma_dot"],)).fetchall()
    return page("m03/f0303.html", dots=_dots(db), d=d, rows=rows)


def _quyet_dinh(db, d):
    ma_cd, so_qd, kq = form_str("ma_cd"), form_str("so_qd_th_mien"), form_str("ket_qua")
    x = _xd(db, ma_cd, d["ma_dot"])
    loi = None
    if x is None or x["tt_tam_hoan"] != "HD_DE_NGHI":
        loi = "KS05: chỉ ghi quyết định cho đề nghị Hội đồng đã lập (03.02), chưa có quyết định."
    elif kq not in ("CHAP_THUAN", "KHONG"):
        loi = "Kết quả quyết định không hợp lệ."
    elif kq == "CHAP_THUAN" and not so_qd:
        loi = "KS05: bắt buộc số quyết định của Chủ tịch UBND cấp tỉnh."
    elif len(so_qd) > 20:
        loi = "Số quyết định tối đa 20 ký tự."
    if loi:
        flash(loi, "loi")
        return
    cd = db.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma_cd,)).fetchone()
    _huy_ket_qua_xet(db, x)
    truoc = {"tt_tam_hoan": x["tt_tam_hoan"], "so_qd_th_mien": x["so_qd_th_mien"], "tinh_trang": cd["tinh_trang"]}
    if kq == "CHAP_THUAN":
        tinh_trang = TINH_TRANG_QD[x["de_nghi_hd"]]
        db.execute("UPDATE XETDUYET SET tt_tam_hoan='TINH_QD', so_qd_th_mien=? WHERE ma_xd=?", (so_qd, x["ma_xd"]))
        db.execute("UPDATE CONGDAN SET tinh_trang=? WHERE ma_cd=?", (tinh_trang, ma_cd))
        sau = {"tt_tam_hoan": "TINH_QD", "so_qd_th_mien": so_qd, "tinh_trang": tinh_trang}
    else:
        db.execute("UPDATE XETDUYET SET tt_tam_hoan=NULL, de_nghi_hd=NULL, ma_th=NULL WHERE ma_xd=?", (x["ma_xd"],))
        sau = {"tt_tam_hoan": None, "so_qd_th_mien": None, "tinh_trang": cd["tinh_trang"]}
    log("Sửa", "XETDUYET,CONGDAN", {"ma_xd": x["ma_xd"], "ma_cd": ma_cd, "truoc": truoc, "sau": sau})
    db.commit()
    if kq == "CHAP_THUAN":
        flash(f"Đã ghi quyết định {so_qd}: {ma_cd} {sau['tinh_trang']}; công khai danh sách (khoản 3 Điều 35).", "ok")
    else:
        flash(f"Cấp tỉnh không chấp thuận đề nghị; {ma_cd} giữ trong diện tuyển chọn.", "canh")


# ---------------------------------------------------------------- 03.04
@bp.route("/0304", methods=["GET", "POST"])
@need("03.04")
def f0304():
    """Ghi nhận xét mục IV Lý lịch (MB03) của Công an cấp xã, kết luận chính trị (KS07). Không tự đánh giá."""
    db = get_db()
    d, ve = _bat_dau(db)
    if ve:
        return ve
    if _ghi_duoc(db, d):
        _chinh_tri(db, d)
    if request.method == "POST":
        return _ve("m03.f0304", d)
    rows = db.execute(
        "SELECT c.ma_cd, c.ho_ten, c.ngay_sinh, p.phan_loai_sk, l.*, "
        f"CASE WHEN {core.SQL_KL_DOT} THEN l.kl_chinh_tri END AS kl_dot "
        "FROM PHIEUSUCKHOE p JOIN CONGDAN c ON c.ma_cd=p.ma_cd JOIN LYLICH l ON l.ma_cd=p.ma_cd "
        "WHERE p.ma_dot=? AND p.kl_so_tuyen='DAT' ORDER BY kl_dot IS NOT NULL, c.ma_cd",
        (core.dau_dot(d).isoformat(), d["ma_dot"])).fetchall()
    return page("m03/f0304.html", dots=_dots(db), d=d, rows=rows, nguoi_nx=NGUOI_NHAN_XET)


def _chinh_tri(db, d):
    ma_cd, nx, nguoi = form_str("ma_cd"), form_str("nhan_xet_xa"), form_str("nguoi_nhan_xet")
    ngay, kl = form_str("ngay_nhan_xet"), form_str("kl_chinh_tri")
    ll = db.execute("SELECT l.* FROM LYLICH l JOIN PHIEUSUCKHOE p ON p.ma_cd=l.ma_cd WHERE l.ma_cd=? AND p.ma_dot=? "
                    "AND p.kl_so_tuyen='DAT'", (ma_cd, d["ma_dot"])).fetchone()
    x = _xd(db, ma_cd, d["ma_dot"])
    nd = core.parse_date(ngay)
    loi = None
    if ll is None:
        loi = "Chỉ xác minh công dân đạt sơ tuyển và đã có Lý lịch NVQS (Bảng 4.6, bước 4)."
    elif not nx or not nguoi:
        loi = LOI_KS07
    elif len(nx) > 500 or len(nguoi) > 50:
        loi = "Nhận xét tối đa 500 ký tự, người ký tối đa 50 ký tự."
    elif kl not in ("DAT", "KHONG_DAT"):
        loi = "Kết luận chính trị phải là DAT hoặc KHONG_DAT."
    elif nd is None or nd > core.today() or nd < core.dau_dot(d):
        loi = "Ngày nhận xét phải trong năm thực hiện của đợt, không sau ngày hiện tại."
    elif _da_khoa(x):
        loi = "Hội đồng đã thông qua danh sách, không sửa kết luận chính trị của công dân này."
    if loi:
        flash(loi, "loi")
        return
    cot = ("nhan_xet_xa", "nguoi_nhan_xet", "ngay_nhan_xet", "kl_chinh_tri")
    truoc = {k: ll[k] for k in cot}
    sau = dict(zip(cot, (nx, nguoi, nd.isoformat(), kl)))
    ma_nd, _ = stamp()
    db.execute("UPDATE LYLICH SET nhan_xet_xa=?, nguoi_nhan_xet=?, ngay_nhan_xet=?, kl_chinh_tri=?, ma_nd_xm=? "
               "WHERE ma_ll=?", (*sau.values(), ma_nd, ll["ma_ll"]))
    if truoc["kl_chinh_tri"] != kl or truoc["ngay_nhan_xet"] != sau["ngay_nhan_xet"]:
        _huy_ket_qua_xet(db, x)
    log("Sửa", "LYLICH", {"ma_ll": ll["ma_ll"], "ma_cd": ma_cd, "truoc": truoc, "sau": sau})
    db.commit()
    flash(f"Đã ghi kết quả xác minh chính trị ({views.f_nhan(kl).lower()}) cho {ma_cd}.", "ok")


# ---------------------------------------------------------------- 03.05
@bp.route("/0305", methods=["GET", "POST"])
@need("03.05")
def f0305():
    """Xét 6 điều kiện (Bảng 4.6 bước 5), ghi từng lý do không đủ (KS08); Hội đồng thông qua; mã kiểm tra."""
    db = get_db()
    d, ve = _bat_dau(db)
    if ve:
        return ve
    if _ghi_duoc(db, d):
        if form_str("hanh_dong") == "thong_qua":
            _thong_qua(db, d)
        else:
            _xet(db, d)
    if request.method == "POST":
        return _ve("m03.f0305", d)
    rows = db.execute(
        "SELECT x.*, c.ho_ten, p.phan_loai_sk, l.kl_chinh_tri FROM XETDUYET x JOIN CONGDAN c ON c.ma_cd=x.ma_cd "
        "LEFT JOIN PHIEUSUCKHOE p ON p.ma_cd=x.ma_cd AND p.ma_dot=x.ma_dot LEFT JOIN LYLICH l ON l.ma_cd=x.ma_cd "
        "WHERE x.ma_dot=? AND x.du_dieu_kien IS NOT NULL ORDER BY x.du_dieu_kien DESC, p.phan_loai_sk, x.ma_cd",
        (d["ma_dot"],)).fetchall()
    return page("m03/f0305.html", dots=_dots(db), d=d, rows=rows, tk=_thong_ke(db, d))


def _thong_ke(db, d) -> dict:
    q = lambda sql: db.execute(sql, (d["ma_dot"],)).fetchone()[0]  # noqa: E731
    return {
        "chua_chot": q("SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_dot=? AND kl_so_tuyen='DAT' AND da_chot=0"),
        "chua_ct": db.execute(
            "SELECT COUNT(*) FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd WHERE p.ma_dot=? "
            f"AND p.kl_so_tuyen='DAT' AND NOT ({core.SQL_KL_DOT})",
            (d["ma_dot"], core.dau_dot(d).isoformat())).fetchone()[0],
        "du": q("SELECT COUNT(*) FROM XETDUYET WHERE ma_dot=? AND du_dieu_kien=1"),
        "du_thao": q("SELECT COUNT(*) FROM XETDUYET WHERE ma_dot=? AND tt_xet_duyet='DU_THAO'"),
    }


def ly_do_khong_du(db, d, cd, phieu, ll, x) -> list[str]:
    """6 điều kiện đủ điều kiện gọi nhập ngũ (Bảng 4.6 bước 5). Trả về danh sách lý do không đủ."""
    ly_do = []
    if not core.trong_do_tuoi_goi(cd["ngay_sinh"], cd["trinh_do_vh"], d["ngay_giao_quan"]):
        ly_do.append("Ngoài độ tuổi gọi nhập ngũ tại ngày giao quân (Điều 30)")
    if cd["tinh_trang"] in ("TAM_HOAN", "MIEN") or (x and x["tt_tam_hoan"] == "TINH_QD"):
        ly_do.append("Đã có quyết định tạm hoãn, miễn (Điều 41, 42)")
    elif x and x["tt_tam_hoan"] == "HD_DE_NGHI":
        ly_do.append("Đang chờ quyết định tạm hoãn, miễn của cấp tỉnh – bước 5")
    if phieu is None or not phieu["da_chot"]:
        ly_do.append("Chưa có kết quả khám đã chốt – bước 3")
    elif not core.psk_dung_ma(db, phieu):
        ly_do.append("Mã kiểm tra kết quả khám không khớp (KS06)")
    elif phieu["phan_loai_sk"] not in PHAN_LOAI_DAT:
        ly_do.append(f"Sức khỏe loại {phieu['phan_loai_sk']}, không đạt (điểm c khoản 1 Điều 31)")
    kl = core.kl_chinh_tri_dot(ll, d)
    if kl is None:
        ly_do.append("Chưa có kết quả xác minh chính trị – bước 4")
    elif kl != "DAT":
        ly_do.append("Kết luận chính trị không đạt (điểm a, b khoản 1 Điều 31)")
    if not (cd["trinh_do_vh"] or "").strip():
        ly_do.append("Chưa có trình độ văn hóa (điểm d khoản 1 Điều 31)")
    return ly_do


def _xet(db, d):
    """Xét (dự thảo) cho mọi công dân đạt sơ tuyển của đợt; bỏ qua kết quả Hội đồng đã thông qua."""
    if core.parse_date(d["ngay_giao_quan"]) is None:
        flash("Đợt chưa có ngày giao quân, chưa xét được độ tuổi (Điều 30).", "loi")
        return
    ma_nd, ten_nd = stamp()
    hom_nay = core.today().isoformat()
    so_xet = so_du = bo_qua = 0
    for p in db.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_dot=? AND kl_so_tuyen='DAT' ORDER BY ma_cd",
                        (d["ma_dot"],)).fetchall():
        cd = db.execute("SELECT * FROM CONGDAN WHERE ma_cd=?", (p["ma_cd"],)).fetchone()
        ll = db.execute("SELECT * FROM LYLICH WHERE ma_cd=?", (p["ma_cd"],)).fetchone()
        x = _xd(db, p["ma_cd"], d["ma_dot"])
        if _da_khoa(x):
            bo_qua += 1
            continue
        ly_do = ly_do_khong_du(db, d, cd, p, ll, x)
        du = 0 if ly_do else 1
        text = "; ".join(ly_do)[:TOI_DA_LY_DO] or None
        truoc = None if x is None else {k: x[k] for k in ("du_dieu_kien", "ly_do_khong_du", "tt_xet_duyet")}
        sau = {"du_dieu_kien": du, "ly_do_khong_du": text, "tt_xet_duyet": "DU_THAO"}
        if x is None:
            ma_xd = _ma_xd(d, p["ma_cd"])
            db.execute("INSERT INTO XETDUYET (ma_xd, ma_cd, ma_dot, ngay_xet, du_dieu_kien, ly_do_khong_du, tt_xet_duyet, "
                       "ma_nd, ten_nd) VALUES (?,?,?,?,?,?,'DU_THAO',?,?)",
                       (ma_xd, p["ma_cd"], d["ma_dot"], hom_nay, du, text, ma_nd, ten_nd))
        else:
            ma_xd = x["ma_xd"]
            db.execute("UPDATE XETDUYET SET ngay_xet=?, du_dieu_kien=?, ly_do_khong_du=?, tt_xet_duyet='DU_THAO', "
                       "ma_nd=?, ten_nd=? WHERE ma_xd=?", (hom_nay, du, text, ma_nd, ten_nd, ma_xd))
        _cap_nhat_ma(db, ma_xd)
        if truoc != sau:
            log("Sửa" if truoc else "Thêm", "XETDUYET", {"ma_xd": ma_xd, "truoc": truoc, "sau": sau})
        so_xet += 1
        so_du += du
    log("Duyệt", "XETDUYET", {"ma_dot": d["ma_dot"], "da_xet": so_xet, "du_dieu_kien": so_du, "bo_qua": bo_qua,
                              "tt_xet_duyet": "DU_THAO"})
    db.commit()
    flash(f"Đã xét {so_xet} công dân (dự thảo): {so_du} đủ điều kiện."
          + (f" Bỏ qua {bo_qua} kết quả Hội đồng đã thông qua." if bo_qua else ""), "ok")


def _thong_qua(db, d):
    """KS08: Hội đồng thông qua kết quả dự thảo; tính lại mã kiểm tra từng kết quả."""
    ds = [r[0] for r in db.execute("SELECT ma_xd FROM XETDUYET WHERE ma_dot=? AND tt_xet_duyet='DU_THAO'",
                                   (d["ma_dot"],))]
    if not ds:
        flash("Chưa có kết quả dự thảo để thông qua; bấm Xét trước.", "canh")
        return
    sai = [r["ma_cd"] for r in db.execute("SELECT * FROM XETDUYET WHERE ma_dot=? AND tt_xet_duyet='DU_THAO'",
                                          (d["ma_dot"],)) if not core.xd_dung_ma(db, r)]
    if sai:
        flash(f"KS08: kết quả xét duyệt của {', '.join(sai[:5])}{' và người khác' if len(sai) > 5 else ''} bị sửa ngoài "
              "quy trình (sai mã kiểm tra); xét lại trước khi thông qua.", "loi")
        return
    for ma in ds:
        db.execute("UPDATE XETDUYET SET tt_xet_duyet='HD_THONG_QUA' WHERE ma_xd=?", (ma,))
        _cap_nhat_ma(db, ma)
    log("Duyệt", "XETDUYET", {"ma_dot": d["ma_dot"], "truoc": "DU_THAO", "sau": "HD_THONG_QUA", "so_ket_qua": len(ds)})
    db.commit()
    flash(f"Hội đồng đã thông qua {len(ds)} kết quả xét duyệt; chuyển chốt quân số (04.01).", "ok")
