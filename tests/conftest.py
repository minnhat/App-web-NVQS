"""Cấu hình pytest dùng chung: CSDL giả lập tạm, ngày nghiệp vụ cố định 04/12/2026."""
import os
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Ngày nghiệp vụ trùng ngày chụp màn hình trong báo cáo; khóa bí mật chỉ dùng khi test.
os.environ["NVQS_TODAY"] = "2026-12-04"
os.environ["NVQS_SECRET"] = "khoa-chi-dung-cho-kiem-thu"

from backend import core  # noqa: E402
from database import seed  # noqa: E402

MAT_KHAU = seed.MAT_KHAU_THU
TAI_KHOAN = {"N1": "troly", "N2": "hoidong", "N3": "yte", "N4": "quantri"}


@pytest.fixture(scope="session")
def mau_db(tmp_path_factory):
    """CSDL giả lập tạo một lần cho cả phiên test, mỗi test chép ra bản riêng."""
    path = tmp_path_factory.mktemp("mau") / "mau.db"
    seed.seed(path, csv_path=tmp_path_factory.mktemp("csv") / "dan_cu.csv").close()
    return path


@pytest.fixture
def db_path(mau_db, tmp_path, monkeypatch):
    path = tmp_path / "nvqs.db"
    shutil.copy(mau_db, path)
    monkeypatch.setenv("NVQS_DB", str(path))
    return path


@pytest.fixture
def conn(db_path):
    c = core.connect(db_path)
    yield c
    c.close()


@pytest.fixture
def app(db_path, tmp_path):
    from app import create_app
    application = create_app({"TESTING": True, "DATABASE": str(db_path),
                              "BACKUP_DIR": str(tmp_path / "backups")})
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def csrf_token(client, url="/dang-nhap"):
    html = client.get(url).get_data(as_text=True)
    m = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    return m.group(1) if m else ""


def post(client, url, data, follow=True, token_url=None):
    """Gửi form kèm CSRF token lấy từ chính trang đó (hoặc token_url)."""
    payload = dict(data)
    payload["csrf_token"] = csrf_token(client, token_url or url)
    return client.post(url, data=payload, follow_redirects=follow)


def login(client, nhom_or_user, password=MAT_KHAU):
    user = TAI_KHOAN.get(nhom_or_user, nhom_or_user)
    return post(client, "/dang-nhap", {"tendangnhap": user, "matkhau": password})


def logout(client):
    return post(client, "/dang-xuat", {}, token_url="/dang-nhap")


@pytest.fixture
def as_user(client):
    def _login(nhom):
        logout(client)
        r = login(client, nhom)
        assert r.status_code == 200
        return client
    return _login
