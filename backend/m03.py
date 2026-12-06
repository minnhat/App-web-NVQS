"""M03 – Xét duyệt tiêu chuẩn nhập ngũ (bước 4, 5): 03.01 – 03.05. KS05, KS06, KS07, KS08, KS11."""
from __future__ import annotations
from flask import Blueprint
from backend.chungtu import receive
from backend.kiemsoat import need
bp = Blueprint("m03", __name__, url_prefix="/xet-duyet")


@bp.route("/0301", methods=["GET", "POST"])
@need("03.01")
def f0301():
    return receive("0301")


@bp.route("/0302", methods=["GET", "POST"])
@need("03.02")
def f0302():
    return receive("0302")


@bp.route("/0303", methods=["GET", "POST"])
@need("03.03")
def f0303():
    return receive("0303")


@bp.route("/0304", methods=["GET", "POST"])
@need("03.04")
def f0304():
    return receive("0304")


@bp.route("/0305", methods=["GET", "POST"])
@need("03.05")
def f0305():
    return receive("0305")
