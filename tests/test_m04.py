"""Giai đoạn 7: M04 Gọi nhập ngũ, giao nhận quân (04.01–04.04) – KS02, KS08, KS09, KS10."""
import pytest

import core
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
def test_04_01_chot_quan_so(as_user, conn, da_thong_qua):
    assert len(da_thong_qua) >= 3
    ct, dp = da_thong_qua[:-1], da_thong_qua[-1:]
    c = as_user("N1")
    r = _chot(c, {**{m: "CHINH_THUC" for m in ct}, **{m: "DU_PHONG" for m in dp}})
    assert f"{len(ct)} chính thức, 1 dự phòng" in r.get_data(as_text=True)
    for x in conn.execute("SELECT * FROM XETDUYET WHERE ma_dot=? AND dien_goi IS NOT NULL", (DOT,)):
        assert x["tt_xet_duyet"] == "TINH_PD" and x["so_qd_ds_tinh"] == "DS-2027/QĐ-UBND"
        assert core.xd_dung_ma(conn, x)
    assert conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE bang_tacdong='XETDUYET' AND noidung LIKE "
                        "'%TINH_PD%'").fetchone()[0] == len(da_thong_qua)


def test_ks09_04_01_vuot_chi_tieu(as_user, conn, da_thong_qua):
    conn.execute("UPDATE DOTTUYENQUAN SET chi_tieu=2 WHERE ma_dot=?", (DOT,))
    conn.commit()
    r = _chot(as_user("N1"), {m: "CHINH_THUC" for m in da_thong_qua[:3]})
    assert "vượt chỉ tiêu" in r.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM XETDUYET WHERE ma_dot=? AND dien_goi IS NOT NULL", (DOT,)).fetchone()


def test_ks09_04_01_bat_buoc_so_qd(as_user, da_thong_qua):
    r = _chot(as_user("N1"), {da_thong_qua[0]: "CHINH_THUC"}, so_qd="")
    assert "bắt buộc số quyết định" in r.get_data(as_text=True).lower()


def test_ks09_04_01_chi_chon_nguoi_du_dieu_kien_da_thong_qua(as_user, conn, da_thong_qua):
    khong_du = conn.execute("SELECT ma_cd FROM XETDUYET WHERE ma_dot=? AND du_dieu_kien=0 LIMIT 1",
                            (DOT,)).fetchone()[0]
    r = _chot(as_user("N1"), {khong_du: "CHINH_THUC"})
    assert "không thuộc danh sách đủ điều kiện" in r.get_data(as_text=True)


def test_ks08_04_01_sai_ma_kiem_tra(as_user, conn, da_thong_qua):
    conn.execute("UPDATE XETDUYET SET ly_do_khong_du='sửa trực tiếp' WHERE ma_cd=? AND ma_dot=?",
                 (da_thong_qua[0], DOT))
    conn.commit()
    r = _chot(as_user("N1"), {da_thong_qua[0]: "CHINH_THUC"})
    assert "KS08" in r.get_data(as_text=True)


# ---------------------------------------------------------------- 04.02
def _lenh(c, ds, ngay_ky="2026-12-04", co_mat="2027-02-20T07:00"):
    return post(c, "/goi-nhap-ngu/0402", {"dot": DOT, "ma_cd": ds, "ngay_ky": ngay_ky, "nguoi_ky": "Chủ tịch UBND xã",
                                          "thoi_gian_co_mat": co_mat, "dia_diem": "Sân vận động xã"},
                token_url=_tok("/goi-nhap-ngu/0402"))


@pytest.fixture
def da_chot(as_user, da_thong_qua):
    _chot(as_user("N1"), {**{m: "CHINH_THUC" for m in da_thong_qua[:-1]}, da_thong_qua[-1]: "DU_PHONG"})
    return da_thong_qua[:-1], da_thong_qua[-1]


def test_ks09_04_02_lenh_giao_duoi_15_ngay(as_user, conn, da_chot):
    ct, _ = da_chot
    r = _lenh(as_user("N1"), ct[:1], ngay_ky="2027-02-10", co_mat="2027-02-20T07:00")
    assert "KS09" in r.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM LENHGOI WHERE ma_dot=?", (DOT,)).fetchone()


