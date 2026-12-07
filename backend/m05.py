"""M05 – Báo cáo (số liệu cho bước 10): 03.05.01 MB08, 04.05.02 MB10. KS04, KS08, KS12."""
from __future__ import annotations

from calendar import monthrange
from datetime import date
import json

from flask import Blueprint, flash, redirect, request, url_for

from backend import core
from backend.kiemsoat import chon_dot, form_str, get_db, log, need, page

bp = Blueprint("m05", __name__, url_prefix="/bao-cao")

TEN_XA = core.TEN_XA
QUY_THANG_CUOI = {1: 3, 2: 6, 3: 9, 4: 12}
NGAY_CUOI_THANG = {3: 31, 6: 30, 9: 30, 12: 31}


# ---------------------------------------------------------------- 05.01 MB08
@bp.route("/0501", methods=["GET", "POST"])
@need("03.05.01")
def f0501():
    """MB08: chỉ gồm kết quả đủ điều kiện Hội đồng đã thông qua, đúng mã kiểm tra (KS08, KS12)."""
    db = get_db()
    d = chon_dot(db)
    if d is None:
        flash("Chưa có đợt tuyển quân.", "loi")
        return redirect(url_for("trang_chu"))
    bc = bao_cao_mb08(db, d)
    da_xuat = False
    if request.method == "POST":
        log("Xuất báo cáo", "XETDUYET", {"mau": "MB08", "ma_dot": d["ma_dot"], "so_cong_dan": len(bc["ds"]),
                                         "sai_ma": bc["sai_ma"], "so_bc": form_str("so_bc")[:20]})
        db.commit()
        da_xuat = True
    return page("m05/f0501.html", dots=_dots(db), d=d, bc=bc, da_xuat=da_xuat, so_bc=form_str("so_bc")[:20],
                ten_xa=TEN_XA)


def _dots(db):
    return db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()


def bao_cao_mb08(db, d) -> dict:
    results, sai = {}, []
    for x in db.execute(
            "SELECT x.*, c.ho_ten, c.ngay_sinh, c.trinh_do_vh, t.ten_thon,c.ma_thon,p.phan_loai_sk,p.ma_phieu, "
            "p.ma_kiem_tra psk_ma, "
            "EXISTS (SELECT 1 FROM DONTINHNGUYEN n WHERE n.ma_cd=x.ma_cd AND n.ma_dot=x.ma_dot) tinh_nguyen "
            "FROM XETDUYET x JOIN CONGDAN c ON c.ma_cd=x.ma_cd JOIN THON t ON t.ma_thon=c.ma_thon "
            "LEFT JOIN PHIEUSUCKHOE p ON p.ma_cd=x.ma_cd AND p.ma_dot=x.ma_dot WHERE x.ma_dot=? AND x.du_dieu_kien IS NOT NULL "
            "AND x.tt_xet_duyet IN ('HD_THONG_QUA','TINH_PD') ORDER BY p.phan_loai_sk, c.ho_ten", (d["ma_dot"],)):
        if _dung_ma(db, x):
            results[x["ma_cd"]] = dict(x)
        elif x["du_dieu_kien"]:
            sai.append(x)
    da_kham = db.execute("SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_dot=? AND phan_loai_sk IS NOT NULL",
                         (d["ma_dot"],)).fetchone()[0]
    for row in db.execute(
        "SELECT v.id,v.so_van_ban,v.ngay_van_ban,v.noi_dung,c.ma_cd,c.ban_chup,p.ma_thon "
        "FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) JOIN CONGDAN p USING(ma_cd) "
        "WHERE v.ma_cn='0305' AND v.ma_dot=? AND NOT EXISTS (SELECT 1 FROM CHUNGTU n WHERE n.truoc_id=v.id) "
        "ORDER BY v.ngay_van_ban,v.id", (d["ma_dot"],),
    ):
        verdict = json.loads(row["noi_dung"]).get("Kết quả đã xác nhận")
        if verdict in ("Đủ điều kiện", "Không đủ điều kiện"):
            results[row["ma_cd"]] = {**json.loads(row["ban_chup"]), "ma_thon": row["ma_thon"],
                                     "ngay_xet": row["ngay_van_ban"], "du_dieu_kien": verdict == "Đủ điều kiện",
                                     "so_bien_ban": row["so_van_ban"], "receipt_id": row["id"],
                                     "phan_loai_sk": "", "dien_goi": "", "tinh_nguyen": False}
    health = {}
    volunteers = set()
    for r in db.execute("SELECT v.ma_cn,v.noi_dung,c.ma_cd FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) WHERE v.ma_dot=? AND v.ma_cn IN ('0204','0301') AND NOT EXISTS(SELECT 1 FROM CHUNGTU n WHERE n.truoc_id=v.id) ORDER BY ngay_van_ban,v.id",(d["ma_dot"],)):
        data = json.loads(r["noi_dung"])
        if r["ma_cn"]=="0204":
            health[r["ma_cd"]] = data["Phân loại theo kết luận"]
        elif data["Mẫu đơn"]=="MB06":
            volunteers.add(r["ma_cd"])
    da_kham += len(set(health)-{r[0] for r in db.execute("SELECT ma_cd FROM PHIEUSUCKHOE WHERE ma_dot=? AND phan_loai_sk IS NOT NULL",(d["ma_dot"],))})
    ds = [{**x,"phan_loai_sk":health.get(x["ma_cd"],x["phan_loai_sk"]),"tinh_nguyen":x["tinh_nguyen"] or x["ma_cd"] in volunteers}
          for x in results.values() if x["du_dieu_kien"]]
    return {"ds": ds, "sai_ma": [x["ma_xd"] for x in sai], "sai_ten": [x["ho_ten"] for x in sai], "da_kham": da_kham,
            "tinh_nguyen": sum(1 for x in ds if x["tinh_nguyen"]), "ket_qua": list(results.values())}


