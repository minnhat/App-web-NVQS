"""Giai đoạn 5: M02 Quản lý tuyển chọn sức khỏe (02.01–02.05) – KS02, KS03, KS06, KS09."""
import pytest

from backend import core
from conftest import post

DOT = "DOT2027"
N1_URLS = ["/suc-khoe/0201", "/suc-khoe/0203"]
N3_URLS = ["/suc-khoe/0202", "/suc-khoe/0202/tu-khai", "/suc-khoe/0204", "/suc-khoe/0205"]


def _tok(url):
    return f"{url}?dot={DOT}"


@pytest.mark.parametrize("nhom,cam", [("N1", N3_URLS), ("N2", N1_URLS + N3_URLS), ("N3", N1_URLS),
                                      ("N4", N1_URLS + N3_URLS)])
def test_ks02_phan_quyen_m02(as_user, nhom, cam):
    c = as_user(nhom)
    for url in cam:
        assert c.get(url).status_code == 403, (nhom, url)


def test_nhom_duoc_cap_vao_duoc(as_user):
    c = as_user("N1")
    for url in N1_URLS + [u + "?dot=DOT2026" for u in N1_URLS]:
        assert c.get(url).status_code == 200, url
    c = as_user("N3")
    for url in N3_URLS + [u + "?dot=DOT2026" for u in N3_URLS]:
        assert c.get(url).status_code == 200, url


# ---------------------------------------------------------------- 02.01
def _chi_tieu(**kw):
    data = {"dot": DOT, "hanh_dong": "chi_tieu", "chi_tieu": "12", "so_qd_chi_tieu": "QĐ-GL/2026",
            "ngay_kham_tu": "2026-11-15", "ngay_kham_den": "2026-12-20", "ngay_giao_quan": "2027-02-20"}
    data.update(kw)
    return data


def _nguon(conn):
    co = {r[0] for r in conn.execute("SELECT ma_cd FROM GIAYTRIEUTAP WHERE loai_giay='SO_TUYEN' AND ma_dot=?", (DOT,))}
    return [r["ma_cd"] for r in core.nguon_so_tuyen(conn, DOT) if r["ma_cd"] not in co]


def _giay(c, url, ma_cd, co_mat, ngay_ky="2026-12-04"):
    return post(c, url, {"dot": DOT, "ma_cd": ma_cd, "ngay_ky": ngay_ky, "nguoi_ky": "Chủ tịch UBND xã",
                         "thoi_gian_co_mat": co_mat, "dia_diem": "Trạm y tế xã"}, token_url=_tok(url))


def test_02_01_luu_giay_trieu_tap_so_tuyen_tu_nguon(as_user, conn):
    """02.02.01 (BP1): trang lập giấy triệu tập sơ tuyển lọc nguồn chưa có giấy; lưu xong thì rời danh sách."""
    from test_chungtu import save
    c = as_user("N1")
    cid = _nguon(conn)[0]
    html = c.get(_tok("/suc-khoe/0201")).get_data(as_text=True)
    assert "Nguồn sơ tuyển chưa có giấy triệu tập" in html and f"ma_cd={cid}" in html
    assert "Nhập tự khai sức khỏe" not in html
    assert "/chung-tu/" in save(c, "0201", cid)
    assert f"ma_cd={cid}" not in c.get(_tok("/suc-khoe/0201")).get_data(as_text=True)
    assert as_user("N3").get(_tok("/suc-khoe/0201")).status_code == 403


# ---------------------------------------------------------------- 02.02
def _vang_so_tuyen(conn):
    return conn.execute("SELECT ma_cd FROM GIAYTRIEUTAP WHERE loai_giay='SO_TUYEN' AND ma_dot=? AND co_mat=0 "
                        "ORDER BY ma_cd", (DOT,)).fetchall()


def _so_tuyen(c, ma_cd, kl="DAT", co_mat="1"):
    return post(c, "/suc-khoe/0202", {"dot": DOT, "ma_cd": ma_cd, "kl_so_tuyen": kl, "co_mat": co_mat,
                                      "tien_su_gd": "Không", "tien_su_bt": "Không"}, token_url=_tok("/suc-khoe/0202"))


# ---------------------------------------------------------------- 02.03


