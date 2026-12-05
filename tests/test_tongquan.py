"""Trang tổng quan (trang chủ): tiến độ 10 bước của đợt, việc cần làm theo quyền, cảnh báo dễ đọc."""
import core
import tongquan

DOT = "DOT2027"


def test_tien_do_du_10_buoc_dung_thu_tu(conn):
    buoc = tongquan.tien_do(conn, core.dot(conn, DOT), lambda ma: True)
    assert [b["so"] for b in buoc] == list(range(1, 11))
    assert all(b["ten"] for b in buoc)


def test_dot_2027_dang_o_buoc_4(conn):
    """Dữ liệu giả lập: đợt 2027 đã có kết quả khám, đang xác minh chính trị (bước 3 – 4)."""
    buoc = tongquan.tien_do(conn, core.dot(conn, DOT), lambda ma: True)
    assert [b["so"] for b in buoc if b["trang_thai"] == "current"] == [4]
    assert all(b["trang_thai"] == "done" for b in buoc[:3])
    assert all(b["trang_thai"] == "upcoming" for b in buoc[4:])


def test_dot_cu_da_qua_buoc_giao_quan(conn):
    buoc = tongquan.tien_do(conn, core.dot(conn, "DOT2026"), lambda ma: True)
    assert buoc[0]["trang_thai"] == "done"
    assert buoc[7]["trang_thai"] in ("current", "done")   # đợt 2026 đã giao quân


def test_lien_ket_chi_gom_chuc_nang_duoc_cap(conn):
    buoc = tongquan.tien_do(conn, core.dot(conn, DOT), lambda ma: ma in {"02.04"})
    assert [cn.ma for b in buoc for cn in b["chuc_nang"]] == ["02.04"]


def test_viec_can_lam_theo_buoc_hien_tai_va_quyen(conn):
    buoc = tongquan.tien_do(conn, core.dot(conn, DOT), lambda ma: ma in {"03.04", "02.04", "05.01"})
    viec = [cn.ma for cn in tongquan.viec_can_lam(buoc)]
    assert viec[:1] == ["03.04"]        # bước 4 đang làm đứng đầu
    assert "05.01" not in viec          # bước 10 chưa tới


def test_trang_chu_n1_co_tien_do_va_canh_bao_de_doc(as_user):
    html = as_user("N1").get("/").get_data(as_text=True)
    assert 'class="step current"' in html and "Xác minh tiêu chuẩn chính trị" in html
    assert "Cảnh báo đang mở" in html
    assert "chưa có kết quả xác minh chính trị" in html      # mô tả cảnh báo, không chỉ mã CHUA_CT
    assert "Việc cần làm" in html


def test_trang_chu_n3_khong_lo_chuc_nang_khong_duoc_cap(as_user):
    html = as_user("N3").get("/").get_data(as_text=True)
    assert "03.05" not in html and "02.04" in html


def test_trang_chu_n4_khong_co_so_lieu_nghiep_vu(as_user):
    html = as_user("N4").get("/").get_data(as_text=True)
    assert 'class="steps"' not in html and "Đã đăng ký" not in html and "01.01" not in html


def test_trang_chu_ngay_hien_thi_dang_viet_nam(as_user):
    html = as_user("N1").get("/").get_data(as_text=True)
    assert "20/02/2027" in html and "2027-02-20" not in html


def test_ngay_gio_nhat_ky_giu_giay():
    import views
    assert views.f_ngay_gio("2026-12-04 08:15:42") == "08:15 04/12/2026"
    assert views.f_ngay_gio("2026-12-04 08:15:42", True) == "08:15:42 04/12/2026"
    assert views.f_ngay_gio("2026-12-04") == "04/12/2026"


def test_trang_khong_quyen_co_loi_ve_trang_chu(as_user):
    r = as_user("N1").get("/suc-khoe/0202?dot=DOT2027")
    html = r.get_data(as_text=True)
    assert "KS02" in html and "Về trang chủ" in html


def test_chot_quan_so_khong_bam_duoc_khi_danh_sach_rong(as_user):
    html = as_user("N1").get("/goi-nhap-ngu/0401?dot=DOT2027").get_data(as_text=True)
    assert "Chưa có công dân đủ điều kiện" in html
    assert "disabled>Chốt quân số" in html
