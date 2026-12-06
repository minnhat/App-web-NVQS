"""Giai đoạn 4: M01 Quản lý nguồn nhập ngũ (01.01–01.05) – KS02, KS03, KS09, Điều 13–19, 30."""
import pytest

from conftest import post

URLS = ["/nguon/0101", "/nguon/0102", "/nguon/0103", "/nguon/0104", "/nguon/0105"]
CCCD_MOI = "099988877701"


def _cd_moi(**kw):
    data = {"ho_ten": "Công Dân Thử", "ngay_sinh": "2009-06-15", "so_cccd": CCCD_MOI, "ma_thon": "T01",
            "noi_thuong_tru": "Thôn Đông, xã giả lập", "trinh_do_vh": "12/12", "ma_th": ""}
    data.update(kw)
    return data


def _so_log(conn, bang, hanhdong):
    return conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE bang_tacdong=? AND hanhdong=?",
                        (bang, hanhdong)).fetchone()[0]


def _them(c, conn, **kw):
    post(c, "/nguon/0101", _cd_moi(**kw))
    return conn.execute("SELECT * FROM CONGDAN WHERE so_cccd=?", (kw.get("so_cccd", CCCD_MOI),)).fetchone()


@pytest.mark.parametrize("nhom", ["N2", "N3", "N4"])
def test_ks02_nhom_khac_khong_vao_m01(as_user, nhom):
    c = as_user(nhom)
    for url in URLS:
        assert c.get(url).status_code == 403, (nhom, url)


def test_n1_vao_duoc_moi_trang_m01(as_user):
    c = as_user("N1")
    for url in URLS + ["/nguon/0103?ma_cd=CD0132", "/nguon/0103?ma_cd=CD0001", "/nguon/0105?dot=DOT2026"]:
        assert c.get(url).status_code == 200, url


@pytest.mark.parametrize("cccd", ["12345", "12345678901a", "１２３４５６７８９０１２"])
def test_ks03_cccd_sai_dinh_dang(as_user, conn, cccd):
    r = post(as_user("N1"), "/nguon/0101", _cd_moi(so_cccd=cccd))
    assert "Số CCCD phải gồm đúng 12 chữ số" in r.get_data(as_text=True)
    assert conn.execute("SELECT COUNT(*) FROM CONGDAN").fetchone()[0] == 138


def test_ks03_cccd_trung(as_user, conn):
    cccd = conn.execute("SELECT so_cccd FROM CONGDAN WHERE ma_cd='CD0001'").fetchone()[0]
    r = post(as_user("N1"), "/nguon/0101", _cd_moi(so_cccd=cccd))
    assert "đã có trong hồ sơ" in r.get_data(as_text=True)


def _giay(c, ma_cd, ngay_ky="2026-12-04", co_mat="2026-12-20T07:30"):
    return post(c, "/nguon/0102", {"ma_cd": ma_cd, "ngay_ky": ngay_ky, "nguoi_ky": "Chỉ huy trưởng",
                                   "thoi_gian_co_mat": co_mat, "dia_diem": "Trụ sở Ban CHQS xã"})


def _dang_ky(c, ma_cd, cd, **kw):
    data = {"ma_cd": ma_cd, "ho_ten": cd["ho_ten"], "ngay_sinh": cd["ngay_sinh"], "so_cccd": cd["so_cccd"],
            "noi_thuong_tru": cd["noi_thuong_tru"], "trinh_do_vh": "12/12", "dan_toc": "Kinh",
            "qua_trinh_ban_than": "2015–2026: học phổ thông tại xã.",
            "tn1_ho_ten": "Người Cha Thử", "tn1_quan_he": "Bố", "tn1_nam_sinh": "1975"}
    data.update(kw)
    return post(c, "/nguon/0103", data, token_url=f"/nguon/0103?ma_cd={ma_cd}")


def _ma_co_gcn(conn, tinh_trang="DA_DK"):
    return conn.execute("SELECT c.ma_cd FROM CONGDAN c JOIN GIAYCHUNGNHAN g ON g.ma_cd=c.ma_cd "
                        "WHERE c.tinh_trang=? LIMIT 1", (tinh_trang,)).fetchone()[0]
