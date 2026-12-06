"""Giai đoạn 7: M04 Gọi nhập ngũ, giao nhận quân (04.01–04.04) – KS02, KS08, KS09, KS10."""
import pytest

from backend import core
from conftest import post

DOT = "DOT2027"
URLS = ["/goi-nhap-ngu/0401", "/goi-nhap-ngu/0402", "/goi-nhap-ngu/0403", "/goi-nhap-ngu/0404"]


def _tok(url, dot=DOT):
    return f"{url}?dot={dot}"


@pytest.mark.parametrize("nhom", ["N2", "N3", "N4"])
def test_ks02_chi_n1_vao_m04(as_user, nhom):
    c = as_user(nhom)
    for url in URLS:
        assert c.get(url).status_code == 403, (nhom, url)


def test_n1_vao_duoc_m04(as_user):
    c = as_user("N1")
    for url in URLS + [u + "?dot=DOT2026" for u in URLS]:
        assert c.get(url).status_code == 200, url


@pytest.fixture
def da_thong_qua(as_user, conn):
    """Hội đồng đã xét và thông qua kết quả đợt 2027 (03.05). Trả về danh sách người đủ điều kiện."""
    c = as_user("N2")
    for hd in ("xet", "thong_qua"):
        post(c, "/xet-duyet/0305", {"dot": DOT, "hanh_dong": hd}, token_url=_tok("/xet-duyet/0305"))
    return [r[0] for r in conn.execute("SELECT ma_cd FROM XETDUYET WHERE ma_dot=? AND du_dieu_kien=1 "
                                       "AND tt_xet_duyet='HD_THONG_QUA' ORDER BY ma_cd", (DOT,))]


def _chot(c, dien: dict, so_qd="DS-2027/QĐ-UBND"):
    data = {"dot": DOT, "so_qd_ds_tinh": so_qd, **{f"dien_{k}": v for k, v in dien.items()}}
    return post(c, "/goi-nhap-ngu/0401", data, token_url=_tok("/goi-nhap-ngu/0401"))


# ---------------------------------------------------------------- 04.01


# ---------------------------------------------------------------- 04.02
def _lenh(c, ds, ngay_ky="2026-12-04", co_mat="2027-02-20T07:00"):
    return post(c, "/goi-nhap-ngu/0402", {"dot": DOT, "ma_cd": ds, "ngay_ky": ngay_ky, "nguoi_ky": "Chủ tịch UBND xã",
                                          "thoi_gian_co_mat": co_mat, "dia_diem": "Sân vận động xã"},
                token_url=_tok("/goi-nhap-ngu/0402"))


@pytest.fixture
def da_chot(as_user, da_thong_qua):
    _chot(as_user("N1"), {**{m: "CHINH_THUC" for m in da_thong_qua[:-1]}, da_thong_qua[-1]: "DU_PHONG"})
    return da_thong_qua[:-1], da_thong_qua[-1]


# ---------------------------------------------------------------- 04.03
def _giao(c, so_lenh, kq="DA_GIAO", ngay="2027-02-20", don_vi="Đơn vị nhận quân (giả lập)"):
    return post(c, "/goi-nhap-ngu/0403", {"dot": DOT, "so_lenh": so_lenh, "kq_giao_nhan": kq,
                                          "ngay_giao_nhan": ngay, "don_vi_nhan": don_vi},
                token_url=_tok("/goi-nhap-ngu/0403"))


# ---------------------------------------------------------------- 04.04
def _bu(c, thay, ma_cd, co_mat="2026-12-20T07:00"):
    return post(c, "/goi-nhap-ngu/0404", {"dot": "DOT2026", "so_lenh_thay": thay, "ma_cd": ma_cd,
                                          "ngay_ky": "2026-12-04", "thoi_gian_co_mat": co_mat,
                                          "dia_diem": "Điểm giao nhận quân"}, token_url=_tok("/goi-nhap-ngu/0404", "DOT2026"))


def _tra_ve_2026(as_user, conn):
    so = conn.execute("SELECT l.so_lenh FROM LENHGOI l JOIN PHIEUSUCKHOE p ON p.ma_cd=l.ma_cd AND p.ma_dot=l.ma_dot "
                      "WHERE l.ma_dot='DOT2026' AND l.kq_giao_nhan='DA_GIAO' AND p.kq_phuc_tra IS NULL").fetchone()[0]
    post(as_user("N3"), "/suc-khoe/0205", {"dot": "DOT2026", "so_lenh": so, "kq_phuc_tra": "TRA_VE", "ly_do": "x"},
         token_url="/suc-khoe/0205?dot=DOT2026")
    return so


def _du_phong_2026(conn):
    return conn.execute("SELECT x.ma_cd FROM XETDUYET x JOIN CONGDAN c ON c.ma_cd=x.ma_cd WHERE x.ma_dot='DOT2026' "
                        "AND x.dien_goi='DU_PHONG' AND c.tinh_trang='DA_DK' AND NOT EXISTS (SELECT 1 FROM LENHGOI l "
                        "WHERE l.ma_cd=x.ma_cd AND l.ma_dot=x.ma_dot)").fetchone()[0]


def test_ks10_trigger_chan_so_lenh_thay_sai(conn):
    da_giao = conn.execute("SELECT so_lenh FROM LENHGOI WHERE kq_giao_nhan='DA_GIAO' LIMIT 1").fetchone()[0]
    with pytest.raises(Exception, match="KS10"):
        conn.execute("UPDATE LENHGOI SET so_lenh_thay=? WHERE so_lenh=(SELECT MAX(so_lenh) FROM LENHGOI)", (da_giao,))


# ---------------------------------------------------------------- hồi quy sau /code-review
