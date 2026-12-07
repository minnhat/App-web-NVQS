"""Thành phần giao diện dùng chung: chủ đề màu, biểu tượng theo phân hệ, thẻ công dân, liên kết tên chức năng.

Mã chức năng BFD dùng trong xử lý nội bộ. Chữ có mã trong thông báo và ghi chú được đổi thành tên chức năng.
"""
from __future__ import annotations

import re
import zlib

from flask import url_for
from jinja2 import pass_context
from markupsafe import Markup, escape

from backend import kiemsoat
from backend import rights

# Phân hệ → (tên hiển thị không kèm số, biểu tượng trong static/icons.svg, chủ đề màu)
NHOM_GD = {
    "01": ("Quản lý hồ sơ công dân", "nguon", "g01"),
    "02": ("Quản lý hồ sơ sức khỏe", "suckhoe", "g02"),
    "03": ("Quản lý hồ sơ xét duyệt", "xetduyet", "g03"),
    "04": ("Quản lý hồ sơ nhập ngũ", "giaoquan", "g04"),
    "05": ("Báo cáo", "baocao", "g05"),   # chủ đề màu cho mục dùng chung (tra cứu hồ sơ)
    "07": ("Phân tích, giám sát", "isr", "g07"),
    "00": ("Quản trị hệ thống", "quantri", "g00"),
}
_MAC_DINH = ("", "nguon", "g01")
SO_MAU_AVATAR = 8
_MA_CN = re.compile(r"\b(\d{2}\.\d{2}(?:\.\d{2})?)\b")   # 01.01.03 (Bảng 2.2); 00.01, 07.01 giữ hai cấp
_MA_DAU = re.compile(r"^\s*\d{2}\.\d{2}(?:\.\d{2})?\.?\s*(?:[ISR] – )?")  # mã chức năng, chữ I/S/R của mô hình ISR
_MA_MAU = re.compile(r"\s*\(MB\d{2}\)")  # số hiệu mẫu biểu trong tên chức năng của dữ liệu cũ
# Mã giải pháp kiểm soát (KS01 – KS13) trong thông báo: người dùng không cần thấy; giữ ở data-ks để đối chiếu
_KS = re.compile(r"KS\d{2}")
_KS_NHOM = r"KS\d{2}(?:\s*(?:,|–|-|và)\s*KS\d{2})*(?:\s*[–-]\s*[A-Z][A-Z_]+\b)?"  # "KS02 – PHANQUYEN"
# Ngoặc chỉ bị bỏ khi bao trọn cụm mã: "(KS09)"; "(Điều 34, KS09)" giữ ngoặc, chỉ bỏ mã
_KS_CUM = re.compile(rf"\s*[–-]?\s*(?:\(\s*{_KS_NHOM}\s*\)|\b{_KS_NHOM})\s*:?\s*")
_CN = {c.ma: c for c in rights.CHUC_NANG}


def ten_nhom(ma_nhom: str) -> str:
    return NHOM_GD.get(ma_nhom, (rights.NHOM_CHUC_NANG.get(ma_nhom, ""),))[0]


def bieu_tuong_nhom(ma_nhom: str) -> str:
    return NHOM_GD.get(ma_nhom, _MAC_DINH)[1]


def chu_de_nhom(ma_nhom: str) -> str:
    return NHOM_GD.get(ma_nhom, _MAC_DINH)[2]


def bieu_tuong(ten: str, lop: str = "ic") -> Markup:
    """<svg> dùng biểu tượng trong sprite static/icons.svg (không inline style, hợp CSP)."""
    href = url_for("static", filename="icons.svg") + "#i-" + ten
    return Markup('<svg class="{}" aria-hidden="true" focusable="false"><use href="{}"></use></svg>').format(lop, href)


def mau_avatar(khoa) -> str:
    return f"av{zlib.crc32(str(khoa or '').encode()) % SO_MAU_AVATAR}"


def viet_tat(ten) -> str:
    """Chữ cái đầu của hai từ cuối họ tên: "Nguyễn Văn An" → "VA"."""
    tu = str(ten or "").split()
    return "".join(t[0] for t in tu[-2:]).upper() if tu else "?"