def test_04_02_lap_lenh_chi_cho_chinh_thuc(as_user, conn, da_chot):
    ct, dp = da_chot
    c = as_user("N1")
    r = _lenh(c, ct + [dp])
    html = r.get_data(as_text=True)
    assert f"Đã lập {len(ct)} lệnh" in html and "không thuộc diện chính thức" in html
    so = conn.execute("SELECT so_lenh FROM LENHGOI WHERE ma_dot=? ORDER BY so_lenh", (DOT,)).fetchall()
    assert len(so) == len(ct) and so[0][0] == "LG2027-001"
    # Không lập trùng; không chốt lại quân số sau khi đã có lệnh
    assert "đã có lệnh gọi" in _lenh(c, ct[:1]).get_data(as_text=True)
    assert "không chốt lại" in _chot(c, {ct[0]: "DU_PHONG"}).get_data(as_text=True)


def test_04_02_co_mat_sau_ngay_giao_quan(as_user, da_chot):
    r = _lenh(as_user("N1"), da_chot[0][:1], co_mat="2027-03-01T07:00")
    assert "không được sau ngày giao quân" in r.get_data(as_text=True)


# ---------------------------------------------------------------- 04.03
def _giao(c, so_lenh, kq="DA_GIAO", ngay="2027-02-20", don_vi="Đơn vị nhận quân (giả lập)"):
    return post(c, "/goi-nhap-ngu/0403", {"dot": DOT, "so_lenh": so_lenh, "kq_giao_nhan": kq,
                                          "ngay_giao_nhan": ngay, "don_vi_nhan": don_vi},
                token_url=_tok("/goi-nhap-ngu/0403"))


def test_04_03_giao_nhan_quan(as_user, conn, da_chot, monkeypatch):
    c = as_user("N1")
    _lenh(c, da_chot[0])
    l1, l2 = conn.execute("SELECT so_lenh, ma_cd FROM LENHGOI WHERE ma_dot=? ORDER BY so_lenh LIMIT 2",
                          (DOT,)).fetchall()
    assert "đã đến ngày giao quân" in _giao(c, l1[0]).get_data(as_text=True)
    monkeypatch.setenv("NVQS_TODAY", "2027-02-20")
    assert "trước thời gian có mặt" in _giao(c, l1[0], ngay="2027-02-01").get_data(as_text=True)
    assert "phải ghi đơn vị" in _giao(c, l1[0], don_vi="").get_data(as_text=True)
    _giao(c, l1[0])
    cd = conn.execute("SELECT * FROM CONGDAN WHERE ma_cd=?", (l1[1],)).fetchone()
    assert cd["tinh_trang"] == "DA_NHAP_NGU" and cd["nam_nhap_ngu"] == 2027
    assert conn.execute("SELECT co_mat FROM LENHGOI WHERE so_lenh=?", (l1[0],)).fetchone()[0] == 1
    _giao(c, l2[0], kq="VANG", don_vi="")
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (l2[1],)).fetchone()[0] == "DA_DK"
    assert "đã có kết quả giao nhận" in _giao(c, l1[0]).get_data(as_text=True)


def test_04_03_lenh_khong_ton_tai(as_user, monkeypatch):
    monkeypatch.setenv("NVQS_TODAY", "2027-02-20")
    assert "Chỉ cập nhật lệnh gọi đã lập" in _giao(as_user("N1"), "LG2027-999").get_data(as_text=True)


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


def test_ks10_04_04_bu_doi(as_user, conn):
    so = _tra_ve_2026(as_user, conn)
    dp = _du_phong_2026(conn)
    c = as_user("N1")
    assert "KS09" in _bu(c, so, dp, co_mat="2026-12-10T07:00").get_data(as_text=True)
    r = _bu(c, so, dp)
    assert "Đã lập 1 lệnh" in r.get_data(as_text=True)
    l = conn.execute("SELECT * FROM LENHGOI WHERE so_lenh_thay=?", (so,)).fetchone()
    assert l["ma_cd"] == dp and l["so_lenh"].startswith("LG2026-")
    assert "chưa được bù" in _bu(c, so, dp).get_data(as_text=True)


