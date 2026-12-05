"""Giai đoạn 6: M03 Xét duyệt tiêu chuẩn nhập ngũ (03.01–03.05) – KS02, KS05, KS06, KS07, KS08."""
import pytest

import core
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


def test_ks05_03_01_bat_buoc_giay_to(as_user, conn):
    ma = _cd_da_dk(conn)
    r = _don(as_user("N1"), ma, giay_to_kem="")
    assert "KS05" in r.get_data(as_text=True) and "giấy tờ chứng minh" in r.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM DONTAMHOAN WHERE ma_cd=?", (ma,)).fetchone()


def test_ks05_03_01_truong_hop_ngoai_danh_muc(as_user, conn):
    r = _don(as_user("N1"), _cd_da_dk(conn), ma_th="MG_A")
    assert "thuộc một trường hợp trong danh mục" in r.get_data(as_text=True)


def test_03_01_tiep_nhan_don_tam_hoan(as_user, conn):
    c = as_user("N1")
    ma = _cd_da_dk(conn)
    assert "Đã tiếp nhận đơn xin tạm hoãn của" in _don(c, ma).get_data(as_text=True)
    don = conn.execute("SELECT * FROM DONTAMHOAN WHERE ma_cd=?", (ma,)).fetchone()
    assert don["ma_th"] == "TH_A" and don["ma_nd"] == "ND01"
    assert "đã có đơn xin tạm hoãn" in _don(c, ma).get_data(as_text=True)


def test_03_01_khong_nhan_don_cong_dan_tam_hoan(as_user, conn):
    ma = conn.execute("SELECT ma_cd FROM CONGDAN WHERE tinh_trang='TAM_HOAN' LIMIT 1").fetchone()[0]
    assert "đã đăng ký NVQS, chưa tạm hoãn" in _don(as_user("N1"), ma).get_data(as_text=True)


def test_03_01_don_tinh_nguyen(as_user, conn):
    ma = _cd_da_dk(conn)
    r = post(as_user("N1"), "/xet-duyet/0301", {"dot": DOT, "loai_don": "tinh_nguyen", "ma_cd": ma,
                                                "ngay_don": "2026-12-01"}, token_url=_tok("/xet-duyet/0301"))
    assert "giữ trong diện tuyển chọn" in r.get_data(as_text=True)
    assert conn.execute("SELECT ma_don FROM DONTINHNGUYEN WHERE ma_cd=?", (ma,)).fetchone()[0].startswith("DTN")


# ---------------------------------------------------------------- 03.02, 03.03
def _de_nghi(c, ma_cd, de_nghi="TAM_HOAN", ma_th="TH_A"):
    return post(c, "/xet-duyet/0302", {"dot": DOT, "ma_cd": ma_cd, "de_nghi_hd": de_nghi, "ma_th": ma_th},
                token_url=_tok("/xet-duyet/0302"))


def _qd(c, ma_cd, so_qd="TH-2026/QĐ-UBND", kq="CHAP_THUAN"):
    return post(c, "/xet-duyet/0303", {"dot": DOT, "ma_cd": ma_cd, "so_qd_th_mien": so_qd, "ket_qua": kq},
                token_url=_tok("/xet-duyet/0303"))


def test_ks05_luong_tam_hoan_de_nghi_roi_quyet_dinh(as_user, conn):
    ma = _cd_da_dk(conn)
    _don(as_user("N1"), ma)
    # Cấp tỉnh chưa thể quyết định khi Hội đồng chưa đề nghị
    assert "chỉ ghi quyết định cho đề nghị" in _qd(as_user("N1"), ma).get_data(as_text=True).lower()
    r = _de_nghi(as_user("N2"), ma)
    assert "Đã ghi đề nghị tạm hoãn" in r.get_data(as_text=True)
    x = conn.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (ma, DOT)).fetchone()
    assert x["tt_tam_hoan"] == "HD_DE_NGHI" and x["ma_xd"] == f"XD2027{ma[2:]}"
    c = as_user("N1")
    assert "Bắt buộc số quyết định" in _qd(c, ma, so_qd="").get_data(as_text=True)
    _qd(c, ma)
    x = conn.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (ma, DOT)).fetchone()
    assert x["tt_tam_hoan"] == "TINH_QD" and x["so_qd_th_mien"] == "TH-2026/QĐ-UBND"
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma,)).fetchone()[0] == "TAM_HOAN"
    assert "cấp tỉnh đã quyết định" in _de_nghi(as_user("N2"), ma, "MIEN", "MG_A").get_data(as_text=True).lower()


