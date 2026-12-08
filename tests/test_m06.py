"""Giai đoạn 3: M06 quản trị và lớp kiểm soát (KS01, KS02, KS04, KS06, KS13)."""
import re
from pathlib import Path

from conftest import MAT_KHAU, csrf_token, login, logout, post

QT = ["/quan-tri/tai-khoan", "/quan-tri/phan-quyen", "/quan-tri/nhat-ky-dang-nhap",
      "/quan-tri/nhat-ky-hoat-dong", "/quan-tri/danh-muc", "/quan-tri/sao-luu", "/quan-tri/toan-ven"]


def test_chua_dang_nhap_chuyen_ve_dang_nhap(client):
    r = client.get("/quan-tri/tai-khoan")
    assert r.status_code == 302 and "/dang-nhap" in r.headers["Location"]


def test_ks01_dang_nhap_sai_dem_so_lan(client, conn):
    r = login(client, "troly", "sai")
    assert "Sai mật khẩu (1/5)." in r.get_data(as_text=True)
    assert conn.execute("SELECT solansai FROM NGUOIDUNG WHERE tendangnhap='troly'").fetchone()[0] == 1


def test_ks01_khoa_tam_sau_5_lan_sai(client, conn):
    for _ in range(5):
        r = login(client, "troly", "sai")
    assert "khóa tạm" in r.get_data(as_text=True)
    # Đúng mật khẩu vẫn bị chặn trong thời gian khóa
    r = login(client, "troly", MAT_KHAU)
    assert "khóa tạm" in r.get_data(as_text=True)
    u = conn.execute("SELECT solansai, tg_khoa FROM NGUOIDUNG WHERE tendangnhap='troly'").fetchone()
    assert u["solansai"] == 5 and u["tg_khoa"]
    n = conn.execute("SELECT COUNT(*) FROM NHATKY_DANGNHAP WHERE ma_nd='ND01' AND ketqua='Thất bại'").fetchone()[0]
    assert n == 6


def test_ks01_het_khoa_thi_dang_nhap_lai_duoc(client, conn):
    conn.execute("UPDATE NGUOIDUNG SET solansai=5, tg_khoa='2026-12-04 00:00:00' WHERE ma_nd='ND01'")
    conn.commit()
    r = login(client, "troly")
    assert "Trang chủ" in r.get_data(as_text=True)


def test_ks01_dang_nhap_thanh_cong_ghi_nhat_ky(client, conn):
    login(client, "troly")
    row = conn.execute("SELECT * FROM NHATKY_DANGNHAP ORDER BY ma_dangnhap DESC LIMIT 1").fetchone()
    assert row["ketqua"] == "Thành công" and row["diachi_ip"]
    logout(client)
    row = conn.execute("SELECT tg_dangxuat FROM NHATKY_DANGNHAP WHERE ma_dangnhap=?", (row["ma_dangnhap"],)).fetchone()
    assert row[0]


def test_ks01_bat_doi_mat_khau_lan_dau(client, conn):
    conn.execute("UPDATE NGUOIDUNG SET ngaydoimk=NULL WHERE ma_nd='ND01'")
    conn.commit()
    login(client, "troly")
    r = client.get("/")
    assert r.status_code == 302 and "/doi-mat-khau" in r.headers["Location"]
    r = post(client, "/doi-mat-khau", {"matkhau_cu": MAT_KHAU, "matkhau_moi": "yeu", "nhap_lai": "yeu"})
    assert "ít nhất 8" in r.get_data(as_text=True)
    r = post(client, "/doi-mat-khau", {"matkhau_cu": MAT_KHAU, "matkhau_moi": "Moi@20261", "nhap_lai": "Moi@20261"})
    assert "Đã đổi mật khẩu" in r.get_data(as_text=True)
    assert conn.execute("SELECT ngaydoimk FROM NGUOIDUNG WHERE ma_nd='ND01'").fetchone()[0]