# ---------------------------------------------------------------- 02.04
def _phieu_chua_kq(conn):
    return conn.execute("SELECT p.ma_phieu FROM PHIEUSUCKHOE p JOIN GIAYTRIEUTAP g ON g.ma_cd=p.ma_cd "
                        "AND g.ma_dot=p.ma_dot AND g.loai_giay='KHAM_SK' WHERE p.ma_dot=? AND p.phan_loai_sk IS NULL "
                        "ORDER BY p.ma_phieu", (DOT,)).fetchone()[0]


def _ket_qua(c, ma_phieu, diem=(2, 1, 3, 1, 1, 2, 1, 1), **kw):
    data = {"dot": DOT, "hanh_dong": "luu", "ma_phieu": ma_phieu, "chieu_cao": "170", "can_nang": "62.5",
            "vong_nguc": "86", "mach": "76", "huyet_ap": "120/80", "ngay_ket_luan": "2026-12-01"}
    data.update({f"diem_CT0{i + 1}": str(v) for i, v in enumerate(diem)})
    data.update(kw)
    return post(c, "/suc-khoe/0204", data, token_url=_tok("/suc-khoe/0204"))


# ---------------------------------------------------------------- 02.05
def _lenh_cho_phuc_tra(conn):
    return conn.execute("SELECT l.so_lenh, l.ma_cd FROM LENHGOI l JOIN PHIEUSUCKHOE p ON p.ma_cd=l.ma_cd "
                        "AND p.ma_dot=l.ma_dot WHERE l.ma_dot='DOT2026' AND l.kq_giao_nhan='DA_GIAO' "
                        "AND p.kq_phuc_tra IS NULL").fetchone()


def _phuc_tra(c, so_lenh, kq, ly_do=""):
    return post(c, "/suc-khoe/0205", {"dot": "DOT2026", "so_lenh": so_lenh, "kq_phuc_tra": kq, "ly_do": ly_do},
                token_url="/suc-khoe/0205?dot=DOT2026")


# ---------------------------------------------------------------- hồi quy sau /code-review


def test_m02_chua_co_dot_khong_loi_500(as_user, conn):
    c = as_user("N1")
    for t in ("CT_PHIEUSUCKHOE", "PHIEUSUCKHOE", "XETDUYET", "DONTAMHOAN", "DONTINHNGUYEN", "GIAYTRIEUTAP",
              "LENHGOI", "DOTTUYENQUAN"):
        conn.execute("DROP TRIGGER IF EXISTS trg_phieusk_xoa")
        conn.execute("DROP TRIGGER IF EXISTS trg_ctpsk_chot_del")
        conn.execute(f"DELETE FROM {t}")
    conn.commit()
    r = c.get("/suc-khoe/0201")
    assert r.status_code == 302


# ---------------------------------------------------------------- 02.04 công khai kết quả (khoản 6 Điều 40)
CONG_KHAI = "/suc-khoe/0204/cong-khai"


@pytest.mark.parametrize("nhom,ma", [("N1", 403), ("N2", 403), ("N3", 200), ("N4", 403)])
def test_cong_khai_phan_quyen(as_user, nhom, ma):
    assert as_user(nhom).get(_tok(CONG_KHAI)).status_code == ma


def _xem(c):
    return c.get(_tok(CONG_KHAI)).get_data(as_text=True)


def test_cong_khai_get_chua_hien_ban_in(as_user):
    """Danh sách xem kết quả không có mẫu in riêng trong quyển."""
    assert 'class="print-page"' not in as_user("N3").get(_tok(CONG_KHAI)).get_data(as_text=True)


def test_cong_khai_chi_ket_qua_da_chot_khong_lo_cccd(as_user, conn):
    html = _xem(as_user("N3"))
    rows = conn.execute("SELECT c.ho_ten, c.so_cccd, p.da_chot, p.phan_loai_sk FROM PHIEUSUCKHOE p "
                        "JOIN CONGDAN c ON c.ma_cd=p.ma_cd WHERE p.ma_dot=?", (DOT,)).fetchall()
    chot = [r for r in rows if r["da_chot"] == 1 and r["phan_loai_sk"] is not None]
    assert chot
    for r in chot:
        assert r["ho_ten"] in html
    for r in rows:
        assert r["so_cccd"] not in html          # không công khai số CCCD
    assert f"Tổng số {len(chot)} công dân" in html


