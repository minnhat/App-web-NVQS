"""Giao diện: menu theo quyền (KS02), nhãn tiếng Việt, bộ lọc Jinja dùng chung."""
from __future__ import annotations

from flask import current_app, g, url_for

import core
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
    for ma_nhom, ten in rights.NHOM_CHUC_NANG.items():
        items = [c for c in rights.CHUC_NANG if c.nhom_cn == ma_nhom and kiemsoat.has(c.ma)
                 and co_trang(c.endpoint)]
        if items:
            label = "00. Quản trị (N4)" if ma_nhom == "00" else ten
            groups.append({"ten": label, "items": [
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


def f_tt(value) -> str:
    return TINH_TRANG.get(value, value or "")


def f_viet_tat(ten) -> str:
    """Chữ cái đầu của hai từ cuối họ tên (avatar): "Nguyễn Văn An" → "VA"."""
    tu = str(ten or "").split()
    return "".join(t[0] for t in tu[-2:]).upper() if tu else "?"


def ten_nhom(ma_nhom: str) -> str:
    return "Quản trị hệ thống" if ma_nhom == "00" else rights.NHOM_CHUC_NANG.get(ma_nhom, "")


def init_app(app):
    app.jinja_env.filters["ngay"] = f_ngay
    app.jinja_env.filters["ngay_gio"] = f_ngay_gio
    app.jinja_env.filters["nhan"] = f_nhan
    app.jinja_env.filters["tt"] = f_tt
    app.jinja_env.filters["viet_tat"] = f_viet_tat

    @app.context_processor
    def _ctx():
        return {"menu": menu(), "user": g.get("user"), "hom_nay": core.today(), "has": kiemsoat.has,
                "TINH_TRANG": TINH_TRANG, "co_trang": co_trang,
                "ten_nhom": ten_nhom, "ten_xa_app": core.TEN_XA}
