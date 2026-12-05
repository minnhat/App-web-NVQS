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


def test_01_01_liet_ke_trong_dien(as_user):
    html = as_user("N1").get("/nguon/0101").get_data(as_text=True)
    assert "CD0132" in html and "Bước 1" in html and "01.01" in html


@pytest.mark.parametrize("cccd", ["12345", "12345678901a", "１２３４５６７８９０１２"])
def test_ks03_cccd_sai_dinh_dang(as_user, conn, cccd):
    r = post(as_user("N1"), "/nguon/0101", _cd_moi(so_cccd=cccd))
    assert "Số CCCD phải gồm đúng 12 chữ số" in r.get_data(as_text=True)
    assert conn.execute("SELECT COUNT(*) FROM CONGDAN").fetchone()[0] == 138


def test_ks03_cccd_trung(as_user, conn):
    cccd = conn.execute("SELECT so_cccd FROM CONGDAN WHERE ma_cd='CD0001'").fetchone()[0]
    r = post(as_user("N1"), "/nguon/0101", _cd_moi(so_cccd=cccd))
    assert "đã có trong hồ sơ" in r.get_data(as_text=True)


def test_ks03_chua_du_17_tuoi_trong_nam(as_user, conn):
    r = post(as_user("N1"), "/nguon/0101", _cd_moi(ngay_sinh="2010-01-01"))
    assert "chưa đủ 17 tuổi" in r.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM CONGDAN WHERE so_cccd=?", (CCCD_MOI,)).fetchone()


def test_01_01_them_cong_dan_ghi_nhat_ky(as_user, conn):
    cd = _them(as_user("N1"), conn)
    assert cd["ma_cd"] == "CD0139" and cd["tinh_trang"] == "TRONG_DIEN" and cd["gioi_tinh"] == "Nam"
    assert _so_log(conn, "CONGDAN", "Thêm") == 1


def test_01_01_dieu_13_dua_vao_danh_sach_rieng(as_user, conn):
    ma_th = conn.execute("SELECT ma_th FROM TRUONGHOP WHERE loai_th='KHONG_DK' LIMIT 1").fetchone()[0]
    c = as_user("N1")
    cd = _them(c, conn, ma_th=ma_th)
    assert cd["tinh_trang"] == "RA_KHOI_DS"
    ma_th = conn.execute("SELECT ma_th FROM TRUONGHOP WHERE loai_th='MIEN_DK' LIMIT 1").fetchone()
    if ma_th:
        assert _them(c, conn, ma_th=ma_th[0], so_cccd="099988877702")["tinh_trang"] == "MIEN"


def test_01_01_truong_hop_khong_hop_le(as_user, conn):
    r = post(as_user("N1"), "/nguon/0101", _cd_moi(ma_th="TH_A"))
    assert "không hợp lệ" in r.get_data(as_text=True)


def _giay(c, ma_cd, ngay_ky="2026-12-04", co_mat="2026-12-20T07:30"):
    return post(c, "/nguon/0102", {"ma_cd": ma_cd, "ngay_ky": ngay_ky, "nguoi_ky": "Chỉ huy trưởng",
                                   "thoi_gian_co_mat": co_mat, "dia_diem": "Trụ sở Ban CHQS xã"})


def test_ks09_01_02_chan_giao_duoi_15_ngay(as_user, conn):
    c = as_user("N1")
    ma = _them(c, conn)["ma_cd"]
    r = _giay(c, ma, co_mat="2026-12-14T07:30")
    assert "KS09" in r.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM GIAYTRIEUTAP WHERE ma_cd=?", (ma,)).fetchone()


def test_01_02_lap_giay_va_khong_lap_trung(as_user, conn):
    c = as_user("N1")
    ma = _them(c, conn)["ma_cd"]
    assert "Đã lập 1 giấy" in _giay(c, ma).get_data(as_text=True)
    g = conn.execute("SELECT * FROM GIAYTRIEUTAP WHERE ma_cd=?", (ma,)).fetchone()
    assert g["loai_giay"] == "DANG_KY" and g["so_giay"].startswith("GTT-DK-") and g["ma_nd"] == "ND01"
    _giay(c, ma)
    assert conn.execute("SELECT COUNT(*) FROM GIAYTRIEUTAP WHERE ma_cd=?", (ma,)).fetchone()[0] == 1
    assert _so_log(conn, "GIAYTRIEUTAP", "Thêm") == 1