def test_cong_khai_thoi_han_20_ngay_tu_ngay_chot(as_user, conn):
    c = as_user("N3")
    from test_chungtu import save
    save(c,"0204","CD0138")
    html = c.get(_tok(CONG_KHAI)).get_data(as_text=True)
    assert "từ 04/12/2026 đến 23/12/2026" in html   # 20 ngày tính cả ngày 04/12 và 23/12
    assert "còn 20 ngày" in html and "ước tính" not in html


def test_cong_khai_tinh_tu_lan_chot_dau_tien(as_user, conn):
    conn.execute("INSERT INTO NHATKY_HOATDONG (ma_hoatdong, ma_nd, tg_thuchien, hanhdong, bang_tacdong, noidung) "
                 "SELECT 'HDTEST0000001', ma_nd, '2026-11-20 08:00:00', 'Duyệt', 'PHIEUSUCKHOE', ? FROM NGUOIDUNG LIMIT 1",
                 (f'{{"ma_dot": "{DOT}", "so_phieu": 1}}',))
    conn.commit()
    c = as_user("N3")
    ma = _phieu_chua_kq(conn)
    _ket_qua(c, ma)
    post(c, "/suc-khoe/0204", {"dot": DOT, "hanh_dong": "chot"}, token_url=_tok("/suc-khoe/0204"))
    html = c.get(_tok(CONG_KHAI)).get_data(as_text=True)
    assert "từ 20/11/2026 đến 09/12/2026" in html and "còn 6 ngày" in html   # chốt bổ sung không gia hạn


def test_cong_khai_du_lieu_cu_uoc_tinh_theo_ngay_ket_luan(as_user, conn):
    assert conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE hanhdong='Duyệt' "
                        "AND bang_tacdong='PHIEUSUCKHOE'").fetchone()[0] == 0
    assert "ước tính theo ngày kết luận khám" in as_user("N3").get(_tok(CONG_KHAI)).get_data(as_text=True)


def test_ks06_cong_khai_loai_phieu_sai_ma(as_user, conn):
    ma, ten = conn.execute("SELECT p.ma_phieu, c.ho_ten FROM PHIEUSUCKHOE p JOIN CONGDAN c ON c.ma_cd=p.ma_cd "
                           "WHERE p.ma_dot=? AND p.da_chot=1 LIMIT 1", (DOT,)).fetchone()
    conn.execute("DROP TRIGGER trg_phieusk_chot")  # giả lập người sửa trực tiếp trong CSDL
    conn.execute("UPDATE PHIEUSUCKHOE SET phan_loai_sk=1 WHERE ma_phieu=?", (ma,))
    conn.commit()
    html = _xem(as_user("N3"))
    assert "KS06" in html and ma in html
    bang = html.split("<table", 1)[1]
    assert ten not in bang


def test_cong_khai_khong_co_thao_tac_xuat(as_user, conn):
    c = as_user("N3")
    truoc = conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE hanhdong='Xuất báo cáo' "
                         "AND noidung LIKE '%CONG_KHAI_SK%'").fetchone()[0]
    r = post(c, CONG_KHAI, {"dot": DOT}, token_url=_tok(CONG_KHAI))
    assert r.status_code == 405
    sau = conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE hanhdong='Xuất báo cáo' "
                       "AND noidung LIKE '%CONG_KHAI_SK%'").fetchone()[0]
    assert sau == truoc


def test_cong_khai_chua_chot_khong_ghi_nhat_ky(as_user, conn):
    conn.execute("DROP TRIGGER trg_phieusk_chot")
    conn.execute("UPDATE PHIEUSUCKHOE SET da_chot=0 WHERE ma_dot=?", (DOT,))
    conn.commit()
    c = as_user("N3")
    truoc = conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG").fetchone()[0]
    html = _xem(c)
    assert "Chưa có kết quả khám đã chốt" in html
    assert conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG").fetchone()[0] == truoc


def test_cong_khai_dot_khong_ton_tai(as_user):
    assert as_user("N3").get(CONG_KHAI + "?dot=KHONGCO").status_code == 404
