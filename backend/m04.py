"""M04 – Gọi nhập ngũ, giao nhận quân (bước 6 – 9): 04.04.01 – 04.04.03 (lệnh bổ sung thuộc 04.04.02). KS08, KS09, KS10, KS11."""
from __future__ import annotations
from flask import Blueprint
from backend.chungtu import receive
from backend.kiemsoat import need
bp = Blueprint("m04", __name__, url_prefix="/goi-nhap-ngu")


@bp.route("/0401", methods=["GET", "POST"])
@need("04.04.01")
def f0401():
    return receive("0401")


@bp.route("/0402", methods=["GET", "POST"])
@need("04.04.02")
def f0402():
    return receive("0402")


@bp.route("/0403", methods=["GET", "POST"])
@need("04.04.03")
def f0403():
    return receive("0403")


@bp.route("/0404", methods=["GET", "POST"])
@need("04.04.02")
def f0404():
    """Lệnh gọi bổ sung thay người bị trả về: một phần của 04.04.02 Quản lý lệnh gọi nhập ngũ (Bảng 2.2)."""
    return receive("0404")