def the_cd(ho_ten, ma_cd, href: str | None = None, phu=None) -> Markup:
    """Ô người trong bảng: ảnh chữ cái, họ tên đậm, dòng phụ (ngày sinh, tên đăng nhập…) nếu có.
    Mã nội bộ (CD0136) không hiển thị, chỉ nằm ở data-ma-cd để đối chiếu."""
    ten = Markup('<a href="{}">{}</a>').format(href, ho_ten) if href else Markup("<b>{}</b>").format(ho_ten)
    dong_phu = Markup("<small>{}</small>").format(phu) if phu else Markup("")
    return Markup('<span class="person" data-ma-cd="{}"><span class="pav {}" aria-hidden="true">{}</span>'
                  '<span class="pn">{}{}</span></span>').format(ma_cd, mau_avatar(ma_cd), viet_tat(ho_ten), ten, dong_phu)


def lien_ket_cn(ma: str, co_trang) -> Markup:
    """Tên chức năng thay cho mã: có quyền thì là liên kết, không thì chữ đậm."""
    cn = _CN.get(ma)
    if cn is None:
        return Markup(escape(ma))
    if kiemsoat.has(ma) and co_trang(cn.endpoint):
        return Markup('<a class="cn-ref" href="{}">{}</a>').format(url_for(cn.endpoint), cn.ten)
    return Markup('<b class="cn-ref">{}</b>').format(cn.ten)


_doi_ma_du_lieu = str  # thay ở init_app: mã công dân → họ tên, mã trạng thái → nhãn tiếng Việt


@pass_context
def f_lien_ket_ma(ctx, text) -> Markup:
    """Làm sạch một đoạn chữ cho người dùng (thông báo máy chủ, mô tả cảnh báo): bỏ mã KS, đổi mã công dân,
    mã trạng thái thành chữ, đổi mã chức năng thành tên (có liên kết nếu được quyền)."""
    co_trang = ctx.get("co_trang") or (lambda _e: False)
    sach = _doi_ma_du_lieu(bo_ks(text))
    # Markup (ví dụ khối sub của trang) đã an toàn: không thoát lần nữa
    an_toan = sach if isinstance(text, Markup) else str(escape(sach))
    return Markup(_MA_CN.sub(
        lambda m: str(lien_ket_cn(m.group(1), co_trang)) if m.group(1) in _CN else m.group(1), an_toan))


def ma_ks(text) -> str:
    """Các mã KS có trong một thông báo, cách nhau dấu cách (đặt vào data-ks)."""
    return " ".join(dict.fromkeys(_KS.findall(str(text or ""))))


def bo_ks(text) -> str:
    """Bỏ mã KS khỏi chữ hiển thị: "KS03: Số CCCD …" → "Số CCCD …"; "… (KS09)." → "….";
    viết hoa chữ đầu nếu câu bắt đầu bằng phần còn lại."""
    goc = str(text or "")
    if not _KS.search(goc):
        return goc
    sach = _KS_CUM.sub(" ", goc).strip()
    sach = re.sub(r"\s+([.,;:)])(?=\s|$)", r"\1", sach)
    sach = re.sub(r"[,;]\s*\)", ")", sach)
    sach = re.sub(r"\(\s*\)", "", sach).strip()
    return sach[:1].upper() + sach[1:] if sach else sach


def f_bo_ma(text) -> str:
    """Bỏ mã chức năng ở đầu tên (dữ liệu QUYEN: "01.01. Lập danh sách…" → "Lập danh sách…")."""
    return _MA_MAU.sub("", _MA_DAU.sub("", str(text or "")))


def init_app(app, co_trang, doi_ma_du_lieu=None):
    global _doi_ma_du_lieu
    if doi_ma_du_lieu is not None:
        _doi_ma_du_lieu = doi_ma_du_lieu
    app.jinja_env.filters["lien_ket_ma"] = f_lien_ket_ma
    app.jinja_env.filters["bo_ma"] = f_bo_ma
    app.jinja_env.filters["ma_ks"] = ma_ks
    app.jinja_env.filters["bo_ks"] = bo_ks

    @app.context_processor
    def _ctx():
        return {"ic": bieu_tuong, "the_cd": the_cd, "bieu_tuong_nhom": bieu_tuong_nhom, "chu_de_nhom": chu_de_nhom,
                "cn_lk": lambda ma: lien_ket_cn(ma, co_trang), "mau_avatar": mau_avatar}
