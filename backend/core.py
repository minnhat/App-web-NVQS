"""Lõi dùng chung (Bảng 5.2): kết nối CSDL; băm mật khẩu (KS01); mã kiểm tra toàn vẹn
SHA-256 (KS06, KS08); quy tắc độ tuổi (Điều 30); nguồn sơ tuyển; kiểm tra dữ liệu nhập (KS03)."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import unicodedata
from datetime import date, datetime
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "database" / "schema.sql"
DEFAULT_DB = ROOT / "data" / "nvqs.db"
SECRET_FILE = ROOT / "instance" / "secret.key"

# KS01
MAX_SAI = 5
PHUT_KHOA = 15
MK_TOI_THIEU = 8
# KS09: giấy triệu tập, lệnh gọi giao trước ít nhất 15 ngày
SO_NGAY_GIAO_TRUOC = 15
# Tên đơn vị trên các báo cáo do hệ thống lập.
TEN_XA = os.environ.get("NVQS_TEN_XA", "").strip() or "xã ………………"
# Điều 30: tuổi gọi nhập ngũ
TUOI_GOI_TU = 18
TUOI_GOI_DEN = 25
TUOI_GOI_DEN_CD_DH = 27
# Điều 12, 16: đăng ký lần đầu khi đủ 17 tuổi
TUOI_DANG_KY = 17
# Điều 21: thời hạn phục vụ tại ngũ (tháng)
THANG_PHUC_VU = 24
# Bảng 4.6 (giả định của báo cáo): sức khỏe đạt khi phân loại 1 – 3
PHAN_LOAI_DAT_TOI_DA = 3

PW_METHOD = "pbkdf2:sha256:600000"


# ---------------------------------------------------------------- bí mật, ngày
def master_secret() -> bytes:
    """Khóa bí mật lấy từ biến môi trường NVQS_SECRET hoặc tệp instance/secret.key
    (tự sinh lần đầu, không đưa vào git). Không có khóa cứng trong mã."""
    env = os.environ.get("NVQS_SECRET")
    if env:
        return env.encode("utf-8")
    if not SECRET_FILE.exists():
        if db_path().is_file() and db_path().stat().st_size:
            raise RuntimeError("CSDL đã tồn tại. Hãy đặt lại instance/secret.key hoặc NVQS_SECRET đã dùng với CSDL này.")
        SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)
        try:
            # Tạo nguyên tử với quyền 0600; tiến trình khác tạo trước thì dùng khóa của nó
            fd = os.open(SECRET_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            pass
        else:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(secrets.token_hex(32))
    return SECRET_FILE.read_text(encoding="utf-8").strip().encode("utf-8")


def derive_key(label: str) -> bytes:
    return hmac.new(master_secret(), label.encode("utf-8"), hashlib.sha256).digest()


def today() -> date:
    """Ngày nghiệp vụ. NVQS_TODAY (YYYY-MM-DD) cố định ngày cho dữ liệu giả lập và kiểm thử."""
    env = os.environ.get("NVQS_TODAY")
    return date.fromisoformat(env) if env else date.today()


def now() -> datetime:
    t = datetime.now()
    d = today()
    return t.replace(year=d.year, month=d.month, day=d.day)


def now_str() -> str:
    return now().strftime("%Y-%m-%d %H:%M:%S")


def parse_date(value) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def parse_datetime(value) -> datetime | None:
    if value in (None, ""):
        return None
    text = str(value).replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def add_months(d: date, months: int) -> date:
    y, m = divmod(d.month - 1 + months, 12)
    year, month = d.year + y, m + 1
    for day in (d.day, 30, 29, 28):
        try:
            return date(year, month, day)
        except ValueError:
            continue
    raise ValueError("ngày không hợp lệ")


# Bảng, cột được phép dùng để sinh mã (không lấy từ người dùng)
ID_COLUMNS = {
    ("CONGDAN", "ma_cd"), ("GIAYTRIEUTAP", "so_giay"), ("LYLICH", "ma_ll"),
    ("GIAYCHUNGNHAN", "so_gcn"), ("DONTAMHOAN", "ma_don"), ("DONTINHNGUYEN", "ma_don"),
    ("PHIEUSUCKHOE", "ma_phieu"), ("XETDUYET", "ma_xd"), ("LENHGOI", "so_lenh"),
    ("NGUOIDUNG", "ma_nd"), ("NHATKY_DANGNHAP", "ma_dangnhap"), ("NHATKY_HOATDONG", "ma_hoatdong"),
    ("THON", "ma_thon"), ("CHITIEUSK", "ma_ctsk"),
}


# ---------------------------------------------------------------- CSDL
def db_path() -> Path:
    return Path(os.environ.get("NVQS_DB", DEFAULT_DB))


def text_search(value):
    """Chuẩn hóa chữ tiếng Việt cho các bộ tìm kiếm cục bộ."""
    chars = unicodedata.normalize("NFD", str(value or "").casefold())
    return "".join(c for c in chars if not unicodedata.combining(c)).replace("đ", "d")


def connect(path: Path | str | None = None) -> sqlite3.Connection:
    target = Path(path or db_path()).resolve()
    conn = sqlite3.connect(target.as_uri() + "?mode=rw", uri=True)
    conn.create_function("tim_text", 1, text_search, deterministic=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path: Path | str | None = None) -> sqlite3.Connection:
    """Tạo riêng tệp mới. Từ chối nếu đích đã tồn tại."""
    target = Path(path or db_path())
    target.parent.mkdir(parents=True, exist_ok=True)
    target.touch(exist_ok=False)
    conn = connect(target)
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    from database.upgrade import upgrade
    upgrade(conn)
    return conn


def next_id(conn, table: str, column: str, prefix: str, width: int) -> str:
    """Sinh mã kế tiếp dạng PREFIX + số (vd CD0139).
    Chỉ nhận cặp (bảng, cột) trong danh sách cho phép ID_COLUMNS."""
    if (table, column) not in ID_COLUMNS:
        raise ValueError(f"Không cho phép sinh mã cho {table}.{column}")
    row = conn.execute(
        f"SELECT MAX(CAST(substr({column}, ?) AS INTEGER)) FROM {table} WHERE {column} LIKE ?",
        (len(prefix) + 1, prefix + "%"),
    ).fetchone()
    return f"{prefix}{(row[0] or 0) + 1:0{width}d}"


# ---------------------------------------------------------------- KS01 mật khẩu
def hash_pw(password: str) -> str:
    return generate_password_hash(password, method=PW_METHOD)


def check_pw(stored: str, password: str) -> bool:
    return bool(stored) and check_password_hash(stored, password)


def mat_khau_hop_le(password: str) -> str | None:
    """Trả về thông báo lỗi nếu mật khẩu yếu, None nếu đạt."""
    if len(password) < MK_TOI_THIEU:
        return f"Mật khẩu phải có ít nhất {MK_TOI_THIEU} ký tự."
    if not (re.search(r"[A-Z]", password) and re.search(r"[a-z]", password)
            and re.search(r"\d", password) and re.search(r"[^A-Za-z0-9]", password)):
        return "Mật khẩu phải có chữ hoa, chữ thường, chữ số và ký tự đặc biệt."
    return None


# ---------------------------------------------------------------- KS06, KS08 mã kiểm tra
def _ma(label: str, parts) -> str:
    payload = json.dumps([None if p is None else str(p) for p in parts], ensure_ascii=False)
    return hmac.new(derive_key(label), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def ma_kiem_tra_psk(conn, ma_phieu: str) -> str:
    """Mã SHA-256 (HMAC) của kết quả khám: các trường kết quả và điểm từng chỉ tiêu."""
    p = conn.execute(
        "SELECT ma_phieu, ma_cd, ma_dot, kl_so_tuyen, chieu_cao, can_nang, vong_nguc, mach, huyet_ap, "
        "phan_loai_sk, ngay_ket_luan, nguoi_ket_luan FROM PHIEUSUCKHOE WHERE ma_phieu = ?", (ma_phieu,)
    ).fetchone()
    if p is None:
        return ""
    cts = conn.execute(
        "SELECT ma_ctsk, diem FROM CT_PHIEUSUCKHOE WHERE ma_phieu = ? ORDER BY ma_ctsk", (ma_phieu,)
    ).fetchall()
    parts = list(p) + [f"{c['ma_ctsk']}={c['diem']}" for c in cts]
    return _ma("PHIEUSUCKHOE", parts)


def ma_kiem_tra_xd(conn, ma_xd: str) -> str:
    """Mã SHA-256 (HMAC) của kết quả xét duyệt."""
    x = conn.execute(
        "SELECT ma_xd, ma_cd, ma_dot, du_dieu_kien, ly_do_khong_du, tt_xet_duyet, dien_goi "
        "FROM XETDUYET WHERE ma_xd = ?", (ma_xd,)
    ).fetchone()
    return _ma("XETDUYET", list(x)) if x else ""


def psk_dung_ma(conn, row) -> bool:
    return bool(row["ma_kiem_tra"]) and hmac.compare_digest(
        row["ma_kiem_tra"], ma_kiem_tra_psk(conn, row["ma_phieu"]))


def xd_dung_ma(conn, row) -> bool:
    return bool(row["ma_kiem_tra"]) and hmac.compare_digest(
        row["ma_kiem_tra"], ma_kiem_tra_xd(conn, row["ma_xd"]))


# ---------------------------------------------------------------- Điều 30, Điều 12
def tuoi(ngay_sinh, tai_ngay) -> int:
    ns, t = parse_date(ngay_sinh), parse_date(tai_ngay)
    if ns is None or t is None:
        raise ValueError("Ngày sinh hoặc ngày tính tuổi không hợp lệ")
    return t.year - ns.year - ((t.month, t.day) < (ns.month, ns.day))


def co_cd_dh(trinh_do_vh: str | None) -> bool:
    t = unicodedata.normalize("NFC", trinh_do_vh or "").lower()
    return "cao đẳng" in t or "đại học" in t


def tuoi_goi_toi_da(trinh_do_vh: str | None) -> int:
    return TUOI_GOI_DEN_CD_DH if co_cd_dh(trinh_do_vh) else TUOI_GOI_DEN


def trong_do_tuoi_goi(ngay_sinh, trinh_do_vh, ngay_giao_quan) -> bool:
    """Từ đủ 18 đến hết 25 tuổi (hết 27 nếu CĐ, ĐH) tính tại ngày giao quân (Điều 30)."""
    if not ngay_giao_quan or parse_date(ngay_sinh) is None or parse_date(ngay_giao_quan) is None:
        return False
    t = tuoi(ngay_sinh, ngay_giao_quan)
    return TUOI_GOI_TU <= t <= tuoi_goi_toi_da(trinh_do_vh)


def trong_do_tuoi_dang_ky(ngay_sinh, trinh_do_vh, nam: int) -> bool:
    """Đủ 17 tuổi trong năm (Điều 12, khoản 1 Điều 16) và chưa quá tuổi gọi nhập ngũ
    tính tại đầu năm (cùng cách tính tuổi đầy đủ như Điều 30)."""
    ns = parse_date(ngay_sinh)
    if ns is None:
        return False
    return nam - ns.year >= TUOI_DANG_KY and tuoi(ns, date(nam, 1, 1)) <= tuoi_goi_toi_da(trinh_do_vh)


# ---------------------------------------------------------------- KS09
def kiem_15(ngay_ky, thoi_gian_co_mat) -> str | None:
    """Trả về lỗi nếu thời gian có mặt cách ngày ký, giao dưới 15 ngày."""
    nk, tg = parse_date(ngay_ky), parse_date(thoi_gian_co_mat)
    if nk is None or tg is None:
        return "Thiếu ngày ký hoặc thời gian có mặt."
    if (tg - nk).days < SO_NGAY_GIAO_TRUOC:
        return (f"KS09: thời gian có mặt ({tg:%d/%m/%Y}) cách ngày giao ({nk:%d/%m/%Y}) "
                f"chỉ {(tg - nk).days} ngày, phải giao trước ít nhất {SO_NGAY_GIAO_TRUOC} ngày.")
    return None


# ---------------------------------------------------------------- KS03
CCCD_RE = re.compile(r"[0-9]{12}")


def cccd_la_nam(so_cccd: str) -> bool:
    """Chữ số thứ 4 của số CCCD là mã thế kỷ và giới tính: chẵn là nam (0: 1900–1999, 2: 2000–2099…)."""
    return len(so_cccd) == 12 and so_cccd[3].isdigit() and int(so_cccd[3]) % 2 == 0


def check_cd(conn, data: dict, ma_cd: str | None = None) -> list[str]:
    """Kiểm soát dữ liệu nhập hồ sơ công dân (KS03)."""
    loi = []
    cccd = (data.get("so_cccd") or "").strip()
    if not CCCD_RE.fullmatch(cccd):
        loi.append("KS03: Số CCCD phải gồm đúng 12 chữ số.")
    else:
        trung = conn.execute("SELECT ma_cd FROM CONGDAN WHERE so_cccd = ? AND ma_cd <> ?",
                             (cccd, ma_cd or "")).fetchone()
        if trung:
            loi.append(f"KS03: Số CCCD {cccd} đã có trong hồ sơ ({trung['ma_cd']}).")
    if not (data.get("ho_ten") or "").strip():
        loi.append("KS03: Thiếu họ tên.")
    ns = parse_date(data.get("ngay_sinh"))
    if ns is None:
        loi.append("KS03: Ngày sinh không hợp lệ.")
    elif ns > today():
        loi.append("KS03: Ngày sinh sau ngày hiện tại.")
    if not (data.get("noi_thuong_tru") or "").strip():
        loi.append("KS03: Thiếu nơi thường trú.")
    if not data.get("ma_thon"):
        loi.append("KS03: Chưa chọn thôn, tổ dân phố.")
    return loi


# ---------------------------------------------------------------- KS07, KS08
def dau_dot(d) -> date:
    """Ngày bắt đầu năm thực hiện các bước 1 – 5 của đợt (năm trước năm tuyển quân)."""
    return date(d["nam_tuyen_quan"] - 1, 1, 1)


def kl_chinh_tri_dot(ll, d) -> str | None:
    """Kết luận chính trị có giá trị cho đợt: xác minh trong năm thực hiện của đợt (Bảng 4.6 bước 4)."""
    if ll is None or not ll["kl_chinh_tri"]:
        return None
    ngay = parse_date(ll["ngay_nhan_xet"])
    return ll["kl_chinh_tri"] if ngay and ngay >= dau_dot(d) else None


SQL_KL_DOT = "l.kl_chinh_tri IS NOT NULL AND l.ngay_nhan_xet >= ?"


# ---------------------------------------------------------------- nguồn
def dot(conn, ma_dot: str):
    return conn.execute("SELECT * FROM DOTTUYENQUAN WHERE ma_dot = ?", (ma_dot,)).fetchone()


def dot_hien_tai(conn):
    """Đợt tuyển quân có năm lớn nhất (đợt đang thực hiện)."""
    return conn.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC LIMIT 1").fetchone()


def dot_buoc_9(conn) -> str | None:
    """Đợt đang ở bước 9 (phúc tra, bù đổi): đợt gần nhất đã đến ngày giao quân."""
    r = conn.execute("SELECT ma_dot FROM DOTTUYENQUAN WHERE ngay_giao_quan IS NOT NULL AND ngay_giao_quan <= ? "
                     "ORDER BY ngay_giao_quan DESC LIMIT 1", (today().isoformat(),)).fetchone()
    return r["ma_dot"] if r else None


def nguon_so_tuyen(conn, ma_dot: str):
    """Nguồn sơ tuyển (Bảng 4.6 bước 2): đã đăng ký, trong độ tuổi gọi tại ngày giao quân,
    không tạm hoãn, miễn."""
    d = dot(conn, ma_dot)
    if d is None:
        return []
    rows = conn.execute(
        "SELECT * FROM CONGDAN WHERE tinh_trang = 'DA_DK' AND gioi_tinh = 'Nam' ORDER BY ma_cd"
    ).fetchall()
    return [r for r in rows if trong_do_tuoi_goi(r["ngay_sinh"], r["trinh_do_vh"], d["ngay_giao_quan"])]
