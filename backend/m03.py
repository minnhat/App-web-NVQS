"""M03 – Xét duyệt tiêu chuẩn nhập ngũ (bước 4, 5): 03.03.01 – 03.03.05. KS05, KS06, KS07, KS08, KS11."""
from __future__ import annotations
from flask import Blueprint, abort, flash, redirect, request, url_for
from backend import core
from backend.chungtu import receive
from backend.kiemsoat import chon_dot, form_str, get_db, need, page
from backend.printing import _cha_me
bp = Blueprint("m03", __name__, url_prefix="/xet-duyet")


@bp.route("/0301", methods=["GET", "POST"])
def f0301():
    """03.03.01 Lưu đơn xin tạm hoãn (MB05). Đơn tình nguyện lưu riêng ở 01.03.01 (M01)."""
    if request.values.get("mau") == "MB06":   # liên kết cũ của trang đơn chung
        return redirect(url_for("m01.don_tinh_nguyen", **request.args.to_dict(flat=True)), code=307)
    return _don_tam_hoan()


@need("03.03.01")
def _don_tam_hoan():
    return receive("0301", mau="MB05")


@bp.route("/0302", methods=["GET", "POST"])
@need("03.03.02")
def f0302():
    return receive("0302")


@bp.route("/0303", methods=["GET", "POST"])
@need("03.03.03")
def f0303():
    return receive("0303")


@bp.route("/0304", methods=["GET", "POST"])
@need("03.03.04")
def f0304():
    return receive("0304")


@bp.route("/0305", methods=["GET", "POST"])
@need("03.03.05")
def f0305():
    return receive("0305")


def approved_candidates(db, dot):
    """Đọc đúng danh sách đã phê duyệt của đợt để chuẩn bị trình ký."""
    names = (
        "p.ma_cd,p.ho_ten,p.ngay_sinh,p.noi_thuong_tru,p.nghe_nghiep,t.ten_thon,l.noi_lam_viec"
    )
    roster = db.execute(
        f"SELECT {names},v.so_van_ban AS so_phe_duyet "
        "FROM CHUNGTU v JOIN CT_CHUNGTU ct USING(id) JOIN CONGDAN p USING(ma_cd) "
        "JOIN THON t USING(ma_thon) LEFT JOIN LYLICH l USING(ma_cd) "
        "WHERE v.ma_cn='0401' AND v.ma_dot=? "
        "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) "
        "ORDER BY p.ho_ten,p.ma_cd,v.ngay_van_ban DESC,v.id DESC",
        (dot,),
    ).fetchall()
    if roster:
        latest = {}
        for row in roster:
            latest.setdefault(row["ma_cd"], row)
        return list(latest.values())
    baseline = db.execute(
        f"SELECT {names},x.ma_xd,x.ma_kiem_tra,x.so_qd_ds_tinh AS so_phe_duyet "
        "FROM XETDUYET x JOIN CONGDAN p USING(ma_cd) JOIN THON t USING(ma_thon) LEFT JOIN LYLICH l USING(ma_cd) "
        "WHERE x.ma_dot=? AND x.tt_xet_duyet='TINH_PD' AND x.du_dieu_kien=1 AND x.so_qd_ds_tinh<>'' "
        "ORDER BY p.ho_ten,p.ma_cd",
        (dot,),
    ).fetchall()
    return [row for row in baseline if core.xd_dung_ma(db, row)]


DRAFT_FIELDS = {
    "so_lenh": ("Số lệnh dự kiến", "text", 80),
    "ngay_ky": ("Ngày dự kiến ký", "date", 10),
    "co_quan": ("Cơ quan ban hành", "text", 150),
    "chuc_danh": ("Chức danh người ký", "text", 100),
    "nguoi_ky": ("Họ tên người ký dự kiến", "text", 100),
    "noi_thuong_tru": ("Nơi đăng ký thường trú", "text", 150),
    "noi_lam_viec": ("Nơi làm việc hoặc học tập", "text", 150),
    "cha": ("Họ và tên cha", "text", 60),
    "me": ("Họ và tên mẹ", "text", 60),
    "thoi_gian": ("Thời gian có mặt", "datetime-local", 16),
    "dia_diem": ("Địa điểm có mặt", "text", 150),
    "can_cu": ("Căn cứ ghi trên lệnh", "textarea", 1000),
}
DRAFT_REQUIRED = {"co_quan", "chuc_danh", "ngay_ky", "noi_thuong_tru", "thoi_gian", "dia_diem", "can_cu"}


@bp.route("/lenh-trinh-ky", methods=["GET", "POST"])
@need("03.03.05")
def lenh_trinh_ky():
    db = get_db()
    dot = chon_dot(db)
    if not dot:
        abort(404)
    candidates = approved_candidates(db, dot["ma_dot"])
    citizen_id = request.form.get("ma_cd") if request.method == "POST" else request.args.get("ma_cd")
    person = next((row for row in candidates if row["ma_cd"] == citizen_id), None)
    if citizen_id and person is None:
        abort(404)

    values, preview = {}, None
    if person:
        values = {**dict(person), **_cha_me(db, citizen_id),
                  "noi_lam_viec": person["noi_lam_viec"] or person["nghe_nghiep"],
                  "can_cu": f"Căn cứ danh sách đã phê duyệt số {person['so_phe_duyet']}."}
    if person and request.method == "POST":
        values.update({name: form_str(name) for name in DRAFT_FIELDS})
        signing_day = core.parse_date(values["ngay_ky"])
        arrival = core.parse_datetime(values["thoi_gian"])
        if (not all(values[name] for name in DRAFT_REQUIRED) or not signing_day or not arrival
                or any(len(values[name]) > limit for name, (_, _, limit) in DRAFT_FIELDS.items())):
            flash("Kiểm tra lại nội dung bắt buộc và thời gian ghi trên lệnh.", "loi")
        elif (arrival.date() - signing_day).days < 15:
            flash("Ngày có mặt phải cách ngày dự kiến ký ít nhất 15 ngày theo kiểm tra của hệ thống.", "loi")
        else:
            preview = {**values, "nam_tuyen_quan": dot["nam_tuyen_quan"]}
    else:
        signing_day, arrival = None, None
    return page("m03/lenh_trinh_ky.html", d=dot,
                dots=db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall(),
                person=person, candidates=candidates, values=values, lg=preview, ngay_ky=signing_day, tg=arrival,
                fields=DRAFT_FIELDS, required=DRAFT_REQUIRED)
