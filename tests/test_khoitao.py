"""Giai đoạn 1: kiểm tra môi trường và khung thư mục theo Bảng 5.2."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_python_toi_thieu_3_10():
    assert sys.version_info >= (3, 10)


def test_thu_vien_bat_buoc_co_san():
    import flask  # noqa: F401
    import flask_wtf  # noqa: F401


def test_khung_thu_muc():
    for ten in ("frontend/templates", "frontend/static", "backend", "database", "tests"):
        assert (ROOT / ten).is_dir(), ten


def test_tep_theo_bang_5_2():
    """Bảng 5.2: các tệp chính đặt ở thư mục gốc; kiểm thử quyền và luồng ở tests/smoke.py, tests/flow.py."""
    for ten in ("gen_schema.py", "schema.sql", "core.py", "rights.py", "app.py", "views.py", "seed.py",
                "tests/smoke.py", "tests/flow.py"):
        assert (ROOT / ten).is_file(), ten
