"""M07 – ISR (chương 6): 07.01 I đối chiếu nguồn dân cư, 07.02 I phân tích nguồn theo thôn,
07.03 S giám sát, cảnh báo (7 quy tắc Bảng 6.3), 07.04 R xác minh tại địa bàn. Bảng B21 – B23."""
from __future__ import annotations

import csv
import io
import math
import unicodedata
from datetime import date, datetime, timedelta

from flask import Blueprint, flash, g, redirect, request, url_for

from backend import core
from backend import rights
from backend.kiemsoat import chon_dot, form_int, form_str, get_db, log, need, page

bp = Blueprint("m07", __name__, url_prefix="/isr")

TEP_MAC_DINH = core.ROOT / "data" / "demo" / "dan_cu_gia_lap.csv"
COT_CSV = ("so_cccd", "ho_ten", "ngay_sinh", "ma_thon")
TOI_DA_DONG = 5000
TOI_DA_LOI_HIEN = 20
TY_LE_DU_PHONG = 0.2          # CHI_TIEU: chỉ tiêu + 20% dự phòng (giả định, Bảng 6.3)
SO_NAM_DU_BAO = 3
THANG_HET_DANG_KY = 4         # CHUA_DK: đã qua tháng 4 (Điều 16)
DO_DAI = {"noi_dung_xm": 300, "nguoi_thuc_hien": 60, "ket_qua_xm": 300}
QUY_TAC = {
    "CHUA_DK": "Đủ 17 tuổi trong năm nhưng chưa đăng ký NVQS lần đầu, đã qua tháng 4 (Điều 16) – bước 1",
    "HET_TH": "Tạm hoãn theo quyết định của đợt trước, cần xét lại cho đợt hiện tại (Điều 41) – bước 5",
    "TAM_VANG": "Đang tạm vắng trong thời gian sơ tuyển, khám, gọi nhập ngũ (Điều 17) – bước 1, 7",
    "VANG_TT": "Không có mặt theo giấy triệu tập, lệnh gọi – bước 2, 3, 8",
    "CHUA_CT": "Đã có kết quả khám nhưng chưa có kết quả xác minh chính trị – bước 4",
    "CHI_TIEU": "Số công dân đạt sức khỏe thấp hơn chỉ tiêu cộng 20% dự phòng (giả định) – bước 6",
    "TRA_VE": "Công dân bị trả về sau phúc tra chưa được bù đổi – bước 9",
}


def _dots(db):
    return db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall()


def _dot_hoac_ve(db):
    d = chon_dot(db)
    if d is None:
        flash("Chưa có đợt tuyển quân (K01).", "loi")
    return d


