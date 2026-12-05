"""Giao diện: menu theo quyền (KS02), nhãn tiếng Việt, bộ lọc Jinja dùng chung."""
from __future__ import annotations

import re

from flask import current_app, g, url_for

import core
import giaodien
import kiemsoat
import rights

TINH_TRANG = {
    "TRONG_DIEN": "Trong diện ĐK", "DA_DK": "Đã đăng ký", "TAM_HOAN": "Tạm hoãn", "MIEN": "Miễn",
    "DU_DK": "Đủ điều kiện", "DA_NHAP_NGU": "Đã nhập ngũ", "RA_KHOI_DS": "Ra khỏi danh sách",
}
NHAN = {
    # loại giấy, kết luận, trạng thái
    "DANG_KY": "Đăng ký", "SO_TUYEN": "Sơ tuyển", "KHAM_SK": "Khám sức khỏe",
    "DAT": "Đạt", "KHONG_DAT": "Không đạt", "MIEN": "Diện miễn", "TRA_VE": "Trả về",
    # loại cảnh báo (07.03), tên ngắn cho nhật ký và danh sách
    "CHUA_DK": "Chưa đăng ký lần đầu", "HET_TH": "Hết hạn tạm hoãn", "TAM_VANG": "Đang tạm vắng",
    "VANG_TT": "Vắng mặt khi được gọi", "CHUA_CT": "Chưa xác minh chính trị", "CHI_TIEU": "Nguồn thấp hơn chỉ tiêu",
    "DA_GIAO": "Đã giao", "VANG": "Vắng", "TAM_HOAN": "Tạm hoãn", "MIEN_GOI": "Miễn gọi",
    "KHONG_DK": "Không được ĐK", "MIEN_DK": "Miễn ĐK",
    "HD_DE_NGHI": "Hội đồng đã đề nghị", "TINH_QD": "Cấp tỉnh đã quyết định",
    "DU_THAO": "Dự thảo", "HD_THONG_QUA": "Hội đồng thông qua", "TINH_PD": "Cấp tỉnh phê duyệt",
    "CHINH_THUC": "Chính thức", "DU_PHONG": "Dự phòng",
    "BO_SUNG": "Đăng ký bổ sung", "CHUYEN_DI": "Chuyển đi", "CHUYEN_DEN": "Chuyển đến", "TAM_VANG": "Tạm vắng",
    "KHOP": "Khớp", "MOI": "Chưa có trong hồ sơ", "LECH": "Lệch thông tin",
    "MO": "Mở", "DA_XL": "Đã xử lý", "GIAO": "Đã giao", "DA_BC": "Đã báo cáo",
}


def menu() -> list[dict]:
    """Chỉ trả về chức năng nhóm người dùng được cấp quyền (A)."""
    if g.get("user") is None:
        return []
    groups = []
    for ma_nhom in rights.NHOM_CHUC_NANG:
        items = [c for c in rights.CHUC_NANG if c.nhom_cn == ma_nhom and kiemsoat.has(c.ma)
                 and co_trang(c.endpoint)]
        if items:
            groups.append({"ten": giaodien.ten_nhom(ma_nhom),
                           "icon": giaodien.bieu_tuong_nhom(ma_nhom), "chu_de": giaodien.chu_de_nhom(ma_nhom), "items": [
                {"ma": c.ma, "ten": c.ten, "url": url_for(c.endpoint)} for c in items]})
    return groups


def co_trang(endpoint: str) -> bool:
    return endpoint in current_app.view_functions


def f_ngay(value) -> str:
    d = core.parse_date(value)
    return d.strftime("%d/%m/%Y") if d else ""


def f_ngay_gio(value, giay: bool = False) -> str:
    """"2026-11-20T08:00" → "08:00 20/11/2026"; giay=True giữ cả giây (nhật ký); chỉ có ngày thì như f_ngay."""
    t = core.parse_datetime(value)
    if t is None:
        return f_ngay(value)
    if len(str(value)) <= 10:
        return t.strftime("%d/%m/%Y")
    return t.strftime("%H:%M:%S %d/%m/%Y" if giay else "%H:%M %d/%m/%Y")


def f_nhan(value) -> str:
    if value is None:
        return ""
    return NHAN.get(value, TINH_TRANG.get(value, str(value)))


def f_ten_dot(ma_dot) -> str:
    """"DOT2027" → "2027" (năm tuyển quân), để chữ hiển thị không lộ mã đợt."""
    m = re.fullmatch(r"DOT(\d{4})", str(ma_dot or ""))
    return m.group(1) if m else str(ma_dot or "")


def f_tt(value) -> str:
    return TINH_TRANG.get(value, value or "")


_MA_CD = re.compile(r"\bCD\d{4}\b")
# Chỉ mã trạng thái có gạch dưới (TAM_HOAN, DA_NHAP_NGU): từ viết hoa thường (CCCD, UBND, chữ người dùng gõ) giữ nguyên
_MA_TRANG_THAI = re.compile(r"\b[A-Z]+(?:_[A-Z]+)+\b")


def _ten_cong_dan(ma_cd: list[str]) -> dict:
    """Họ tên theo mã công dân; nhớ trong g suốt một request để bảng nhiều dòng không truy vấn lặp."""
    try:
        nho = g.setdefault("_ten_cd", {})
        thieu = [m for m in ma_cd if m not in nho]
        if thieu:
            db = kiemsoat.get_db()
            nho.update(dict(db.execute(
                f"SELECT ma_cd, ho_ten FROM CONGDAN WHERE ma_cd IN ({','.join('?' * len(thieu))})", thieu).fetchall()))
        return nho
    except RuntimeError:  # ngoài ngữ cảnh ứng dụng
        return {}


def doi_ma_du_lieu(text: str) -> str:
    """Chữ hiển thị không lộ mã nội bộ: "CD0012" → họ tên công dân, "TAM_HOAN" → "tạm hoãn"."""
    text = str(text or "")
    ma_cd = sorted(set(_MA_CD.findall(text)))
    if ma_cd:
        ten = _ten_cong_dan(ma_cd)
        text = _MA_CD.sub(lambda m: ten.get(m.group(0), "công dân"), text)

    def _nhan(m):
        ma = m.group(0)
        nhan = NHAN.get(ma) or TINH_TRANG.get(ma)
        return nhan[:1].lower() + nhan[1:] if nhan else ma
    return _MA_TRANG_THAI.sub(_nhan, text)


f_viet_tat = giaodien.viet_tat
ten_nhom = giaodien.ten_nhom


def init_app(app):
    app.jinja_env.filters["ngay"] = f_ngay
    app.jinja_env.filters["ngay_gio"] = f_ngay_gio
    app.jinja_env.filters["nhan"] = f_nhan
    app.jinja_env.filters["tt"] = f_tt
    app.jinja_env.filters["ten_dot"] = f_ten_dot
    app.jinja_env.filters["viet_tat"] = f_viet_tat

    giaodien.init_app(app, co_trang, doi_ma_du_lieu)

    @app.context_processor
    def _ctx():
        return {"menu": menu(), "user": g.get("user"), "hom_nay": core.today(), "has": kiemsoat.has,
                "TINH_TRANG": TINH_TRANG, "co_trang": co_trang,
                "ten_nhom": ten_nhom, "ten_xa_app": core.TEN_XA}