def test_03_02_mien_tu_so_tuyen(as_user, conn):
    ma = conn.execute("SELECT ma_cd FROM PHIEUSUCKHOE WHERE ma_dot=? AND kl_so_tuyen='MIEN' LIMIT 1",
                      (DOT,)).fetchone()[0]
    c = as_user("N2")
    assert "không khớp loại đề nghị" in _de_nghi(c, ma, "MIEN", "TH_A").get_data(as_text=True)
    _de_nghi(c, ma, "MIEN", "MG_A")
    _qd(as_user("N1"), ma, "MG-2026/QĐ")
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma,)).fetchone()[0] == "MIEN"


def test_03_02_khong_co_nguon_bi_chan(as_user, conn):
    r = _de_nghi(as_user("N2"), _cd_da_dk(conn, 3))
    assert "không có đơn tạm hoãn" in r.get_data(as_text=True)


def test_03_02_tinh_nguyen_giu_trong_dien(as_user, conn):
    ma = _cd_da_dk(conn)
    _don(as_user("N1"), ma)
    conn.execute("INSERT INTO DONTINHNGUYEN VALUES ('DTN9999',?,?,'2026-12-01','HĐ',NULL,NULL,'ND01','A')", (ma, DOT))
    conn.commit()
    assert "đơn tình nguyện" in _de_nghi(as_user("N2"), ma).get_data(as_text=True)


def test_03_03_khong_chap_thuan(as_user, conn):
    ma = _cd_da_dk(conn)
    _don(as_user("N1"), ma)
    _de_nghi(as_user("N2"), ma)
    r = _qd(as_user("N1"), ma, "", "KHONG")
    assert "không chấp thuận" in r.get_data(as_text=True)
    assert conn.execute("SELECT tt_tam_hoan FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (ma, DOT)).fetchone()[0] is None
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma,)).fetchone()[0] == "DA_DK"


# ---------------------------------------------------------------- 03.04
def _chua_ct(conn):
    return conn.execute("SELECT p.ma_cd FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd WHERE p.ma_dot=? "
                        "AND p.kl_so_tuyen='DAT' AND l.kl_chinh_tri IS NULL ORDER BY p.ma_cd", (DOT,)).fetchone()[0]


def _ct(c, ma_cd, **kw):
    data = {"dot": DOT, "ma_cd": ma_cd, "nhan_xet_xa": "Chấp hành tốt pháp luật (giả lập)",
            "nguoi_nhan_xet": "Trưởng Công an xã", "ngay_nhan_xet": "2026-12-02", "kl_chinh_tri": "DAT"}
    data.update(kw)
    return post(c, "/xet-duyet/0304", data, token_url=_tok("/xet-duyet/0304"))


@pytest.mark.parametrize("kw", [{"nhan_xet_xa": ""}, {"nguoi_nhan_xet": ""}])
def test_ks07_thieu_nhan_xet_hoac_nguoi_ky(as_user, conn, kw):
    ma = _chua_ct(conn)
    r = _ct(as_user("N2"), ma, **kw)
    assert "Phải nhập nhận xét mục IV và người ký nhận xét (Trưởng Công an cấp xã)." in r.get_data(as_text=True)
    assert 'data-ks="KS07"' in r.get_data(as_text=True)
    assert conn.execute("SELECT kl_chinh_tri FROM LYLICH WHERE ma_cd=?", (ma,)).fetchone()[0] is None


def test_03_04_ghi_ket_luan_va_nhat_ky(as_user, conn):
    ma = _chua_ct(conn)
    c = as_user("N2")
    _ct(c, ma)
    ll = conn.execute("SELECT * FROM LYLICH WHERE ma_cd=?", (ma,)).fetchone()
    assert ll["kl_chinh_tri"] == "DAT" and ll["ma_nd_xm"] == "ND02"
    _ct(c, ma, kl_chinh_tri="KHONG_DAT", nhan_xet_xa="Đang bị điều tra (giả lập)")
    log = conn.execute("SELECT noidung FROM NHATKY_HOATDONG WHERE bang_tacdong='LYLICH' ORDER BY ma_hoatdong DESC"
                       ).fetchone()[0]
    assert '"kl_chinh_tri": "DAT"' in log and '"kl_chinh_tri": "KHONG_DAT"' in log


def test_03_04_chi_xac_minh_nguoi_dat_so_tuyen(as_user, conn):
    ma = conn.execute("SELECT ma_cd FROM PHIEUSUCKHOE WHERE ma_dot=? AND kl_so_tuyen='KHONG_DAT' LIMIT 1",
                      (DOT,)).fetchone()[0]
    assert "Chỉ xác minh công dân đạt sơ tuyển" in _ct(as_user("N2"), ma).get_data(as_text=True)


