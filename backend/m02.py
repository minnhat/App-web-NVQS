"""M02 – Quản lý tuyển chọn sức khỏe (bước 2, 3, 9): 02.01 – 02.05. KS03, KS06, KS09, KS11."""
from __future__ import annotations
from datetime import timedelta
import json
from flask import Blueprint, flash, redirect, url_for
from backend.chungtu import receive
from backend import core
from backend.kiemsoat import chon_dot, get_db, need, page
bp = Blueprint("m02", __name__, url_prefix="/suc-khoe")
SO_NGAY_CONG_KHAI = 20  # khoản 6 Điều 40: công khai kết quả phân loại sức khỏe


def _khong_co_dot():
    flash("Chưa có đợt tuyển quân (K01). Quản trị thêm đợt trước khi thực hiện bước 2, 3.", "loi")
    return redirect(url_for("trang_chu"))


def _dots(db):
    return db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()


@bp.route("/0201", methods=["GET", "POST"])
@need("02.01")
def f0201():
    return receive("0201")


@bp.route("/0202", methods=["GET", "POST"])
@need("02.02")
def f0202():
    return receive("0202")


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