def test_01_02_tu_choi_cong_dan_ngoai_dien(as_user, conn):
    r = _giay(as_user("N1"), "CD0001")
    assert "không thuộc danh sách" in r.get_data(as_text=True)


def test_01_02_ngay_ky_qua_khu_bi_chan(as_user, conn):
    c = as_user("N1")
    ma = _them(c, conn)["ma_cd"]
    r = _giay(c, ma, ngay_ky="2026-11-01", co_mat="2026-12-20T07:30")
    assert "không được trước" in r.get_data(as_text=True)


def _dang_ky(c, ma_cd, cd, **kw):
    data = {"ma_cd": ma_cd, "ho_ten": cd["ho_ten"], "ngay_sinh": cd["ngay_sinh"], "so_cccd": cd["so_cccd"],
            "noi_thuong_tru": cd["noi_thuong_tru"], "trinh_do_vh": "12/12", "dan_toc": "Kinh",
            "qua_trinh_ban_than": "2015–2026: học phổ thông tại xã.",
            "tn1_ho_ten": "Người Cha Thử", "tn1_quan_he": "Bố", "tn1_nam_sinh": "1975"}
    data.update(kw)
    return post(c, "/nguon/0103", data, token_url=f"/nguon/0103?ma_cd={ma_cd}")


def test_01_03_dang_ky_lan_dau_cap_gcn(as_user, conn):
    c = as_user("N1")
    cd = conn.execute("SELECT * FROM CONGDAN WHERE ma_cd='CD0132'").fetchone()
    r = _dang_ky(c, "CD0132", cd)
    assert "cấp giấy chứng nhận số GCN-2026-0132" in r.get_data(as_text=True)
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd='CD0132'").fetchone()[0] == "DA_DK"
    ll = conn.execute("SELECT * FROM LYLICH WHERE ma_cd='CD0132'").fetchone()
    assert ll["kl_chinh_tri"] is None and ll["dan_toc"] == "Kinh"
    assert conn.execute("SELECT COUNT(*) FROM CT_LYLICH WHERE ma_ll=?", (ll["ma_ll"],)).fetchone()[0] == 1
    assert conn.execute("SELECT co_mat FROM GIAYTRIEUTAP WHERE ma_cd='CD0132' AND loai_giay='DANG_KY'").fetchone()[0] == 1
    log = conn.execute("SELECT noidung FROM NHATKY_HOATDONG WHERE bang_tacdong='CONGDAN' AND hanhdong='Sửa'").fetchone()[0]
    assert '"truoc"' in log and '"sau"' in log and "DA_DK" in log
    # Đăng ký lại bị chặn
    r = _dang_ky(c, "CD0132", cd)
    assert "không ở tình trạng trong diện" in r.get_data(as_text=True)


def test_01_03_chua_co_giay_trieu_tap_bi_chan(as_user, conn):
    c = as_user("N1")
    cd = _them(c, conn)
    r = _dang_ky(c, cd["ma_cd"], cd)
    assert "chưa có giấy triệu tập" in r.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM GIAYCHUNGNHAN WHERE ma_cd=?", (cd["ma_cd"],)).fetchone()


def test_01_03_ly_lich_thieu_huong_dan_bo_sung(as_user, conn):
    c = as_user("N1")
    cd = conn.execute("SELECT * FROM CONGDAN WHERE ma_cd='CD0133'").fetchone()
    r = _dang_ky(c, "CD0133", cd, dan_toc="", tn1_ho_ten="", tn1_quan_he="")
    html = r.get_data(as_text=True)
    assert "thiếu dân tộc" in html and "ít nhất một thân nhân" in html and "bổ sung" in html
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd='CD0133'").fetchone()[0] == "TRONG_DIEN"