# ---------------------------------------------------------------- 03.05
def _xet(c, hd="xet"):
    return post(c, "/xet-duyet/0305", {"dot": DOT, "hanh_dong": hd}, token_url=_tok("/xet-duyet/0305"))


def test_ks08_03_05_xet_6_dieu_kien_va_ly_do(as_user, conn):
    r = _xet(as_user("N2"))
    assert "Đã xét 77 công dân" in r.get_data(as_text=True)
    rows = conn.execute("SELECT x.*, p.da_chot, p.phan_loai_sk, l.kl_chinh_tri FROM XETDUYET x "
                        "JOIN PHIEUSUCKHOE p ON p.ma_cd=x.ma_cd AND p.ma_dot=x.ma_dot JOIN LYLICH l ON l.ma_cd=x.ma_cd "
                        "WHERE x.ma_dot=? AND x.du_dieu_kien IS NOT NULL", (DOT,)).fetchall()
    for x in rows:
        kl = conn.execute("SELECT kl_chinh_tri FROM LYLICH WHERE ma_cd=? AND ngay_nhan_xet >= '2026-01-01'",
                          (x["ma_cd"],)).fetchone()
        du = x["da_chot"] == 1 and x["phan_loai_sk"] <= 3 and kl is not None and kl[0] == "DAT"
        assert x["du_dieu_kien"] == int(du), x["ma_cd"]
        assert (x["ly_do_khong_du"] is None) == du
        assert x["tt_xet_duyet"] == "DU_THAO" and core.xd_dung_ma(conn, x)
    ly_do = " ".join(x["ly_do_khong_du"] or "" for x in rows)
    assert "Chưa có kết quả khám đã chốt – bước 3" in ly_do and "Chưa có kết quả xác minh chính trị – bước 4" in ly_do


def test_ks06_03_05_sai_ma_kiem_tra_khong_du(as_user, conn):
    ma = conn.execute("SELECT p.ma_phieu, p.ma_cd FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd WHERE "
                      "p.ma_dot=? AND p.da_chot=1 AND l.kl_chinh_tri='DAT' AND p.phan_loai_sk<=3 LIMIT 1",
                      (DOT,)).fetchone()
    conn.execute("DROP TRIGGER trg_phieusk_chot")
    conn.execute("UPDATE PHIEUSUCKHOE SET chieu_cao=chieu_cao+1 WHERE ma_phieu=?", (ma["ma_phieu"],))
    conn.commit()
    _xet(as_user("N2"))
    x = conn.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (ma["ma_cd"], DOT)).fetchone()
    assert x["du_dieu_kien"] == 0 and "Mã kiểm tra" in x["ly_do_khong_du"]


def test_03_05_tam_hoan_dang_cho_khong_du(as_user, conn):
    ma = conn.execute("SELECT p.ma_cd FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd WHERE p.ma_dot=? "
                      "AND p.da_chot=1 AND l.kl_chinh_tri='DAT' AND p.phan_loai_sk<=3 LIMIT 1", (DOT,)).fetchone()[0]
    _don(as_user("N1"), ma)
    _de_nghi(as_user("N2"), ma)
    _xet(as_user("N2"))
    x = conn.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (ma, DOT)).fetchone()
    assert x["du_dieu_kien"] == 0 and "chờ quyết định tạm hoãn" in x["ly_do_khong_du"]


def test_ks08_03_05_thong_qua_va_khoa(as_user, conn):
    c = as_user("N2")
    assert "Chưa có kết quả dự thảo" in _xet(c, "thong_qua").get_data(as_text=True)
    _xet(c)
    r = _xet(c, "thong_qua")
    assert "Hội đồng đã thông qua 77" in r.get_data(as_text=True)
    assert conn.execute("SELECT COUNT(*) FROM XETDUYET WHERE ma_dot=? AND tt_xet_duyet='HD_THONG_QUA'",
                        (DOT,)).fetchone()[0] == 77
    for x in conn.execute("SELECT * FROM XETDUYET WHERE ma_dot=? AND tt_xet_duyet='HD_THONG_QUA'", (DOT,)):
        assert core.xd_dung_ma(conn, x)
    # Sau khi thông qua: xét lại bỏ qua; không sửa kết luận chính trị
    so_du = conn.execute("SELECT COUNT(*) FROM XETDUYET WHERE ma_dot=? AND du_dieu_kien=1", (DOT,)).fetchone()[0]
    assert so_du > 0 and f"Bỏ qua {so_du} kết quả" in _xet(c).get_data(as_text=True)
    ma = conn.execute("SELECT ma_cd FROM XETDUYET WHERE ma_dot=? AND du_dieu_kien=1 LIMIT 1", (DOT,)).fetchone()[0]
    assert "không sửa kết luận chính trị" in _ct(c, ma, kl_chinh_tri="KHONG_DAT").get_data(as_text=True)