def test_ks02_nhom_nghiep_vu_khong_vao_quan_tri(as_user):
    for nhom in ("N1", "N2", "N3"):
        c = as_user(nhom)
        for url in QT:
            r = c.get(url)
            assert r.status_code == 403, (nhom, url)
            assert "KS02" in r.get_data(as_text=True)


def test_ks02_menu_chi_hien_chuc_nang_duoc_cap(as_user):
    html = as_user("N4").get("/").get_data(as_text=True)
    assert 'data-ma="00.01"' in html and "Quản lý tài khoản" in html and "01.01.01" not in html
    html = as_user("N3").get("/").get_data(as_text=True)
    assert "00.01" not in html and "03.03.05" not in html


def test_quan_tri_vao_duoc_moi_trang(as_user):
    c = as_user("N4")
    for url in QT:
        assert c.get(url).status_code == 200, url


def test_csrf_bat_buoc(client):
    r = client.post("/dang-nhap", data={"tendangnhap": "troly", "matkhau": MAT_KHAU})
    assert r.status_code == 400


def test_00_01_them_tai_khoan_bat_doi_mk(as_user, conn):
    c = as_user("N4")
    r = post(c, "/quan-tri/tai-khoan", {"hanh_dong": "them", "ma_nd": "ND05", "ten_nd": "Người thử",
                                        "tendangnhap": "nguoithu", "sdt": "0900000005",
                                        "chucvu": "Trợ lý", "ma_nhom": "N1"})
    html = r.get_data(as_text=True)
    mk = re.search(r'<b class="pw-temp">([^<]+)</b>', html).group(1)
    assert mk not in str(c.get_cookie("session").value if c.get_cookie("session") else "")
    u = conn.execute("SELECT * FROM NGUOIDUNG WHERE ma_nd='ND05'").fetchone()
    assert u["ngaydoimk"] is None and mk not in u["matkhau"]
    assert conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE bang_tacdong='NGUOIDUNG' AND hanhdong='Thêm'").fetchone()[0] == 1
    logout(c)
    login(c, "nguoithu", mk)
    assert "/doi-mat-khau" in c.get("/").headers["Location"]


def test_00_01_khoa_tai_khoan(as_user):
    c = as_user("N4")
    post(c, "/quan-tri/tai-khoan", {"hanh_dong": "khoa", "ma_nd": "ND01"})
    logout(c)
    r = login(c, "troly")
    assert "đã bị khóa" in r.get_data(as_text=True)


def test_00_02_thu_hoi_quyen_co_hieu_luc_ngay(as_user, conn):
    c = as_user("N4")
    post(c, "/quan-tri/phan-quyen", {"ma_nhom": "N4", "ma_quyen": "Q0003"})
    assert not conn.execute("SELECT 1 FROM PHANQUYEN WHERE ma_nhom='N4' AND ma_quyen='Q0003'").fetchone()
    assert c.get("/quan-tri/nhat-ky-dang-nhap").status_code == 403
    log = conn.execute("SELECT noidung FROM NHATKY_HOATDONG WHERE bang_tacdong='PHANQUYEN'").fetchone()[0]
    assert '"truoc": "A"' in log and '"sau": "nA"' in log


def test_00_04_nhat_ky_hien_thay_doi_truoc_sau_bang_loi(as_user):
    c = as_user("N4")
    post(c, "/quan-tri/phan-quyen", {"ma_nhom": "N1", "ma_quyen": "Q0003"})
    r = c.get("/quan-tri/nhat-ky-hoat-dong")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    visible = re.sub(r'(?:value|content)="[^"]*"', "", html)   # bỏ mã CSRF ngẫu nhiên, chỉ xét chữ hiển thị
    assert "Không được dùng → Được dùng" in html and '"truoc"' not in html and "nA" not in visible