def test_01_04_chuyen_di_ra_khoi_danh_sach(as_user, conn):
    c = as_user("N1")
    ma = conn.execute("SELECT c.ma_cd FROM CONGDAN c JOIN GIAYCHUNGNHAN g ON g.ma_cd=c.ma_cd "
                      "WHERE c.tinh_trang='DA_DK' LIMIT 1").fetchone()[0]
    post(c, "/nguon/0104", {"ma_cd": ma, "loai_bd": "CHUYEN_DI", "ngay_bd": "2026-12-01", "noi_di_den": "Xã khác"})
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma,)).fetchone()[0] == "RA_KHOI_DS"
    bd = conn.execute("SELECT * FROM BIENDONG WHERE ma_cd=? ORDER BY ma_bd DESC", (ma,)).fetchone()
    assert bd["loai_bd"] == "CHUYEN_DI" and bd["ma_nd"] == "ND01"
    post(c, "/nguon/0104", {"ma_cd": ma, "loai_bd": "CHUYEN_DEN", "ngay_bd": "2026-12-03", "ma_thon": "T02"})
    row = conn.execute("SELECT tinh_trang, ma_thon FROM CONGDAN WHERE ma_cd=?", (ma,)).fetchone()
    assert row["tinh_trang"] == "DA_DK" and row["ma_thon"] == "T02"


def test_01_04_chua_co_gcn_bi_chan(as_user, conn):
    r = post(as_user("N1"), "/nguon/0104", {"ma_cd": "CD0133", "loai_bd": "TAM_VANG", "ngay_bd": "2026-12-01"})
    assert "chưa có giấy chứng nhận" in r.get_data(as_text=True)


def test_01_04_ngay_tuong_lai_bi_chan(as_user, conn):
    ma = conn.execute("SELECT ma_cd FROM GIAYCHUNGNHAN LIMIT 1").fetchone()[0]
    r = post(as_user("N1"), "/nguon/0104", {"ma_cd": ma, "loai_bd": "TAM_VANG", "ngay_bd": "2027-01-01"})
    assert "không hợp lệ" in r.get_data(as_text=True)


def test_01_05_tuoi_tinh_tai_ngay_giao_quan(as_user, conn):
    # Sinh 2001-03-01: ngày giao quân 2027-02-20 mới 25 tuổi → trong độ tuổi; sinh 2001-02-01 → 26 tuổi
    ma1, ma2 = [r[0] for r in conn.execute(
        "SELECT ma_cd FROM CONGDAN WHERE tinh_trang='DA_DK' ORDER BY ma_cd LIMIT 2")]
    conn.execute("UPDATE CONGDAN SET ngay_sinh='2001-03-01', trinh_do_vh='12/12' WHERE ma_cd=?", (ma1,))
    conn.execute("UPDATE CONGDAN SET ngay_sinh='2001-02-01', trinh_do_vh='12/12' WHERE ma_cd=?", (ma2,))
    conn.commit()
    c = as_user("N1")
    html = c.get("/nguon/0105?dot=DOT2027").get_data(as_text=True)
    assert "2027" in html and "Trong độ tuổi gọi" in html
    post(c, "/nguon/0105", {"dot": "DOT2027"}, token_url="/nguon/0105?dot=DOT2027")
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma1,)).fetchone()[0] == "DA_DK"
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma2,)).fetchone()[0] == "RA_KHOI_DS"
    assert "Điều 19" in conn.execute("SELECT noidung FROM NHATKY_HOATDONG WHERE bang_tacdong='CONGDAN' "
                                     "AND hanhdong='Sửa'").fetchone()[0]


def test_01_05_cd_dh_den_27_tuoi(as_user, conn):
    ma = conn.execute("SELECT ma_cd FROM CONGDAN WHERE tinh_trang='DA_DK' ORDER BY ma_cd LIMIT 1").fetchone()[0]
    conn.execute("UPDATE CONGDAN SET ngay_sinh='2000-06-01', trinh_do_vh='Đại học' WHERE ma_cd=?", (ma,))
    conn.commit()
    c = as_user("N1")
    post(c, "/nguon/0105", {"dot": "DOT2027"}, token_url="/nguon/0105?dot=DOT2027")
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma,)).fetchone()[0] == "DA_DK"


def test_01_05_khong_phuc_tra_dot_cu(as_user, conn):
    r = post(as_user("N1"), "/nguon/0105", {"dot": "DOT2025"}, token_url="/nguon/0105?dot=DOT2025")
    assert "đợt tuyển quân đang thực hiện" in r.get_data(as_text=True)


