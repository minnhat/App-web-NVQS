"""Thành phần giao diện dùng chung: chủ đề màu, biểu tượng theo phân hệ, thẻ công dân, liên kết tên chức năng.

Mã chức năng BFD (ví dụ "01.03") không hiển thị cho người dùng (quyết định ngày 05/12/2026); chỉ còn trong
<title> và thuộc tính data-ma để đối chiếu với báo cáo. Chữ có mã (thông báo, ghi chú) được đổi thành tên chức năng.
"""
from __future__ import annotations

import re
import zlib

from flask import url_for
from jinja2 import pass_context
from markupsafe import Markup, escape

import kiemsoat
import rights

# Phân hệ → (tên hiển thị không kèm số, biểu tượng trong static/icons.svg, chủ đề màu)
NHOM_GD = {
    "01": ("Quản lý nguồn nhập ngũ", "nguon", "g01"),
    "02": ("Tuyển chọn sức khỏe", "suckhoe", "g02"),
    "03": ("Xét duyệt tiêu chuẩn", "xetduyet", "g03"),
    "04": ("Gọi nhập ngũ, giao nhận quân", "giaoquan", "g04"),
    "05": ("Báo cáo", "baocao", "g05"),
    "07": ("Phân tích, giám sát (ISR)", "isr", "g07"),
    "00": ("Quản trị hệ thống", "quantri", "g00"),
}
_MAC_DINH = ("", "nguon", "g01")
SO_MAU_AVATAR = 8
_MA_CN = re.compile(r"\b(\d{2}\.\d{2})\b")
_MA_DAU = re.compile(r"^\s*\d{2}\.\d{2}\.?\s*")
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


def the_cd(ho_ten, ma_cd, href: str | None = None) -> Markup:
    """Ô công dân trong bảng: ảnh chữ cái, họ tên đậm, mã công dân nhỏ bên dưới."""
    ten = Markup('<a href="{}">{}</a>').format(href, ho_ten) if href else Markup("<b>{}</b>").format(ho_ten)
    return Markup('<span class="person"><span class="pav {}" aria-hidden="true">{}</span>'
                  '<span class="pn">{}<small>{}</small></span></span>').format(
        mau_avatar(ma_cd), viet_tat(ho_ten), ten, ma_cd)


def lien_ket_cn(ma: str, co_trang) -> Markup:
    """Tên chức năng thay cho mã: có quyền thì là liên kết, không thì chữ đậm."""
    cn = _CN.get(ma)
    if cn is None:
        return Markup(escape(ma))
    if kiemsoat.has(ma) and co_trang(cn.endpoint):
        return Markup('<a class="cn-ref" href="{}">{}</a>').format(url_for(cn.endpoint), cn.ten)
    return Markup('<b class="cn-ref">{}</b>').format(cn.ten)


@pass_context
def f_lien_ket_ma(ctx, text) -> Markup:
    """Đổi mọi mã chức năng trong một đoạn chữ (thông báo máy chủ, mô tả cảnh báo) thành tên chức năng."""
    co_trang = ctx.get("co_trang") or (lambda _e: False)
    an_toan = str(escape(text or ""))
    return Markup(_MA_CN.sub(
        lambda m: str(lien_ket_cn(m.group(1), co_trang)) if m.group(1) in _CN else m.group(1), an_toan))


def f_bo_ma(text) -> str:
    """Bỏ mã chức năng ở đầu tên (dữ liệu QUYEN: "01.01. Lập danh sách…" → "Lập danh sách…")."""
    return _MA_DAU.sub("", str(text or ""))


def init_app(app, co_trang):
    app.jinja_env.filters["lien_ket_ma"] = f_lien_ket_ma
    app.jinja_env.filters["bo_ma"] = f_bo_ma

    @app.context_processor
    def _ctx():
        return {"ic": bieu_tuong, "the_cd": the_cd, "bieu_tuong_nhom": bieu_tuong_nhom, "chu_de_nhom": chu_de_nhom,
                "cn_lk": lambda ma: lien_ket_cn(ma, co_trang), "mau_avatar": mau_avatar}