def test_00_02_khong_tu_thu_hoi_quyen_phan_quyen(as_user, conn):
    c = as_user("N4")
    post(c, "/quan-tri/phan-quyen", {"ma_nhom": "N4", "ma_quyen": "Q0002"})
    assert conn.execute("SELECT 1 FROM PHANQUYEN WHERE ma_nhom='N4' AND ma_quyen='Q0002'").fetchone()


def test_00_05_them_danh_muc(as_user, conn):
    c = as_user("N4")
    post(c, "/quan-tri/danh-muc", {"loai": "thon", "ten_thon": "Thôn Mới"})
    assert conn.execute("SELECT ma_thon FROM THON WHERE ten_thon='Thôn Mới'").fetchone()[0] == "T07"
    r = post(c, "/quan-tri/danh-muc", {"loai": "thon", "ten_thon": "Thôn Mới"})
    assert "đã tồn tại" in r.get_data(as_text=True)


def test_ks13_00_06_sao_luu_va_ghi_nhat_ky(as_user, conn, app):
    c = as_user("N4")
    r = post(c, "/quan-tri/sao-luu", {"hanh_dong": "sao_luu"})
    assert "Đã sao lưu" in r.get_data(as_text=True)
    teps = list(Path(app.config["BACKUP_DIR"]).glob("nvqs_*.db"))
    assert len(teps) == 1 and teps[0].stat().st_size > 0
    assert conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE hanhdong='Sao lưu'").fetchone()[0] == 1


def test_00_06_phuc_hoi_chan_ten_tep_la(as_user):
    c = as_user("N4")
    r = post(c, "/quan-tri/sao-luu", {"hanh_dong": "phuc_hoi", "tep": "../nvqs.db"})
    assert "không hợp lệ" in r.get_data(as_text=True)


def test_ks06_00_07_phat_hien_sua_truc_tiep(as_user, conn):
    c = as_user("N4")
    assert "không phát hiện hồ sơ nào bị sửa trái phép" in post(c, "/quan-tri/toan-ven", {}).get_data(as_text=True)
    ma = conn.execute("SELECT ma_phieu FROM PHIEUSUCKHOE WHERE da_chot=1 LIMIT 1").fetchone()[0]
    conn.execute("DROP TRIGGER trg_phieusk_chot")
    conn.execute("UPDATE PHIEUSUCKHOE SET phan_loai_sk=1 WHERE ma_phieu=?", (ma,))
    conn.commit()
    html = post(c, "/quan-tri/toan-ven", {}).get_data(as_text=True)
    assert "Phát hiện 1 hồ sơ bị sửa trái phép" in html and f'data-ma="{ma}"' in html


def test_qhs_tra_cuu_ho_so(as_user):
    c = as_user("N3")
    assert c.get("/ho-so?q=CD0001").status_code == 200
    assert c.get("/ho-so/CD0001").status_code == 200
    assert as_user("N4").get("/ho-so").status_code == 403


def test_dang_xuat_bang_get_bi_tu_choi(as_user):
    assert as_user("N1").get("/dang-xuat").status_code == 405


def test_gui_lai_dang_xuat_sau_khi_phien_ket_thuc(as_user):
    client = as_user("N1")
    data = {"csrf_token": csrf_token(client, "/")}
    for _ in range(2):
        response = client.post("/dang-xuat", data=data)
        assert response.status_code == 303 and response.location == "/dang-nhap"
        assert client.get(response.location).status_code == 200


def test_dang_xuat_tu_trang_cu_can_token_moi(as_user, conn):
    client = as_user("N1")
    with client.session_transaction() as current:
        login_id = current["ma_dangnhap"]

    response = client.post("/dang-xuat", data={"csrf_token": "token-cu"})
    assert response.status_code == 303 and response.location == "/"
    home = client.get(response.location)
    assert "Vui lòng bấm Đăng xuất lại" in home.get_data(as_text=True)
    assert conn.execute("SELECT tg_dangxuat FROM NHATKY_DANGNHAP WHERE ma_dangnhap=?", (login_id,)).fetchone()[0] is None

    response = client.post("/dang-xuat", data={"csrf_token": csrf_token(client, "/")})
    assert response.status_code == 303 and response.location == "/dang-nhap"
    assert conn.execute("SELECT tg_dangxuat FROM NHATKY_DANGNHAP WHERE ma_dangnhap=?", (login_id,)).fetchone()[0]