def _dung_ma(db, x) -> bool:
    """KS08, KS12: cả kết quả xét duyệt lẫn kết quả khám (phân loại sức khỏe in ra) phải đúng mã kiểm tra."""
    if not core.xd_dung_ma(db, x):
        return False
    return not x["du_dieu_kien"] or (x["ma_phieu"] is not None
            and core.psk_dung_ma(db, {"ma_phieu": x["ma_phieu"], "ma_kiem_tra": x["psk_ma"]}))


def review_list(db, dot):
    results = bao_cao_mb08(db, dot)["ket_qua"]
    filters = {key: request.args.get(key, "").strip() for key in ("thon", "ket_qua", "tu_ngay", "den_ngay")}
    start = core.parse_date(filters["tu_ngay"])
    end = core.parse_date(filters["den_ngay"])
    invalid = (bool(filters["tu_ngay"] and not start or filters["den_ngay"] and not end)
               or bool(start and end and start > end))
    filtered = []
    if not invalid:
        for row in results:
            day = core.parse_date(row["ngay_xet"])
            if filters["thon"] and row["ma_thon"] != filters["thon"]:
                continue
            if filters["ket_qua"] in ("0", "1") and int(row["du_dieu_kien"]) != int(filters["ket_qua"]):
                continue
            if (start and (not day or day < start)) or (end and (not day or day > end)):
                continue
            filtered.append(row)
    filtered.sort(key=lambda row: (row["ngay_xet"] or "", row["ma_cd"]), reverse=True)
    waiting = db.execute(
        "SELECT p.ma_cd,p.ho_ten,t.ten_thon FROM CONGDAN p JOIN THON t USING(ma_thon) WHERE p.ma_cd IN ("
        "SELECT ma_cd FROM PHIEUSUCKHOE WHERE ma_dot=? AND da_chot=1 AND phan_loai_sk IS NOT NULL "
        "UNION SELECT c.ma_cd FROM CT_CHUNGTU c JOIN CHUNGTU v USING(id) WHERE v.ma_dot=? AND v.ma_cn='0204' "
        "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newest WHERE newest.truoc_id=v.id)) ORDER BY p.ho_ten",
        (dot["ma_dot"], dot["ma_dot"]),
    ).fetchall()
    completed = {row["ma_cd"] for row in results}
    return dict(rows=filtered, filters=filters, invalid=invalid,
                waiting=[row for row in waiting if row["ma_cd"] not in completed],
                villages=db.execute("SELECT * FROM THON ORDER BY ten_thon").fetchall(),
                total=len(results), eligible=sum(bool(row["du_dieu_kien"]) for row in results))


# ---------------------------------------------------------------- 05.02 MB10
@bp.route("/0502", methods=["GET", "POST"])
@need("04.05.02")
def f0502():
    """MB10: trạng thái phục vụ được xác nhận đến thời điểm cuối kỳ."""
    db = get_db()
    ky = _ky_bao_cao()
    ky_hop_le = ky is not None
    if not ky_hop_le:
        flash("Kỳ báo cáo không hợp lệ (quý 1 – 4, năm 2000 – 2100).", "loi")
        ky = _ky_bao_cao(mac_dinh=True)
    bc = bao_cao_mb10(db, ky["cuoi_ky"],ky["tu_nam"],ky["den_nam"])
    da_xuat = False
    if request.method == "POST" and ky_hop_le:
        log("Xuất báo cáo", "LENHGOI,CONGDAN", {"mau": "MB10", "cuoi_ky": ky["cuoi_ky"].isoformat(),
                                                "so_cong_dan": len(bc["ds"]), "so_bc": form_str("so_bc")[:20]})
        db.commit()
        da_xuat = True
    return page("m05/f0502.html", ky=ky, ky_hop_le=ky_hop_le, bc=bc, da_xuat=da_xuat, so_bc=form_str("so_bc")[:20], ten_xa=TEN_XA)


