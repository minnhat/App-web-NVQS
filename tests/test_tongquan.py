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


# ---- Giao diện không hiển thị mã chức năng (quyết định người dùng 05/12/2026) ----
import re  # noqa: E402

MA_HIEN_THI = re.compile(r">[^<]*\b\d{2}\.\d{2}\b[^<]*<")   # mã nằm trong chữ người dùng nhìn thấy


def _chu_hien_thi(html: str) -> str:
    """Bỏ <title>: tab trình duyệt vẫn ghi mã để đối chiếu báo cáo. Mã trong thuộc tính (data-ma) không bị
    MA_HIEN_THI bắt vì mẫu chỉ xét chữ nằm giữa hai thẻ."""
    return re.sub(r"<title>.*?</title>", "", html, flags=re.S)


def test_menu_va_dau_trang_khong_hien_ma(as_user):
    html = as_user("N1").get("/suc-khoe/0201?dot=DOT2027").get_data(as_text=True)
    assert "<title>02.01." in html and 'data-ma="02.01"' in html     # vẫn đối chiếu được
    assert not MA_HIEN_THI.search(_chu_hien_thi(html))
    assert 'class="hero-ico"' in html and "Bước 2/10" in html


def test_trang_chu_khong_hien_ma_chuc_nang(as_user):
    for nhom in ("N1", "N2", "N3", "N4"):
        html = as_user(nhom).get("/").get_data(as_text=True)
        assert not MA_HIEN_THI.search(_chu_hien_thi(html)), nhom


def test_ghi_chu_co_ma_doi_thanh_ten_chuc_nang_co_lien_ket(as_user):
    html = as_user("N1").get("/goi-nhap-ngu/0401?dot=DOT2027").get_data(as_text=True)
    # N1 không có quyền 03.05 → tên chức năng in đậm, không thành liên kết
    assert '<b class="cn-ref">Xét duyệt công dân đủ điều kiện nhập ngũ</b>' in html
    html = as_user("N1").get("/goi-nhap-ngu/0403?dot=DOT2026").get_data(as_text=True)
    assert '<a class="cn-ref" href="/goi-nhap-ngu/0404">Bù đổi quân số</a>' in html


def test_the_cong_dan_escape_va_mau_on_dinh(app):
    import giaodien
    with app.test_request_context():
        html = str(giaodien.the_cd("<script>x</script> An", "CD0001"))
        assert "<script>" not in html and "&lt;script&gt;" in html
        assert giaodien.mau_avatar("CD0001") == giaodien.mau_avatar("CD0001")
        assert giaodien.viet_tat("Nguyễn Văn An") == "VA"


def test_thong_bao_may_chu_doi_ma_thanh_ten_chuc_nang(as_user, conn):
    """Thông báo flash có "(03.02)" hiển thị tên chức năng, không còn mã."""
    from conftest import post
    ma = conn.execute("SELECT ma_cd FROM CONGDAN c WHERE tinh_trang='DA_DK' AND NOT EXISTS (SELECT 1 FROM "
                      "DONTAMHOAN d WHERE d.ma_cd=c.ma_cd) ORDER BY ma_cd LIMIT 1").fetchone()[0]
    r = post(as_user("N1"), "/xet-duyet/0301", {
        "dot": DOT, "loai_don": "tam_hoan", "ma_cd": ma, "ma_th": "TH_A", "ngay_don": "2026-12-01",
        "kinh_gui": "Hội đồng NVQS xã", "ly_do": "Là lao động duy nhất (giả lập)",
        "giay_to_kem": "Xác nhận của UBND xã (giả lập)"}, token_url=f"/xet-duyet/0301?dot={DOT}")
    html = r.get_data(as_text=True)
    assert "Đã tiếp nhận đơn" in html and "(03.02)" not in html
    assert "Xét đề nghị tạm hoãn, miễn gọi nhập ngũ" in html
    assert not MA_HIEN_THI.search(_chu_hien_thi(html))


def test_bo_ks_khong_lam_hong_chu_xung_quanh():
    import giaodien
    assert giaodien.bo_ks("Lỗi – KS07 – Trưởng ban ký") == "Lỗi – Trưởng ban ký"
    assert giaodien.bo_ks("Ghi nhận (Điều 34, KS09).") == "Ghi nhận (Điều 34)."
    assert giaodien.bo_ks("KS03: số CCCD trùng") == "Số CCCD trùng"
    assert giaodien.bo_ks("Không có mã (KS02 – PHANQUYEN).") == "Không có mã."
    assert giaodien.bo_ks("Chỉ nhận tệp .csv.") == "Chỉ nhận tệp .csv."


def test_doi_ma_chi_doi_ma_trang_thai_va_ma_cong_dan(app, conn):
    import views
    ma, ten = conn.execute("SELECT ma_cd, ho_ten FROM CONGDAN LIMIT 1").fetchone()
    with app.test_request_context():
        assert views.doi_ma_du_lieu(f"Tổ VANG báo {ma} DA_NHAP_NGU, CCCD UBND") == \
            f"Tổ VANG báo {ten} đã nhập ngũ, CCCD UBND"


def test_lien_ket_ma_khong_thoat_markup_hai_lan(app):
    from markupsafe import Markup
    with app.test_request_context():
        out = app.jinja_env.from_string("{{ x|lien_ket_ma }}").render(x=Markup("Số A&amp;B"), co_trang=lambda e: False)
    assert out == "Số A&amp;B"


def test_nhat_ky_bi_cat_khong_hien_chuoi_tho():
    import m06
    assert m06._chi_tiet('{"ma_xd": "XD1", "truoc": {"tt_xet_duyet": "DU_TH', {}) == \
        [("Chi tiết", "Nội dung quá dài, hệ thống chỉ lưu một phần")]
    chi_tiet = dict(m06._chi_tiet('{"ma_xd": "XD1", "truoc": {"dien_goi": null}, "sau": {"dien_goi": "DU_PHONG"}}', {}))
    assert chi_tiet == {"Thay đổi": "Diện gọi: trống → Diện gọi: Dự phòng"}