def test_trang_chu_an_canh_bao_va_so_lieu_khi_khong_co_quyen(as_user):
    html = as_user("N4").get("/").get_data(as_text=True)
    assert "Cảnh báo đang mở" not in html and "Đã đăng ký" not in html
    html = as_user("N2").get("/").get_data(as_text=True)
    assert "Cảnh báo đang mở" not in html and "Đã đăng ký" in html


def test_ks13_phuc_hoi_giu_nhat_ky_va_tao_ban_an_toan(as_user, conn, app):
    c = as_user("N4")
    post(c, "/quan-tri/sao-luu", {"hanh_dong": "sao_luu"})
    ten = next(Path(app.config["BACKUP_DIR"]).glob("nvqs_*.db")).name
    post(c, "/quan-tri/danh-muc", {"loai": "thon", "ten_thon": "Thôn Sau Sao Lưu"})
    so_log = conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG").fetchone()[0]
    r = post(c, "/quan-tri/sao-luu", {"hanh_dong": "phuc_hoi", "tep": ten})
    assert "Đã phục hồi" in r.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM THON WHERE ten_thon='Thôn Sau Sao Lưu'").fetchone()
    assert conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG").fetchone()[0] >= so_log + 1
    assert len(list(Path(app.config["BACKUP_DIR"]).glob("nvqs_*.db"))) == 2
    assert (Path(app.config["BACKUP_DIR"]) / "phuc_hoi.log").exists()


def test_00_06_phuc_hoi_tep_hong_khong_loi_500(as_user, app):
    c = as_user("N4")
    d = Path(app.config["BACKUP_DIR"]); d.mkdir(parents=True, exist_ok=True)
    (d / "nvqs_20260101_000000.db").write_bytes(b"khong phai sqlite")
    r = post(c, "/quan-tri/sao-luu", {"hanh_dong": "phuc_hoi", "tep": "nvqs_20260101_000000.db"})
    assert r.status_code == 200 and "Phục hồi thất bại" in r.get_data(as_text=True)


def test_00_04_so_dem_khong_bi_doi_thanh_co_khong():
    from backend import m06
    assert m06._gia_tri({"CHI_TIEU": 1, "TRA_VE": 0}, {}) == "Nguồn thấp hơn chỉ tiêu: 1, Trả về: 0"
    assert m06._gia_tri(True, {}) == "Có" and m06._gia_tri("nA", {}) == "Không được dùng"


def test_00_02_cap_them_quyen_co_hieu_luc_ngay(as_user, conn):
    """KS02: quản trị cấp thêm chức năng cho vai trò thì người dùng dùng được ngay, thu hồi thì mất quyền."""
    clerk = as_user("N1")
    assert clerk.get("/quan-tri/nhat-ky-dang-nhap").status_code == 403
    admin = as_user("N4")
    post(admin, "/quan-tri/phan-quyen", {"ma_nhom": "N1", "ma_quyen": "Q0003"})
    assert conn.execute("SELECT 1 FROM PHANQUYEN WHERE ma_nhom='N1' AND ma_quyen='Q0003'").fetchone()
    clerk = as_user("N1")
    assert clerk.get("/quan-tri/nhat-ky-dang-nhap").status_code == 200
    admin = as_user("N4")
    post(admin, "/quan-tri/phan-quyen", {"ma_nhom": "N1", "ma_quyen": "Q0003"})
    assert as_user("N1").get("/quan-tri/nhat-ky-dang-nhap").status_code == 403