def _ky_bao_cao(mac_dinh: bool = False) -> dict | None:
    hom_nay = core.today()
    loai = "nam" if mac_dinh else (request.values.get("loai") or "nam")
    try:
        nam = hom_nay.year if mac_dinh else int(request.values.get("nam") or hom_nay.year)
        tu_nam = None if mac_dinh or not request.values.get("tu_nam") else int(request.values["tu_nam"])
        den_nam = None if mac_dinh or not request.values.get("den_nam") else int(request.values["den_nam"])
        quy = 0 if loai == "nam" else int(request.values.get("quy") or (hom_nay.month - 1) // 3 + 1)
    except ValueError:
        return None
    if loai not in ("nam", "quy") or not 2000 <= nam <= 2100 or (loai == "quy" and quy not in QUY_THANG_CUOI):
        return None
    if any(y is not None and not 1900<=y<=2100 for y in (tu_nam,den_nam)) or (tu_nam and den_nam and tu_nam>den_nam):
        return None
    thang = 12 if loai == "nam" else QUY_THANG_CUOI[quy]
    return {"tu_nam":tu_nam,"den_nam":den_nam,"loai": loai, "nam": nam, "quy": quy, "cuoi_ky": date(nam, thang, NGAY_CUOI_THANG[thang])}


def bao_cao_mb10(db, cuoi_ky: date, tu_nam=None, den_nam=None, ma_cd=None) -> dict:
    """Tính theo lệnh gọi đã giao nhận (LENHGOI.kq_giao_nhan = DA_GIAO) và ngày giao nhận, không theo tình trạng
    hiện tại của công dân, để báo cáo kỳ cũ in lại vẫn cho cùng kết quả. Lệnh bị trả về (TRA_VE) không tính."""
    events = []
    thieu_ngay = []
    params = (ma_cd,) if ma_cd else ()
    for row in db.execute(
        "SELECT c.ma_cd,c.ho_ten,c.ngay_sinh,t.ten_thon,l.so_lenh,l.ngay_giao_nhan,"
        "COALESCE(l.don_vi_nhan,c.don_vi_nhap_ngu) don_vi_nhap_ngu FROM LENHGOI l "
        "JOIN CONGDAN c USING(ma_cd) JOIN THON t USING(ma_thon) WHERE l.kq_giao_nhan='DA_GIAO'" +
        (" AND c.ma_cd=?" if ma_cd else ""), params):
        when = core.parse_date(row["ngay_giao_nhan"])
        if when is None:
            thieu_ngay.append(row["so_lenh"])
        elif when <= cuoi_ky:
            events.append((when,0,dict(row),"Đã giao nhận",row["don_vi_nhap_ngu"],None))
    for row in db.execute(
        "SELECT v.id,v.noi_dung,c.ban_chup FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) "
        "WHERE v.ma_cn='0403' AND NOT EXISTS(SELECT 1 FROM CHUNGTU next WHERE next.truoc_id=v.id)" +
        (" AND c.ma_cd=?" if ma_cd else ""), params):
        data = json.loads(row["noi_dung"])
        when = date.fromisoformat(data["Ngày sự kiện"])
        if when <= cuoi_ky:
            events.append((when,row["id"],json.loads(row["ban_chup"]),data["Tình trạng xác nhận"],data["Đơn vị nhận"],data.get("Dự kiến xuất ngũ theo văn bản")))
    serving, completed = {}, {}
    for when, _, person, state, unit, forecast in sorted(events,key=lambda item:(item[0],item[1])):
        cid = person["ma_cd"]
        if state == "Đã thông báo":
            continue
        if state in ("Xuất ngũ","Trả về"):
            before = serving.pop(cid, None)
            if before:
                completed[cid] = {**before, "trang_thai": state, "ngay_ket_thuc": when}
            continue
        before = serving.get(cid,{})
        start = when if state=="Đã giao nhận" else before.get("ngay_nhap_ngu")
        serving[cid] = {**person,"ngay_nhap_ngu":start,"nam_nhap_ngu":start.year if start else "Chưa rõ",
                        "don_vi_nhap_ngu":unit or before.get("don_vi_nhap_ngu"),"trang_thai":state,"du_kien":forecast or before.get("du_kien")}
    follow_up = (serving.get(ma_cd) or completed.get(ma_cd)) if ma_cd else None
    if follow_up and not follow_up["du_kien"] and follow_up["ngay_nhap_ngu"] and not follow_up.get("ngay_ket_thuc"):
        start = follow_up["ngay_nhap_ngu"]
        year = start.year + 2
        follow_up["moc_tham_chieu"] = date(year, start.month, min(start.day, monthrange(year, start.month)[1]))
    if tu_nam or den_nam:
        serving = {cid:r for cid,r in serving.items() if isinstance(r["nam_nhap_ngu"],int) and (tu_nam or 1900)<=r["nam_nhap_ngu"]<=(den_nam or 2100)}
    totals = {}
    for person in serving.values():
        year = person["nam_nhap_ngu"]
        totals[year] = totals.get(year,0)+1
    return {"ds":list(serving.values()),"tong_hop":[{"nam":y,"so":n,"du_kien":sorted({r["du_kien"] for r in serving.values() if r["nam_nhap_ngu"]==y and r["du_kien"]})} for y,n in sorted(totals.items(),key=lambda item:str(item[0]))],
            "thieu_ngay":thieu_ngay, "theo_doi":follow_up}
