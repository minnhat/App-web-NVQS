"""Giai đoạn 6: M03 Xét duyệt tiêu chuẩn nhập ngũ (03.01–03.05) – KS02, KS05, KS06, KS07, KS08."""
import pytest

from backend import core
from conftest import post

DOT = "DOT2027"
N1_URLS = ["/xet-duyet/0301", "/xet-duyet/0303"]
N2_URLS = ["/xet-duyet/0302", "/xet-duyet/0304", "/xet-duyet/0305"]


def _tok(url):
    return f"{url}?dot={DOT}"


@pytest.mark.parametrize("nhom,cam", [("N1", N2_URLS), ("N2", N1_URLS), ("N3", N1_URLS + N2_URLS),
                                      ("N4", N1_URLS + N2_URLS)])
def test_ks02_phan_quyen_m03(as_user, nhom, cam):
    c = as_user(nhom)
    for url in cam:
        assert c.get(url).status_code == 403, (nhom, url)


def test_nhom_duoc_cap_vao_duoc(as_user):
    c = as_user("N1")
    for url in N1_URLS + [u + "?dot=DOT2026" for u in N1_URLS]:
        assert c.get(url).status_code == 200, url
    c = as_user("N2")
    for url in N2_URLS + [u + "?dot=DOT2026" for u in N2_URLS]:
        assert c.get(url).status_code == 200, url


# ---------------------------------------------------------------- 03.01
def _cd_da_dk(conn, n=0):
    return conn.execute("SELECT ma_cd FROM CONGDAN c WHERE tinh_trang='DA_DK' AND NOT EXISTS (SELECT 1 FROM "
                        "DONTAMHOAN d WHERE d.ma_cd=c.ma_cd) ORDER BY ma_cd LIMIT 1 OFFSET ?", (n,)).fetchone()[0]


def _don(c, ma_cd, **kw):
    data = {"dot": DOT, "loai_don": "tam_hoan", "ma_cd": ma_cd, "ma_th": "TH_A", "ngay_don": "2026-12-01",
            "kinh_gui": "Hội đồng NVQS xã", "ly_do": "Là lao động duy nhất (giả lập)",
            "giay_to_kem": "Xác nhận của UBND xã (giả lập)"}
    data.update(kw)
    return post(c, "/xet-duyet/0301", data, token_url=_tok("/xet-duyet/0301"))


# ---------------------------------------------------------------- 03.02, 03.03
def _de_nghi(c, ma_cd, de_nghi="TAM_HOAN", ma_th="TH_A"):
    return post(c, "/xet-duyet/0302", {"dot": DOT, "ma_cd": ma_cd, "de_nghi_hd": de_nghi, "ma_th": ma_th},
                token_url=_tok("/xet-duyet/0302"))


def _qd(c, ma_cd, so_qd="TH-2026/QĐ-UBND", kq="CHAP_THUAN"):
    return post(c, "/xet-duyet/0303", {"dot": DOT, "ma_cd": ma_cd, "so_qd_th_mien": so_qd, "ket_qua": kq},
                token_url=_tok("/xet-duyet/0303"))


# ---------------------------------------------------------------- 03.04
def _chua_ct(conn):
    return conn.execute("SELECT p.ma_cd FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd WHERE p.ma_dot=? "
                        "AND p.kl_so_tuyen='DAT' AND l.kl_chinh_tri IS NULL ORDER BY p.ma_cd", (DOT,)).fetchone()[0]


def _ct(c, ma_cd, **kw):
    data = {"dot": DOT, "ma_cd": ma_cd, "nhan_xet_xa": "Chấp hành tốt pháp luật (giả lập)",
            "nguoi_nhan_xet": "Trưởng Công an xã", "ngay_nhan_xet": "2026-12-02", "kl_chinh_tri": "DAT"}
    data.update(kw)
    return post(c, "/xet-duyet/0304", data, token_url=_tok("/xet-duyet/0304"))


# ---------------------------------------------------------------- 03.05
def _xet(c, hd="xet"):
    return post(c, "/xet-duyet/0305", {"dot": DOT, "hanh_dong": hd}, token_url=_tok("/xet-duyet/0305"))


def test_ks08_trigger_chan_du_dieu_kien_khi_chua_du(conn):
    ma = conn.execute("SELECT p.ma_cd FROM PHIEUSUCKHOE p WHERE p.ma_dot=? AND p.da_chot=0 LIMIT 1",
                      (DOT,)).fetchone()[0]
    with pytest.raises(Exception, match="KS08"):
        conn.execute("INSERT INTO XETDUYET (ma_xd, ma_cd, ma_dot, du_dieu_kien, ma_nd, ten_nd) "
                     "VALUES ('XDX', ?, ?, 1, 'ND02', 'B')", (ma, DOT))


# ---------------------------------------------------------------- hồi quy sau /code-review