def test_ks08_trigger_chan_du_dieu_kien_khi_chua_du(conn):
    ma = conn.execute("SELECT p.ma_cd FROM PHIEUSUCKHOE p WHERE p.ma_dot=? AND p.da_chot=0 LIMIT 1",
                      (DOT,)).fetchone()[0]
    with pytest.raises(Exception, match="KS08"):
        conn.execute("INSERT INTO XETDUYET (ma_xd, ma_cd, ma_dot, du_dieu_kien, ma_nd, ten_nd) "
                     "VALUES ('XDX', ?, ?, 1, 'ND02', 'B')", (ma, DOT))


# ---------------------------------------------------------------- hồi quy sau /code-review
def test_03_05_khong_du_da_thong_qua_van_xet_lai(as_user, conn):
    c = as_user("N2")
    _xet(c)
    _xet(c, "thong_qua")
    ma = _chua_ct(conn)
    x = conn.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (ma, DOT)).fetchone()
    assert x["du_dieu_kien"] == 0 and x["tt_xet_duyet"] == "HD_THONG_QUA"
    _ct(c, ma)  # được ghi kết luận chính trị vì chưa đủ điều kiện → kết quả cũ bị hủy
    assert conn.execute("SELECT du_dieu_kien FROM XETDUYET WHERE ma_cd=? AND ma_dot=?",
                        (ma, DOT)).fetchone()[0] is None
    _xet(c)
    x = conn.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (ma, DOT)).fetchone()
    assert x["tt_xet_duyet"] == "DU_THAO" and "chính trị" not in (x["ly_do_khong_du"] or "")


def test_03_03_quyet_dinh_huy_ket_qua_xet_cu(as_user, conn):
    ma = _cd_da_dk(conn)
    _don(as_user("N1"), ma)
    _de_nghi(as_user("N2"), ma)
    conn.execute("UPDATE XETDUYET SET du_dieu_kien=0, ly_do_khong_du='Đang chờ', tt_xet_duyet='HD_THONG_QUA' "
                 "WHERE ma_cd=? AND ma_dot=?", (ma, DOT))
    conn.commit()
    _qd(as_user("N1"), ma, "", "KHONG")
    x = conn.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (ma, DOT)).fetchone()
    assert x["du_dieu_kien"] is None and x["tt_xet_duyet"] is None


def test_03_01_ngay_don_chuan_hoa_va_do_dai(as_user, conn):
    c = as_user("N1")
    ma = _cd_da_dk(conn)
    assert "tối đa 100" in _don(c, ma, kinh_gui="x" * 101).get_data(as_text=True)
    _don(c, ma, ngay_don="2026-12-01xyz")
    assert conn.execute("SELECT ngay_don FROM DONTAMHOAN WHERE ma_cd=?", (ma,)).fetchone()[0] == "2026-12-01"


def test_03_01_tinh_nguyen_khi_dang_co_don_tam_hoan(as_user, conn):
    c = as_user("N1")
    ma = _cd_da_dk(conn)
    _don(c, ma)
    r = post(c, "/xet-duyet/0301", {"dot": DOT, "loai_don": "tinh_nguyen", "ma_cd": ma, "ngay_don": "2026-12-01"},
             token_url=_tok("/xet-duyet/0301"))
    assert "Hội đồng xem xét trước" in r.get_data(as_text=True)


def test_03_05_ket_luan_chinh_tri_dot_truoc_khong_tinh(as_user, conn):
    ma = conn.execute("SELECT p.ma_cd FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd WHERE p.ma_dot=? "
                      "AND p.da_chot=1 AND l.kl_chinh_tri='DAT' AND p.phan_loai_sk<=3 LIMIT 1", (DOT,)).fetchone()[0]
    conn.execute("UPDATE LYLICH SET ngay_nhan_xet='2025-11-28' WHERE ma_cd=?", (ma,))
    conn.commit()
    c = as_user("N2")
    _xet(c)
    x = conn.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot=?", (ma, DOT)).fetchone()
    assert x["du_dieu_kien"] == 0 and "xác minh chính trị" in x["ly_do_khong_du"]
    assert "Ngày nhận xét phải trong năm" in _ct(c, ma, ngay_nhan_xet="2025-12-01").get_data(as_text=True)


def test_03_05_nhat_ky_tung_ket_qua(as_user, conn):
    _xet(as_user("N2"))
    n = conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE bang_tacdong='XETDUYET' AND hanhdong='Thêm'"
                     ).fetchone()[0]
    assert n == 77
