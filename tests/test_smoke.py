"""Giai đoạn 11: kiểm thử khói – quyền 4 nhóm N1 – N4 trên mọi route (KS02, Bảng 4.8, mục 6.2.4, 6.4.4).

Với mỗi nhóm và mỗi chức năng trong rights.CHUC_NANG: GET/POST được cấp → không 403, không 500;
không được cấp → 403 và không ghi gì vào CSDL. Menu chỉ hiện chức năng được cấp. Chưa đăng nhập → về trang đăng nhập.
"""
import re

import pytest

from backend import rights
from conftest import TAI_KHOAN, csrf_token

NHOM = list(TAI_KHOAN)


def _url(app, cn):
    with app.test_request_context():
        from flask import url_for
        return url_for(cn.endpoint)


def _duoc(nhom, cn):
    return cn.ma_quyen in rights.PHANQUYEN_MAC_DINH[nhom]


# Cột thay đổi do chính việc đăng nhập (KS01), không phải do chức năng nghiệp vụ
COT_DANG_NHAP = {"solansai", "tg_khoa"}


def _so_ban_ghi(conn):
    """Ảnh chụp toàn bộ nội dung các bảng (không chỉ số dòng) để phát hiện cả UPDATE lọt qua."""
    bang = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' "
                                       "AND name NOT LIKE 'sqlite_%' AND name <> 'NHATKY_DANGNHAP'")]
    anh = {}
    for b in bang:  # tên bảng, cột lấy từ sqlite_master, không phải dữ liệu người dùng
        cot = [r[1] for r in conn.execute(f'PRAGMA table_info("{b}")') if r[1] not in COT_DANG_NHAP]
        sql = f'SELECT {", ".join(chr(34) + c + chr(34) for c in cot)} FROM "{b}" ORDER BY 1'
        anh[b] = hash(tuple(tuple(r) for r in conn.execute(sql)))
    return anh


def test_du_32_chuc_nang_co_route(app):
    assert len(rights.CHUC_NANG) == 32
    for cn in rights.CHUC_NANG:
        assert cn.endpoint in app.view_functions, cn.ma


@pytest.mark.parametrize("nhom", NHOM)
def test_get_moi_route_theo_quyen(app, as_user, nhom):
    c = as_user(nhom)
    for cn in rights.CHUC_NANG:
        r = c.get(_url(app, cn))
        if _duoc(nhom, cn):
            assert r.status_code == 200, (nhom, cn.ma, r.status_code)
            current = rf'data-ma="{re.escape(cn.ma)}"\s+aria-current="page"'
            assert re.search(current, r.get_data(as_text=True)), (nhom, cn.ma)
        else:
            assert r.status_code == 403, (nhom, cn.ma, r.status_code)


@pytest.mark.parametrize("nhom", NHOM)
def test_post_khong_quyen_bi_chan_khong_ghi(app, as_user, conn, nhom):
    c = as_user(nhom)
    token = csrf_token(c, "/")
    truoc = _so_ban_ghi(conn)
    for cn in rights.CHUC_NANG:
        if _duoc(nhom, cn):
            continue
        r = c.post(_url(app, cn), data={"csrf_token": token, "hanh_dong": "xet", "dot": "DOT2027", "ma_cd": "CD0001"})
        assert r.status_code in (403, 405), (nhom, cn.ma)   # 405: trang chỉ xem (GET)
    assert _so_ban_ghi(conn) == truoc


@pytest.mark.parametrize("nhom", NHOM)
def test_post_co_quyen_khong_loi_500(app, as_user, nhom):
    """Form rỗng gửi tới chức năng được cấp: phải báo lỗi nhập liệu hoặc chuyển trang, không lỗi máy chủ."""
    c = as_user(nhom)
    token = csrf_token(c, "/")
    for cn in rights.CHUC_NANG:
        if _duoc(nhom, cn):
            r = c.post(_url(app, cn), data={"csrf_token": token})
            assert r.status_code < 500, (nhom, cn.ma, r.status_code)


@pytest.mark.parametrize("nhom", NHOM)
def test_menu_chi_hien_chuc_nang_duoc_cap(as_user, nhom):
    html = as_user(nhom).get("/").get_data(as_text=True)
    menu = set(re.findall(r'class="menu-item[^"]*" href="[^"]*" data-ma="(\d\d\.\d\d(?:\.\d\d)?)"', html))
    assert menu == {cn.ma for cn in rights.CHUC_NANG if _duoc(nhom, cn)}


@pytest.mark.parametrize("nhom,ma", [("N1", 200), ("N2", 200), ("N3", 200), ("N4", 403)])
def test_tra_cuu_ho_so_qhs(as_user, nhom, ma):
    c = as_user(nhom)
    assert c.get("/ho-so").status_code == ma
    assert c.get("/ho-so/CD0001").status_code == ma


def test_chua_dang_nhap_moi_route_ve_dang_nhap(app, client):
    urls = [_url(app, cn) for cn in rights.CHUC_NANG] + ["/", "/ho-so", "/in/mb04/CD0001", "/doi-mat-khau"]
    for u in urls:
        r = client.get(u)
        assert r.status_code == 302 and "/dang-nhap" in r.headers["Location"], u


def test_csrf_post_thieu_token_bi_tu_choi(as_user, conn):
    c = as_user("N1")
    truoc = _so_ban_ghi(conn)
    r = c.post("/nguon/0101", data={"ho_ten": "Không Token", "ngay_sinh": "2009-01-01", "so_cccd": "099209111111"})
    assert r.status_code == 400 and _so_ban_ghi(conn) == truoc


@pytest.mark.parametrize("nhom", NHOM)
def test_dang_nhap_4_tai_khoan_trang_chu(as_user, nhom):
    r = as_user(nhom).get("/")
    assert r.status_code == 200 and "Đăng xuất" in r.get_data(as_text=True)