def test_ks10_04_04_chi_bu_cho_lenh_tra_ve_bang_du_phong(as_user, conn):
    c = as_user("N1")
    da_giao = conn.execute("SELECT so_lenh FROM LENHGOI WHERE ma_dot='DOT2026' AND kq_giao_nhan='DA_GIAO'").fetchone()[0]
    assert "KS10" in _bu(c, da_giao, _du_phong_2026(conn)).get_data(as_text=True)
    so = _tra_ve_2026(as_user, conn)
    chinh_thuc = conn.execute("SELECT ma_cd FROM XETDUYET WHERE ma_dot='DOT2026' AND dien_goi='CHINH_THUC'"
                              ).fetchone()[0]
    assert "diện dự phòng" in _bu(as_user("N1"), so, chinh_thuc).get_data(as_text=True)


def test_ks10_trigger_chan_so_lenh_thay_sai(conn):
    da_giao = conn.execute("SELECT so_lenh FROM LENHGOI WHERE kq_giao_nhan='DA_GIAO' LIMIT 1").fetchone()[0]
    with pytest.raises(Exception, match="KS10"):
        conn.execute("UPDATE LENHGOI SET so_lenh_thay=? WHERE so_lenh=(SELECT MAX(so_lenh) FROM LENHGOI)", (da_giao,))


def test_04_04_chi_cho_dot_buoc_9(as_user):
    r = post(as_user("N1"), "/goi-nhap-ngu/0404", {"dot": DOT, "so_lenh_thay": "x", "ma_cd": "y"},
             token_url=_tok("/goi-nhap-ngu/0404"))
    assert "đợt vừa giao quân" in r.get_data(as_text=True)


# ---------------------------------------------------------------- hồi quy sau /code-review
def test_ks08_04_02_khong_lap_lenh_khi_sai_ma(as_user, conn, da_chot):
    ct, _ = da_chot
    conn.execute("UPDATE XETDUYET SET ly_do_khong_du='sửa' WHERE ma_cd=? AND ma_dot=?", (ct[0], DOT))
    conn.commit()
    assert "KS08" in _lenh(as_user("N1"), ct[:1]).get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM LENHGOI WHERE ma_cd=? AND ma_dot=?", (ct[0], DOT)).fetchone()


def test_ks08_04_01_chot_lai_khong_ky_lai_dong_bi_sua(as_user, conn, da_chot):
    _, dp = da_chot
    conn.execute("UPDATE XETDUYET SET ly_do_khong_du='sửa' WHERE ma_cd=? AND ma_dot=?", (dp, DOT))
    conn.commit()
    r = _chot(as_user("N1"), {m: "CHINH_THUC" for m in da_chot[0]})
    assert "KS08" in r.get_data(as_text=True)


def test_04_03_khong_giao_cong_dan_da_tam_hoan(as_user, conn, da_chot, monkeypatch):
    c = as_user("N1")
    _lenh(c, da_chot[0][:1])
    so, ma = conn.execute("SELECT so_lenh, ma_cd FROM LENHGOI WHERE ma_dot=?", (DOT,)).fetchone()
    conn.execute("UPDATE CONGDAN SET tinh_trang='TAM_HOAN' WHERE ma_cd=?", (ma,))
    conn.commit()
    monkeypatch.setenv("NVQS_TODAY", "2027-02-20")
    assert "không ghi đã giao quân" in _giao(c, so).get_data(as_text=True)


def test_04_03_chi_dot_da_den_ngay_giao_quan(as_user, conn):
    so = conn.execute("SELECT so_lenh FROM LENHGOI WHERE ma_dot='DOT2025' LIMIT 1").fetchone()[0]
    r = post(as_user("N1"), "/goi-nhap-ngu/0403", {"dot": "DOT2025", "so_lenh": so, "kq_giao_nhan": "DA_GIAO",
                                                   "ngay_giao_nhan": "2025-02-20", "don_vi_nhan": "x"},
             token_url="/goi-nhap-ngu/0403?dot=DOT2025")
    assert "đã đến ngày giao quân" in r.get_data(as_text=True)


def test_04_02_chua_chon_ai(as_user, da_chot):
    assert "Chưa chọn công dân nào" in _lenh(as_user("N1"), [], co_mat="").get_data(as_text=True)
