"""M02 – Quản lý tuyển chọn sức khỏe (bước 2, 3, 9): 02.01 – 02.05. KS03, KS06, KS09, KS11."""
from __future__ import annotations
from datetime import timedelta
import base64
import io
import json
import sqlite3
import uuid
from flask import Blueprint, abort, flash, redirect, request, send_file, url_for
from backend.chungtu import receive
from backend import core, nhapnguon, screening
from backend.kiemsoat import chon_dot, get_db, has, need, page
from backend.printing import MUC_DICH, _cha_me
bp = Blueprint("m02", __name__, url_prefix="/suc-khoe")
SO_NGAY_CONG_KHAI = 20  # khoản 6 Điều 40: công khai kết quả phân loại sức khỏe


def _khong_co_dot():
    flash("Chưa có đợt tuyển quân. Đề nghị quản trị viên thêm đợt trước khi ghi kết quả sức khỏe.", "loi")
    return redirect(url_for("trang_chu"))


def _dots(db):
    return db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()


@bp.route("/0201", methods=["GET", "POST"])
@need("02.01")
def f0201():
    # Đường đính chính và dữ liệu giấy triệu tập từ phiên bản trước.
    if any(request.values.get(key) for key in ("sua", "giay_goc", "truoc_id", "so_van_ban")):
        return receive("0201")
    db = get_db()
    dot = chon_dot(db)
    if not dot:
        return _khong_co_dot()
    if request.method == "POST":
        try:
            excel = request.form.get("cach_nhap") == "excel"
            upload = request.files.get("tep_excel") if excel else None
            if excel and not upload:
                raise ValueError("Chọn tệp tự khai sức khỏe.")
            created = nhapnguon.save_health_reports(db, dot["ma_dot"], upload, request.form.get("ma_cd"), request.form,
                                                    request.files.get("anh_4x6"))
        except (ValueError, sqlite3.IntegrityError) as exc:
            db.rollback()
            flash(str(exc) if isinstance(exc, ValueError) else "Chưa lưu phiếu tự khai. Kiểm tra dữ liệu trước khi gửi lại.", "loi")
        else:
            flash("Đã tiếp nhận tự khai. Bộ phận y tế có thể mở để sơ tuyển." if created else "Dữ liệu đã được tiếp nhận.", "ok")
            return redirect(url_for("m02.f0201", dot=dot["ma_dot"]))
    reports = nhapnguon.self_report_records(db, dot["ma_dot"])
    statuses = screening.screening_status(db, dot["ma_dot"], reports)
    old_papers = db.execute(
        "SELECT v.id,v.so_van_ban,v.ngay_van_ban FROM CHUNGTU v WHERE v.ma_cn='0201' AND v.ma_dot=? "
        "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) ORDER BY v.id DESC",
        (dot["ma_dot"],),
    ).fetchall()
    people = [{**profile, "ma_cd": cid, "fill": nhapnguon.health_prefill(profile, reports.get(cid, {}).get("fields", {}))}
              for cid, profile in nhapnguon.health_profiles(db).items()]
    return page("m02/tu_khai.html", d=dot, dots=_dots(db), reports=reports.values(), statuses=statuses,
                result_labels=screening.RESULT_LABELS, health_groups=nhapnguon.HEALTH_GROUPS,
                health_identity=nhapnguon.HEALTH_IDENTITY, health_pledge=nhapnguon.HEALTH_PLEDGE,
                headings=nhapnguon.HEALTH_COLUMNS, key=uuid.uuid4(), old_papers=old_papers, people=people)


@bp.get("/tu-khai/<int:ident>/<ma_cd>/anh")
def anh_tu_khai(ident, ma_cd):
    if not (has("02.01") or has("02.02")):
        abort(403)
    row = get_db().execute(
        "SELECT json_extract(c.ban_chup,'$.anh_4x6') AS photo FROM CT_CHUNGTU c JOIN CHUNGTU v USING(id) "
        "WHERE c.id=? AND c.ma_cd=? AND v.ma_cn IN (?,'0103')",
        (ident, ma_cd, nhapnguon.HEALTH_SOURCE),
    ).fetchone()
    if not row or not row["photo"]:
        abort(404)
    photo = json.loads(row["photo"])
    response = send_file(io.BytesIO(base64.b64decode(photo["data"])), mimetype=photo["mime"], max_age=0)
    response.cache_control.no_store = True
    return response


@bp.route("/0202", methods=["GET", "POST"])
@need("02.02")
def f0202():
    return receive("0202")