def _ma_co_gcn(conn, tinh_trang="DA_DK"):
    return conn.execute("SELECT c.ma_cd FROM CONGDAN c JOIN GIAYCHUNGNHAN g ON g.ma_cd=c.ma_cd "
                        "WHERE c.tinh_trang=? LIMIT 1", (tinh_trang,)).fetchone()[0]


def test_01_04_khong_chuyen_di_khi_da_nhap_ngu(as_user, conn):
    ma = _ma_co_gcn(conn, "DA_NHAP_NGU")
    r = post(as_user("N1"), "/nguon/0104", {"ma_cd": ma, "loai_bd": "CHUYEN_DI", "ngay_bd": "2026-12-01"})
    assert "Không ghi chuyển đi" in r.get_data(as_text=True)
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma,)).fetchone()[0] == "DA_NHAP_NGU"


def test_01_04_chuyen_den_chi_sau_chuyen_di(as_user, conn):
    # Công dân bị phúc tra đưa ra vì quá tuổi (không có chuyển đi) không được "chuyển đến" lại
    ma = _ma_co_gcn(conn)
    conn.execute("UPDATE CONGDAN SET tinh_trang='RA_KHOI_DS' WHERE ma_cd=?", (ma,))
    conn.commit()
    r = post(as_user("N1"), "/nguon/0104", {"ma_cd": ma, "loai_bd": "CHUYEN_DEN", "ngay_bd": "2026-12-01"})
    assert "đã chuyển đi khỏi xã" in r.get_data(as_text=True)


def test_01_04_ngay_truoc_bien_dong_gan_nhat_bi_chan(as_user, conn):
    c = as_user("N1")
    ma = _ma_co_gcn(conn)
    post(c, "/nguon/0104", {"ma_cd": ma, "loai_bd": "CHUYEN_DI", "ngay_bd": "2026-12-01"})
    r = post(c, "/nguon/0104", {"ma_cd": ma, "loai_bd": "CHUYEN_DEN", "ngay_bd": "2026-11-15"})
    assert "không được trước biến động gần nhất" in r.get_data(as_text=True)
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma,)).fetchone()[0] == "RA_KHOI_DS"


def test_01_04_thon_khong_hop_le(as_user, conn):
    r = post(as_user("N1"), "/nguon/0104", {"ma_cd": _ma_co_gcn(conn), "loai_bd": "BO_SUNG",
                                           "ngay_bd": "2026-12-01", "ma_thon": "XYZ"})
    assert "Thôn không có trong danh mục" in r.get_data(as_text=True)


def test_01_03_sua_ngay_sinh_ngoai_do_tuoi_bi_chan(as_user, conn):
    cd = conn.execute("SELECT * FROM CONGDAN WHERE ma_cd='CD0132'").fetchone()
    r = _dang_ky(as_user("N1"), "CD0132", cd, ngay_sinh="2012-05-01")
    assert "chưa đủ 17 tuổi" in r.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM GIAYCHUNGNHAN WHERE ma_cd='CD0132'").fetchone()


def test_01_03_nam_sinh_than_nhan_sai(as_user, conn):
    cd = conn.execute("SELECT * FROM CONGDAN WHERE ma_cd='CD0132'").fetchone()
    r = _dang_ky(as_user("N1"), "CD0132", cd, tn1_nam_sinh="19x5")
    assert "năm sinh phải là số" in r.get_data(as_text=True)


def test_01_05_dot_chua_co_ngay_giao_quan_khong_loi_500(as_user, conn):
    conn.execute("INSERT INTO DOTTUYENQUAN (ma_dot, nam_tuyen_quan, chi_tieu) VALUES ('DOT2028', 2028, 10)")
    conn.commit()
    c = as_user("N1")
    r = c.get("/nguon/0105?dot=DOT2028")
    assert r.status_code == 200 and "chưa có ngày giao quân" in r.get_data(as_text=True)
    r = post(c, "/nguon/0105", {"dot": "DOT2028"}, token_url="/nguon/0105")
    assert r.status_code == 200