def _chuan_ten(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", s or "").split()).casefold()


# ================================================================ 07.01 I – đối chiếu
@bp.route("/0701", methods=["GET", "POST"])
@need("07.01")
def f0701():
    """Đối chiếu danh sách dân cư (CSV) với hồ sơ theo số CCCD: KHOP, MOI (chưa có hồ sơ), LECH."""
    db = get_db()
    if request.method == "POST":
        tep = request.files.get("tep")
        if tep and tep.filename:
            if not tep.filename.lower().endswith(".csv"):
                flash("Chỉ nhận tệp .csv.", "loi")
                return redirect(url_for("m07.f0701"))
            raw, ten_tep = tep.read(), tep.filename[:100]
        else:
            try:
                raw, ten_tep = TEP_MAC_DINH.read_bytes(), TEP_MAC_DINH.name
            except OSError:
                flash("Không đọc được tệp dân cư giả lập mặc định; hãy chạy seed.py hoặc chọn tệp.", "loi")
                return redirect(url_for("m07.f0701"))
        i_doichieu(db, raw, ten_tep)
        return redirect(url_for("m07.f0701"))
    lan = db.execute("SELECT MAX(dot_nhap) FROM DOICHIEU").fetchone()[0]
    rows = db.execute(
        "SELECT dc.*, t.ten_thon, c.ho_ten ho_ten_hs, c.ngay_sinh ngay_sinh_hs FROM DOICHIEU dc "
        "LEFT JOIN THON t ON t.ma_thon=dc.ma_thon LEFT JOIN CONGDAN c ON c.ma_cd=dc.ma_cd WHERE dc.dot_nhap=? "
        "ORDER BY CASE dc.ket_qua WHEN 'MOI' THEN 0 WHEN 'LECH' THEN 1 ELSE 2 END, dc.ma_dc", (lan,)).fetchall()
    lan_luc = datetime.strptime(lan, "%Y%m%d%H%M%S").strftime("%H:%M ngày %d/%m/%Y") if lan else ""
    return page("m07/f0701.html", lan=lan, lan_luc=lan_luc, rows=rows)


def doc_csv(db, raw: bytes) -> tuple[list[dict], list[str]]:
    """Đọc, kiểm tra tệp nguồn; dòng sai bị bỏ và báo số dòng (không trust dữ liệu ngoài)."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [], ["Tệp phải mã hóa UTF-8."]
    reader = csv.DictReader(io.StringIO(text))
    cot = [c.strip() for c in (reader.fieldnames or [])]
    if not set(COT_CSV) <= set(cot):
        return [], [f"Tệp phải có dòng tiêu đề gồm các cột: {', '.join(COT_CSV)}."]
    reader.fieldnames = cot
    thon = {r[0] for r in db.execute("SELECT ma_thon FROM THON")}
    rows, loi, da_gap = [], [], set()
    try:
        for so_dong, r in enumerate(reader, start=2):
            if len(rows) + len(loi) >= TOI_DA_DONG:
                loi.append(f"Tệp quá {TOI_DA_DONG} dòng; phần sau dòng {so_dong - 1} không được đối chiếu.")
                break
            row, sai = _kiem_dong(r, thon, da_gap)
            if sai:
                loi.append(f"Dòng {so_dong}: {sai}")
            else:
                da_gap.add(row["so_cccd"])
                rows.append(row)
    except csv.Error as e:
        loi.append(f"Tệp CSV sai định dạng: {e}")
    return rows, loi


def _kiem_dong(r: dict, thon: set, da_gap: set) -> tuple[dict, str]:
    cccd = (r.get("so_cccd") or "").strip()
    ho_ten = unicodedata.normalize("NFC", " ".join((r.get("ho_ten") or "").split()))
    ns = core.parse_date((r.get("ngay_sinh") or "").strip())
    ma_thon = (r.get("ma_thon") or "").strip() or None
    if not core.CCCD_RE.fullmatch(cccd):
        return {}, "số CCCD phải gồm 12 chữ số."
    if cccd in da_gap:
        return {}, f"số CCCD {cccd} lặp lại trong tệp."
    if not ho_ten or len(ho_ten) > 60:
        return {}, "họ tên trống hoặc quá 60 ký tự."
    if ns is None or ns > core.today():
        return {}, "ngày sinh không hợp lệ (YYYY-MM-DD, không sau hôm nay)."
    if ma_thon is not None and ma_thon not in thon:
        return {}, f"mã thôn {ma_thon[:10]} không có trong danh mục."
    return {"so_cccd": cccd, "ho_ten": ho_ten, "ngay_sinh": ns, "ma_thon": ma_thon}, ""


def _ma_lan_nhap(db) -> str:
    t = core.now()
    while True:
        ma = t.strftime("%Y%m%d%H%M%S")
        if not db.execute("SELECT 1 FROM DOICHIEU WHERE dot_nhap=?", (ma,)).fetchone():
            return ma
        t += timedelta(seconds=1)


def i_doichieu(db, raw: bytes, ten_tep: str) -> dict | None:
    rows, loi = doc_csv(db, raw)
    for m in loi[:TOI_DA_LOI_HIEN]:
        flash(m, "loi")
    if not rows:
        flash("Không có dòng hợp lệ để đối chiếu.", "loi")
        return None
    lan, dem = _ma_lan_nhap(db), {"KHOP": 0, "MOI": 0, "LECH": 0}
    for r in rows:
        cd = db.execute("SELECT ma_cd, ho_ten, ngay_sinh FROM CONGDAN WHERE so_cccd=?", (r["so_cccd"],)).fetchone()
        if cd is None:
            kq = "MOI"
        elif _chuan_ten(cd["ho_ten"]) == _chuan_ten(r["ho_ten"]) and core.parse_date(cd["ngay_sinh"]) == r["ngay_sinh"]:
            kq = "KHOP"
        else:
            kq = "LECH"
        dem[kq] += 1
        db.execute("INSERT INTO DOICHIEU (dot_nhap, so_cccd, ho_ten, ngay_sinh, ma_thon, ma_cd, ket_qua, ma_nd) "
                   "VALUES (?,?,?,?,?,?,?,?)", (lan, r["so_cccd"], r["ho_ten"], r["ngay_sinh"].isoformat(),
                                                r["ma_thon"], cd["ma_cd"] if cd else None, kq, _nd()))
    log("Thêm", "DOICHIEU", {"dot_nhap": lan, "tep": ten_tep, "so_dong": len(rows), "dong_loi": len(loi), **dem})
    db.commit()
    flash(f"Đối chiếu xong: khớp {dem['KHOP']}, chưa có trong hồ sơ {dem['MOI']}, lệch thông tin {dem['LECH']}"
          + (f"; bỏ {len(loi)} dòng lỗi" if loi else "") + ".", "ok")
    return dem


def _nd() -> str:
    return g.user["ma_nd"]


# ================================================================ 07.02 I – phân tích
@bp.route("/0702")
@need("07.02")
def f0702():
    """Phân tích nguồn theo thôn: nguồn, tạm hoãn, tỷ lệ đạt các đợt trước, dự kiến đạt, đến tuổi 17."""
    db = get_db()
    d = _dot_hoac_ve(db)
    if d is None:
        return redirect(url_for("trang_chu"))
    return page("m07/f0702.html", dots=_dots(db), d=d, pt=i_phantich(db, d))


def i_phantich(db, d) -> dict:
    nam = d["nam_tuyen_quan"]
    ngay_tinh = core.parse_date(d["ngay_giao_quan"]) or date(nam, 1, 1)
    cds = db.execute("SELECT ma_cd, ngay_sinh, trinh_do_vh, ma_thon, tinh_trang FROM CONGDAN "
                     "WHERE gioi_tinh='Nam' AND tinh_trang <> 'RA_KHOI_DS'").fetchall()
    kham = db.execute(
        "SELECT c.ma_thon, p.phan_loai_sk FROM PHIEUSUCKHOE p JOIN CONGDAN c ON c.ma_cd=p.ma_cd "
        "JOIN DOTTUYENQUAN t ON t.ma_dot=p.ma_dot WHERE p.da_chot=1 AND p.phan_loai_sk IS NOT NULL "
        "AND t.nam_tuyen_quan < ?", (nam,)).fetchall()
    moi = db.execute(
        "SELECT dc.ma_thon, dc.ngay_sinh, dc.so_cccd FROM DOICHIEU dc WHERE dc.dot_nhap=(SELECT MAX(dot_nhap) FROM DOICHIEU) "
        "AND dc.ket_qua='MOI' AND NOT EXISTS (SELECT 1 FROM CONGDAN c WHERE c.so_cccd=dc.so_cccd)").fetchall()
    nam_du_bao = list(range(nam, nam + SO_NAM_DU_BAO))
    ty_le_xa = _ty_le(kham)
    dong = []
    for t in db.execute("SELECT ma_thon, ten_thon FROM THON ORDER BY ma_thon"):
        cua_thon = [c for c in cds if c["ma_thon"] == t["ma_thon"]]
        nguon = sum(1 for c in cua_thon if c["tinh_trang"] == "DA_DK"
                    and core.trong_do_tuoi_goi(c["ngay_sinh"], c["trinh_do_vh"], ngay_tinh))
        kham_thon = [k for k in kham if k["ma_thon"] == t["ma_thon"]]
        ty_le = _ty_le(kham_thon) if kham_thon else ty_le_xa
        nam_sinh = [core.parse_date(c["ngay_sinh"]).year for c in cua_thon] + \
                   [core.parse_date(m["ngay_sinh"]).year for m in moi
                    if m["ma_thon"] == t["ma_thon"] and core.cccd_la_nam(m["so_cccd"])]
        dong.append({"ten_thon": t["ten_thon"], "nguon": nguon,
                     "tam_hoan": sum(1 for c in cua_thon if c["tinh_trang"] == "TAM_HOAN"),
                     "so_kham": len(kham_thon), "ty_le": ty_le, "ty_le_xa": not kham_thon,
                     "du_kien": round(nguon * ty_le) if ty_le is not None else None,
                     "den_tuoi": [sum(1 for y in nam_sinh if y == n - core.TUOI_DANG_KY) for n in nam_du_bao]})
    tong = sum(x["du_kien"] or 0 for x in dong)
    return {"dong": dong, "nam_du_bao": nam_du_bao, "tong": tong, "ngay_tinh": ngay_tinh,
            "thieu": max((d["chi_tieu"] or 0) - tong, 0)}


def _ty_le(kham) -> float | None:
    if not kham:
        return None
    return sum(1 for k in kham if k["phan_loai_sk"] <= core.PHAN_LOAI_DAT_TOI_DA) / len(kham)


# ================================================================ 07.03 S – giám sát
@bp.route("/0703", methods=["GET", "POST"])
@need("07.03")
def f0703():
    """Quét 7 quy tắc (Bảng 6.3), ghi CANHBAO; đóng cảnh báo đã xử lý."""
    db = get_db()
    d = core.dot_hien_tai(db)
    if d is None:
        flash("Chưa có đợt tuyển quân (K01).", "loi")
        return redirect(url_for("trang_chu"))
    if request.method == "POST":
        if form_str("hanh_dong") == "quet":
            moi = quet(db, _nd())
            db.commit()
            flash(f"Đã quét các quy tắc giám sát: {sum(moi.values())} cảnh báo mới.", "ok")
        elif form_str("hanh_dong") == "dong":
            _dong_canh_bao(db, form_int("ma_cb"))
        return redirect(url_for("m07.f0703"))
    rows = db.execute(
        "SELECT b.*, c.ho_ten, (SELECT ten_nd FROM NGUOIDUNG n WHERE n.ma_nd=b.ma_nd_xl) ten_nd_xl, EXISTS (SELECT 1 FROM XACMINH x WHERE x.ma_cb=b.ma_cb AND x.trang_thai='GIAO') "
        "dang_xm FROM CANHBAO b LEFT JOIN CONGDAN c ON c.ma_cd=b.ma_cd "
        "ORDER BY b.trang_thai='DA_XL', b.loai_cb, b.ma_cb LIMIT 500").fetchall()
    return page("m07/f0703.html", d=d, buoc_9=core.dot_buoc_9(db), rows=rows, quy_tac=QUY_TAC)


def _dong_canh_bao(db, ma_cb: int | None):
    b = db.execute("SELECT * FROM CANHBAO WHERE ma_cb=?", (ma_cb,)).fetchone() if ma_cb else None
    if b is None or b["trang_thai"] != "MO":
        flash("Cảnh báo không tồn tại hoặc đã xử lý.", "loi")
        return
    if db.execute("SELECT 1 FROM XACMINH WHERE ma_cb=? AND trang_thai='GIAO'", (ma_cb,)).fetchone():
        flash("Cảnh báo đang được xác minh; ghi kết quả xác minh ở 07.04, cảnh báo sẽ tự đóng.", "loi")
        return
    db.execute("UPDATE CANHBAO SET trang_thai='DA_XL', ma_nd_xl=?, ngay_xl=? WHERE ma_cb=?",
               (_nd(), core.today().isoformat(), ma_cb))
    log("Sửa", "CANHBAO", {"ma_cb": ma_cb, "loai_cb": b["loai_cb"], "trang_thai": {"truoc": "MO", "sau": "DA_XL"}})
    db.commit()
    flash("Đã đóng cảnh báo.", "ok")


def _khoa_ghi(db):
    """Giữ khóa ghi SQLite từ lúc đọc cảnh báo đang mở đến lúc ghi, tránh hai lần quét đồng thời sinh trùng."""
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")


def quet(db, ma_nd: str, tu_dong: bool = False) -> dict[str, int]:
    """Chạy 7 quy tắc cho đợt đang thực hiện (TRA_VE: đợt đang ở bước 9); không sinh trùng khi cảnh báo
    cùng loại, cùng công dân còn mở (chỉ mục ux_cb_mo). Cảnh báo đã đóng mà điều kiện còn thì lần quét sau
    sinh lại – đóng cảnh báo khi dữ liệu đã được xử lý. Ghi nhật ký."""
    d = core.dot_hien_tai(db)
    if d is None:
        return {}
    _khoa_ghi(db)
    dang_mo = {(r["loai_cb"], r["ma_cd"]) for r in db.execute("SELECT loai_cb, ma_cd FROM CANHBAO "
                                                              "WHERE trang_thai='MO'")}
    hom_nay, moi = core.today().isoformat(), {}
    for loai, ham in QUY_TAC_HAM.items():
        moi[loai] = 0
        for ma_cd, noi_dung in ham(db, d):
            if (loai, ma_cd) in dang_mo:
                continue
            dang_mo.add((loai, ma_cd))
            cur = db.execute("INSERT OR IGNORE INTO CANHBAO (ma_cd, loai_cb, noi_dung, ngay_phat_sinh, trang_thai) "
                             "VALUES (?,?,?,?, 'MO')", (ma_cd, loai, noi_dung[:300], hom_nay))
            moi[loai] += cur.rowcount
    log("Kiểm tra", "CANHBAO", {"ma_dot": d["ma_dot"], "tu_dong": tu_dong, "moi": moi}, ma_nd=ma_nd)
    return moi


def quet_khi_dang_nhap(db, ma_nd: str, ma_nhom: str):
    """Tần suất S (Bảng 6.1): quét khi đăng nhập, mỗi ngày một lần, cho nhóm có quyền 07.03."""
    if not db.execute("SELECT 1 FROM PHANQUYEN WHERE ma_nhom=? AND ma_quyen=?",
                      (ma_nhom, rights.ma_quyen("07.03"))).fetchone():
        return
    _khoa_ghi(db)
    if db.execute("SELECT 1 FROM NHATKY_HOATDONG WHERE hanhdong='Kiểm tra' AND bang_tacdong='CANHBAO' "
                  "AND tg_thuchien >= ?", (core.today().isoformat(),)).fetchone():
        db.rollback()
        return
    quet(db, ma_nd, tu_dong=True)
    db.commit()


# ---------------------------------------------------------------- 7 quy tắc (Bảng 6.3)
def _cuoi_dot(d) -> date:
    return core.parse_date(d["ngay_giao_quan"]) or date(d["nam_tuyen_quan"], 12, 31)


def _r_chua_dk(db, d):
    hn = core.today()
    if hn.month <= THANG_HET_DANG_KY:
        return []
    rows = db.execute("SELECT c.* FROM CONGDAN c WHERE c.tinh_trang='TRONG_DIEN' AND c.gioi_tinh='Nam' "
                      "AND NOT EXISTS (SELECT 1 FROM LYLICH l WHERE l.ma_cd=c.ma_cd) ORDER BY c.ma_cd").fetchall()
    return [(r["ma_cd"], f"{r['ho_ten']} (sinh {core.parse_date(r['ngay_sinh']):%d/%m/%Y}): đủ 17 tuổi, "
                         f"chưa đăng ký NVQS lần đầu sau tháng 4/{hn.year}")
            for r in rows if core.trong_do_tuoi_dang_ky(r["ngay_sinh"], r["trinh_do_vh"], hn.year)]


def _r_het_th(db, d):
    rows = db.execute(
        "SELECT c.ma_cd, c.ho_ten, MAX(t.nam_tuyen_quan) nam FROM CONGDAN c JOIN XETDUYET x ON x.ma_cd=c.ma_cd "
        "AND x.de_nghi_hd='TAM_HOAN' AND x.tt_tam_hoan='TINH_QD' JOIN DOTTUYENQUAN t ON t.ma_dot=x.ma_dot "
        "WHERE c.tinh_trang='TAM_HOAN' AND NOT EXISTS (SELECT 1 FROM XETDUYET y WHERE y.ma_cd=c.ma_cd "
        "AND y.ma_dot=? AND y.de_nghi_hd='TAM_HOAN' AND y.tt_tam_hoan='TINH_QD') "
        "GROUP BY c.ma_cd, c.ho_ten HAVING MAX(t.nam_tuyen_quan) < ? ORDER BY c.ma_cd",
        (d["ma_dot"], d["nam_tuyen_quan"])).fetchall()
    return [(r["ma_cd"], f"{r['ho_ten']}: tạm hoãn theo quyết định đợt {r['nam']}, cần xét lại cho đợt "
                         f"{d['nam_tuyen_quan']}") for r in rows]


def _r_tam_vang(db, d):
    rows = db.execute(
        "SELECT c.ma_cd, c.ho_ten, b.ngay_bd, b.noi_di_den FROM BIENDONG b JOIN CONGDAN c ON c.ma_cd=b.ma_cd "
        "WHERE b.loai_bd='TAM_VANG' AND c.tinh_trang NOT IN ('RA_KHOI_DS','DA_NHAP_NGU') "
        "AND b.ma_bd=(SELECT MAX(z.ma_bd) FROM BIENDONG z WHERE z.ma_cd=b.ma_cd) AND b.ngay_bd BETWEEN ? AND ? "
        "ORDER BY c.ma_cd", (core.dau_dot(d).isoformat(), _cuoi_dot(d).isoformat())).fetchall()
    return [(r["ma_cd"], f"{r['ho_ten']}: tạm vắng từ {core.parse_date(r['ngay_bd']):%d/%m/%Y}"
                         f" ({r['noi_di_den'] or 'không rõ nơi đến'})") for r in rows]


def _r_vang_tt(db, d):
    bay_gio = core.now_str()
    giay = db.execute(
        "SELECT g.ma_cd, c.ho_ten, 'giấy triệu tập số ' || g.so_giay so FROM GIAYTRIEUTAP g JOIN CONGDAN c ON c.ma_cd=g.ma_cd "
        "WHERE (g.ma_dot=? OR (g.ma_dot IS NULL AND g.thoi_gian_co_mat >= ? AND g.thoi_gian_co_mat < ?)) "
        "AND (g.co_mat=0 OR (g.co_mat IS NULL AND g.thoi_gian_co_mat < ?)) "
        "AND c.tinh_trang NOT IN ('RA_KHOI_DS','DA_NHAP_NGU')",
        (d["ma_dot"], core.dau_dot(d).isoformat(), f"{d['nam_tuyen_quan']}-01-01", bay_gio)).fetchall()
    lenh = db.execute(
        "SELECT l.ma_cd, c.ho_ten, 'lệnh gọi số ' || l.so_lenh so FROM LENHGOI l JOIN CONGDAN c ON c.ma_cd=l.ma_cd WHERE l.ma_dot=? "
        "AND (l.co_mat=0 OR l.kq_giao_nhan='VANG' OR (l.co_mat IS NULL AND l.kq_giao_nhan IS NULL "
        "AND l.thoi_gian_co_mat < ?))", (d["ma_dot"], bay_gio)).fetchall()
    theo_cd: dict[str, list] = {}
    for r in list(giay) + list(lenh):
        theo_cd.setdefault(r["ma_cd"], [r["ho_ten"]]).append(r["so"].strip())
    return [(ma, f"{v[0]}: không có mặt theo {', '.join(v[1:])}") for ma, v in sorted(theo_cd.items())]


def _r_chua_ct(db, d):
    rows = db.execute(
        "SELECT c.ma_cd, c.ho_ten, p.phan_loai_sk FROM PHIEUSUCKHOE p JOIN CONGDAN c ON c.ma_cd=p.ma_cd "
        "WHERE p.ma_dot=? AND p.da_chot=1 AND p.phan_loai_sk IS NOT NULL AND c.tinh_trang <> 'RA_KHOI_DS' "
        f"AND NOT EXISTS (SELECT 1 FROM LYLICH l WHERE l.ma_cd=p.ma_cd AND {core.SQL_KL_DOT}) ORDER BY c.ma_cd",
        (d["ma_dot"], core.dau_dot(d).isoformat())).fetchall()
    return [(r["ma_cd"], f"{r['ho_ten']}: đã khám (loại {r['phan_loai_sk']}), chưa có kết quả xác minh chính trị")
            for r in rows]


def _r_chi_tieu(db, d):
    if not d["chi_tieu"]:
        return []
    dat = db.execute("SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_dot=? AND da_chot=1 AND phan_loai_sk <= ?",
                     (d["ma_dot"], core.PHAN_LOAI_DAT_TOI_DA)).fetchone()[0]
    can = math.ceil(d["chi_tieu"] * (1 + TY_LE_DU_PHONG))
    if dat >= can:
        return []
    return [(None, f"Đợt {d['ma_dot']}: {dat} công dân đạt sức khỏe (loại 1 – 3), thấp hơn chỉ tiêu "
                   f"{d['chi_tieu']} + 20% dự phòng = {can}")]


def _r_tra_ve(db, d):
    ma_dot = core.dot_buoc_9(db)
    if ma_dot is None:
        return []
    rows = db.execute(
        "SELECT l.so_lenh, c.ma_cd, c.ho_ten FROM LENHGOI l JOIN CONGDAN c ON c.ma_cd=l.ma_cd WHERE l.ma_dot=? "
        "AND l.kq_giao_nhan='TRA_VE' AND NOT EXISTS (SELECT 1 FROM LENHGOI t WHERE t.so_lenh_thay=l.so_lenh) "
        "ORDER BY l.so_lenh", (ma_dot,)).fetchall()
    return [(r["ma_cd"], f"{r['ho_ten']}: bị trả về sau phúc tra (lệnh {r['so_lenh'].strip()}), chưa bù đổi (04.04)")
            for r in rows]


QUY_TAC_HAM = {"CHUA_DK": _r_chua_dk, "HET_TH": _r_het_th, "TAM_VANG": _r_tam_vang, "VANG_TT": _r_vang_tt,
               "CHUA_CT": _r_chua_ct, "CHI_TIEU": _r_chi_tieu, "TRA_VE": _r_tra_ve}


# ================================================================ 07.04 R – xác minh
@bp.route("/0704", methods=["GET", "POST"])
@need("07.04")
def f0704():
    """Giao nhiệm vụ xác minh từ cảnh báo đang mở (hoặc thông tin lệch ở 07.01); ghi kết quả, đóng cảnh báo gốc."""
    db = get_db()
    if request.method == "POST":
        if form_str("hanh_dong") == "giao":
            _giao(db)
        elif form_str("hanh_dong") == "ket_qua":
            _ket_qua(db)
        return redirect(url_for("m07.f0704"))
    canh_bao = db.execute(
        "SELECT b.ma_cb, b.loai_cb, b.ma_cd, c.ho_ten FROM CANHBAO b JOIN CONGDAN c ON c.ma_cd=b.ma_cd "
        "WHERE b.trang_thai='MO' AND NOT EXISTS (SELECT 1 FROM XACMINH x WHERE x.ma_cb=b.ma_cb AND x.trang_thai='GIAO') "
        "ORDER BY b.loai_cb, b.ma_cb").fetchall()
    lech = _lech_chua_giao(db)
    rows = db.execute(
        "SELECT x.*, c.ho_ten, t.ten_thon, b.loai_cb FROM XACMINH x JOIN CONGDAN c ON c.ma_cd=x.ma_cd "
        "JOIN THON t ON t.ma_thon=c.ma_thon LEFT JOIN CANHBAO b ON b.ma_cb=x.ma_cb "
        "ORDER BY x.trang_thai, x.han_xm, x.ma_xm").fetchall()
    return page("m07/f0704.html", canh_bao=canh_bao, lech=lech, rows=rows, hom_nay_iso=core.today().isoformat())


def _lech_chua_giao(db):
    return db.execute(
        "SELECT dc.ma_dc, dc.ma_cd, c.ho_ten FROM DOICHIEU dc JOIN CONGDAN c ON c.ma_cd=dc.ma_cd "
        "WHERE dc.dot_nhap=(SELECT MAX(dot_nhap) FROM DOICHIEU) AND dc.ket_qua='LECH' "
        "AND NOT EXISTS (SELECT 1 FROM XACMINH x WHERE x.ma_cd=dc.ma_cd AND x.ma_cb IS NULL "
        "AND (x.trang_thai='GIAO' OR x.han_xm >= substr(dc.dot_nhap,1,4)||'-'||substr(dc.dot_nhap,5,2)||'-'"
        "||substr(dc.dot_nhap,7,2))) ORDER BY dc.ma_dc").fetchall()


def _nguon_nhiem_vu(db, nguon: str):
    """'cb:<ma_cb>' cảnh báo đang mở chưa giao, hoặc 'dc:<ma_dc>' dòng lệch của lần đối chiếu gần nhất."""
    loai, _, so = nguon.partition(":")
    if not (so.isascii() and so.isdigit()):
        return None
    if loai == "cb":
        r = db.execute("SELECT ma_cb, ma_cd FROM CANHBAO b WHERE ma_cb=? AND trang_thai='MO' AND ma_cd IS NOT NULL "
                       "AND NOT EXISTS (SELECT 1 FROM XACMINH x WHERE x.ma_cb=b.ma_cb AND x.trang_thai='GIAO')",
                       (int(so),)).fetchone()
        return (r["ma_cb"], r["ma_cd"]) if r else None
    if loai == "dc":
        r = next((x for x in _lech_chua_giao(db) if x["ma_dc"] == int(so)), None)
        return (None, r["ma_cd"]) if r else None
    return None


def _giao(db):
    nguon = _nguon_nhiem_vu(db, form_str("nguon"))
    vals = {k: form_str(k) for k in ("noi_dung_xm", "nguoi_thuc_hien")}
    han = core.parse_date(form_str("han_xm"))
    if nguon is None:
        loi = "Chọn cảnh báo đang mở (chưa giao xác minh) hoặc thông tin lệch ở 07.01."
    elif not all(vals.values()):
        loi = "Phải nhập nội dung cần xác minh và người thực hiện."
    elif any(len(v) > DO_DAI[k] for k, v in vals.items()):
        loi = "Nội dung tối đa 300 ký tự, người thực hiện tối đa 60 ký tự."
    elif han is None or han < core.today():
        loi = "Hạn báo cáo phải là ngày hợp lệ, không trước hôm nay."
    else:
        loi = ""
    if loi:
        flash(loi, "loi")
        return
    ma_cb, ma_cd = nguon
    cur = db.execute("INSERT INTO XACMINH (ma_cd, ma_cb, noi_dung_xm, nguoi_thuc_hien, han_xm, trang_thai, ma_nd) "
                     "VALUES (?,?,?,?,?, 'GIAO', ?)", (ma_cd, ma_cb, vals["noi_dung_xm"], vals["nguoi_thuc_hien"],
                                                       han.isoformat(), _nd()))
    log("Thêm", "XACMINH", {"ma_xm": cur.lastrowid, "ma_cd": ma_cd, "ma_cb": ma_cb, **vals, "han_xm": han})
    db.commit()
    flash(f"Đã giao nhiệm vụ xác minh về {ma_cd or 'công dân'} cho {vals['nguoi_thuc_hien']}.", "ok")


def _ket_qua(db):
    ma_xm = form_int("ma_xm")
    x = db.execute("SELECT * FROM XACMINH WHERE ma_xm=?", (ma_xm,)).fetchone() if ma_xm else None
    kq = form_str("ket_qua_xm")
    ngay = core.parse_date(form_str("ngay_bc"))
    if x is None or x["trang_thai"] != "GIAO":
        loi = "Nhiệm vụ không tồn tại hoặc đã có kết quả."
    elif not kq or len(kq) > DO_DAI["ket_qua_xm"]:
        loi = "Phải nhập kết quả xác minh (tối đa 300 ký tự)."
    elif ngay is None or ngay > core.today():
        loi = "Ngày báo cáo phải là ngày hợp lệ, không sau hôm nay."
    else:
        loi = ""
    if loi:
        flash(loi, "loi")
        return
    db.execute("UPDATE XACMINH SET ket_qua_xm=?, ngay_bc=?, trang_thai='DA_BC' WHERE ma_xm=?",
               (kq, ngay.isoformat(), ma_xm))
    noidung = {"ma_xm": ma_xm, "ket_qua_xm": kq, "ngay_bc": ngay, "trang_thai": {"truoc": "GIAO", "sau": "DA_BC"}}
    if x["ma_cb"] is not None:
        db.execute("UPDATE CANHBAO SET trang_thai='DA_XL', ma_nd_xl=?, ngay_xl=? WHERE ma_cb=? AND trang_thai='MO'",
                   (_nd(), core.today().isoformat(), x["ma_cb"]))
        noidung["canh_bao"] = {"ma_cb": x["ma_cb"], "truoc": "MO", "sau": "DA_XL"}
    log("Sửa", "XACMINH,CANHBAO" if x["ma_cb"] is not None else "XACMINH", noidung)
    db.commit()
    flash("Đã cập nhật nhiệm vụ xác minh." + (" Cảnh báo gốc đã đóng." if x["ma_cb"] is not None else "")
          + " Nếu kết quả làm thay đổi hồ sơ, cập nhật qua 01.03, 01.04 để có nhật ký.", "ok")