@bp.get("/0202/<int:ident>/trinh-ky")
@need("02.02")
def giay_kham_trinh_ky(ident):
    db = get_db()
    dot = chon_dot(db)
    if not dot:
        abort(404)
    candidate = next((row for row in screening.eligible_for_exam(db, dot["ma_dot"]).values()
                      if row.get("receipt_id") == ident), None)
    if not candidate or not candidate.get("exam_time") or not candidate.get("exam_place"):
        abort(404)
    person = db.execute(
        "SELECT c.*,t.ten_thon FROM CONGDAN c JOIN THON t USING(ma_thon) WHERE ma_cd=?",
        (candidate["ma_cd"],),
    ).fetchone()
    document = {**dict(person), "so_giay": "…………", "nam_tuyen_quan": dot["nam_tuyen_quan"],
                "dia_diem": candidate["exam_place"], "nguoi_ky": ""}
    source = {"co_quan": "Ủy ban nhân dân " + core.TEN_XA, "chuc_danh": "Chủ tịch"}
    return page("in/mb02.html", gt=document, source=source, prepared=True, fields={},
                muc_dich=MUC_DICH["KHAM_SK"], tg=core.parse_datetime(candidate["exam_time"]),
                giay_to=[], ngay_ky=None, **_cha_me(db, person["ma_cd"]))


@bp.route("/0203", methods=["GET", "POST"])
@need("02.03")
def f0203():
    return receive("0203")


@bp.route("/0204", methods=["GET", "POST"])
@need("02.04")
def f0204():
    return receive("0204")


@bp.get("/0204/cong-khai")
@need("02.04")
def f0204_cong_khai():
    db = get_db()
    d = chon_dot(db)
    if d is None:
        return _khong_co_dot()
    return page("m02/cong_khai.html", dots=_dots(db), d=d, ck=cong_khai(db, d),
                so_ngay=SO_NGAY_CONG_KHAI)



def _like(v: str) -> str:
    return v.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _ngay_chot(db, d):
    """Ngày bắt đầu công khai = lần chốt kết quả khám đầu tiên của đợt (nhật ký "Duyệt" PHIEUSUCKHOE).
    Dữ liệu cũ không có nhật ký thì ước tính theo ngày kết luận muộn nhất của phiếu đã chốt.
    Trả về (ngày, có_phải_ước_tính)."""
    r = db.execute("SELECT MIN(tg_thuchien) FROM NHATKY_HOATDONG WHERE hanhdong='Duyệt' "
                   "AND bang_tacdong='PHIEUSUCKHOE' AND noidung LIKE ? ESCAPE '\\'",  # nhật ký có thể bị cắt ở 500 ký tự
                   (f'%"ma_dot": "{_like(d["ma_dot"])}"%',)).fetchone()[0]
    if r is not None:
        return core.parse_date(str(r)[:10]), False
    r = db.execute("SELECT MAX(ngay_ket_luan) FROM PHIEUSUCKHOE WHERE ma_dot=? AND da_chot=1",
                   (d["ma_dot"],)).fetchone()[0]
    return (core.parse_date(str(r)[:10]), True) if r else (None, False)


def cong_khai(db, d) -> dict:
    ds, sai = [], []
    for p in db.execute(
            "SELECT p.ma_cd,p.ma_phieu, p.ma_kiem_tra, p.phan_loai_sk, c.ho_ten, c.ngay_sinh, t.ten_thon FROM PHIEUSUCKHOE p "
            "JOIN CONGDAN c ON c.ma_cd=p.ma_cd JOIN THON t ON t.ma_thon=c.ma_thon WHERE p.ma_dot=? AND p.da_chot=1 "
            "AND p.phan_loai_sk IS NOT NULL ORDER BY t.ma_thon, c.ho_ten", (d["ma_dot"],)):
        (ds if core.psk_dung_ma(db, p) else sai).append(p)
    for row in db.execute("SELECT v.noi_dung,c.ma_cd,c.ban_chup FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) WHERE ma_cn='0204' AND ma_dot=? AND NOT EXISTS(SELECT 1 FROM CHUNGTU n WHERE n.truoc_id=v.id) ORDER BY ngay_van_ban,v.id",(d["ma_dot"],)):
        person = json.loads(row["ban_chup"])
        grade = json.loads(row["noi_dung"]).get("Phân loại theo kết luận","")
        ds = [r for r in ds if r["ma_cd"]!=row["ma_cd"]]
        if grade in ("1","2","3","4","5","6"):
            ds.append({k:person[k] for k in ("ma_cd","ho_ten","ngay_sinh","ten_thon")} | {"phan_loai_sk":int(grade)})
    tu, uoc_tinh = _ngay_chot(db, d)
    den = tu + timedelta(days=SO_NGAY_CONG_KHAI - 1) if tu else None   # đủ 20 ngày tính cả ngày đầu và cuối
    con = (den - core.today()).days + 1 if den else None                # số ngày niêm yết còn lại, kể cả hôm nay
    return {"ds": ds, "sai_ma": [p["ma_phieu"] for p in sai], "sai_ten": [p["ho_ten"] for p in sai], "tu": tu, "den": den, "uoc_tinh": uoc_tinh,
            "con_ngay": con, "dat": sum(1 for p in ds if p["phan_loai_sk"] <= core.PHAN_LOAI_DAT_TOI_DA)}


@bp.route("/0205", methods=["GET", "POST"])
@need("02.05")
def f0205():
    return receive("0205")
