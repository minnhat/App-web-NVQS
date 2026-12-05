"""Giai đoạn 5: M02 Quản lý tuyển chọn sức khỏe (02.01–02.05) – KS02, KS03, KS06, KS09."""
import pytest

import core
from conftest import post

DOT = "DOT2027"
N1_URLS = ["/suc-khoe/0201", "/suc-khoe/0203"]
N3_URLS = ["/suc-khoe/0202", "/suc-khoe/0204", "/suc-khoe/0205"]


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


def test_02_01_ghi_chi_tieu(as_user, conn):
    c = as_user("N1")
    r = post(c, "/suc-khoe/0201", _chi_tieu(chi_tieu="14"), token_url=_tok("/suc-khoe/0201"))
    assert "Đã ghi chỉ tiêu 14" in r.get_data(as_text=True)
    assert conn.execute("SELECT chi_tieu FROM DOTTUYENQUAN WHERE ma_dot=?", (DOT,)).fetchone()[0] == 14
    log = conn.execute("SELECT noidung FROM NHATKY_HOATDONG WHERE bang_tacdong='DOTTUYENQUAN'").fetchone()[0]
    assert '"truoc"' in log and '"sau"' in log


@pytest.mark.parametrize("kw,loi", [({"chi_tieu": "0"}, "số nguyên dương"),
                                    ({"ngay_kham_tu": "2026-10-01"}, "01/11 – 31/12"),
                                    ({"ngay_giao_quan": "2026-12-01"}, "sau thời gian khám")])
def test_02_01_chi_tieu_sai(as_user, conn, kw, loi):
    r = post(as_user("N1"), "/suc-khoe/0201", _chi_tieu(**kw), token_url=_tok("/suc-khoe/0201"))
    assert loi in r.get_data(as_text=True).lower()
    assert conn.execute("SELECT chi_tieu FROM DOTTUYENQUAN WHERE ma_dot=?", (DOT,)).fetchone()[0] == 12


def test_02_01_khong_sua_dot_cu(as_user, conn):
    r = post(as_user("N1"), "/suc-khoe/0201", _chi_tieu(dot="DOT2026"), token_url="/suc-khoe/0201?dot=DOT2026")
    assert "đợt tuyển quân đang thực hiện" in r.get_data(as_text=True)


def _nguon(conn):
    co = {r[0] for r in conn.execute("SELECT ma_cd FROM GIAYTRIEUTAP WHERE loai_giay='SO_TUYEN' AND ma_dot=?", (DOT,))}
    return [r["ma_cd"] for r in core.nguon_so_tuyen(conn, DOT) if r["ma_cd"] not in co]


def _giay(c, url, ma_cd, co_mat, ngay_ky="2026-12-04"):
    return post(c, url, {"dot": DOT, "ma_cd": ma_cd, "ngay_ky": ngay_ky, "nguoi_ky": "Chủ tịch UBND xã",
                         "thoi_gian_co_mat": co_mat, "dia_diem": "Trạm y tế xã"}, token_url=_tok(url))


def test_ks09_02_01_giao_duoi_15_ngay(as_user, conn):
    ma = _nguon(conn)[0]
    r = _giay(as_user("N1"), "/suc-khoe/0201", ma, "2026-12-10T07:30")
    assert "KS09" in r.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay='SO_TUYEN'", (ma,)).fetchone()


def test_02_01_lap_giay_so_tuyen(as_user, conn):
    ma = _nguon(conn)[0]
    r = _giay(as_user("N1"), "/suc-khoe/0201", ma, "2026-12-20T07:30")
    assert "Đã lập 1 giấy" in r.get_data(as_text=True)
    g = conn.execute("SELECT * FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay='SO_TUYEN'", (ma,)).fetchone()
    assert g["ma_dot"] == DOT and g["so_giay"].startswith("GTT-SO-") and g["co_mat"] is None


def test_02_01_tu_choi_ngoai_nguon(as_user, conn):
    ma = conn.execute("SELECT ma_cd FROM CONGDAN WHERE tinh_trang='TAM_HOAN' LIMIT 1").fetchone()[0]
    r = _giay(as_user("N1"), "/suc-khoe/0201", ma, "2026-12-20T07:30")
    assert "không thuộc nguồn sơ tuyển" in r.get_data(as_text=True)


# ---------------------------------------------------------------- 02.02
def _vang_so_tuyen(conn):
    return conn.execute("SELECT ma_cd FROM GIAYTRIEUTAP WHERE loai_giay='SO_TUYEN' AND ma_dot=? AND co_mat=0 "
                        "ORDER BY ma_cd", (DOT,)).fetchall()


def _so_tuyen(c, ma_cd, kl="DAT", co_mat="1"):
    return post(c, "/suc-khoe/0202", {"dot": DOT, "ma_cd": ma_cd, "kl_so_tuyen": kl, "co_mat": co_mat,
                                      "tien_su_gd": "Không", "tien_su_bt": "Không"}, token_url=_tok("/suc-khoe/0202"))


def test_02_02_ghi_ket_luan_so_tuyen(as_user, conn):
    ma = _vang_so_tuyen(conn)[0][0]
    r = _so_tuyen(as_user("N3"), ma, "MIEN")
    assert "chuyển Hội đồng NVQS xét miễn" in r.get_data(as_text=True)
    p = conn.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot=?", (ma, DOT)).fetchone()
    assert p["kl_so_tuyen"] == "MIEN" and p["ma_nd"] == "ND03" and p["ma_phieu"].startswith("PSK")
    assert conn.execute("SELECT co_mat FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay='SO_TUYEN'", (ma,)).fetchone()[0] == 1


def test_02_02_chua_den_ngay_so_tuyen(as_user, conn):
    c = as_user("N1")
    ma = _nguon(conn)[0]
    _giay(c, "/suc-khoe/0201", ma, "2026-12-20T07:30")
    r = _so_tuyen(as_user("N3"), ma)
    assert "Chưa đến thời gian sơ tuyển" in r.get_data(as_text=True)


def test_ks06_02_02_da_co_ket_qua_kham_khong_sua(as_user, conn):
    ma = conn.execute("SELECT ma_cd FROM PHIEUSUCKHOE WHERE ma_dot=? AND da_chot=1 LIMIT 1", (DOT,)).fetchone()[0]
    r = _so_tuyen(as_user("N3"), ma, "KHONG_DAT")
    assert "KS06" in r.get_data(as_text=True)


def test_02_02_da_co_giay_kham_khong_doi_ket_luan(as_user, conn):
    ma = conn.execute("SELECT p.ma_cd FROM PHIEUSUCKHOE p WHERE p.ma_dot=? AND p.phan_loai_sk IS NULL "
                      "AND p.kl_so_tuyen='DAT' LIMIT 1", (DOT,)).fetchone()[0]
    r = _so_tuyen(as_user("N3"), ma, "KHONG_DAT")
    assert "Đã lập giấy triệu tập khám" in r.get_data(as_text=True)


# ---------------------------------------------------------------- 02.03
def test_02_03_lap_giay_kham_cho_nguoi_dat(as_user, conn):
    ma = _vang_so_tuyen(conn)[0][0]
    _so_tuyen(as_user("N3"), ma, "DAT")
    c = as_user("N1")
    r = _giay(c, "/suc-khoe/0203", ma, "2026-12-25T07:30")
    assert "thời gian khám của đợt" in r.get_data(as_text=True)
    r = _giay(c, "/suc-khoe/0203", ma, "2026-12-19T07:30")
    assert "Đã lập 1 giấy" in r.get_data(as_text=True)
    assert conn.execute("SELECT so_giay FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay='KHAM_SK'",
                        (ma,)).fetchone()[0].startswith("GTT-KH-")


def test_ks09_02_03_khong_dat_so_tuyen_bi_chan(as_user, conn):
    ma = conn.execute("SELECT ma_cd FROM PHIEUSUCKHOE WHERE ma_dot=? AND kl_so_tuyen='KHONG_DAT' LIMIT 1",
                      (DOT,)).fetchone()[0]
    r = _giay(as_user("N1"), "/suc-khoe/0203", ma, "2026-12-19T07:30")
    assert "chưa đạt sơ tuyển" in r.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay='KHAM_SK'", (ma,)).fetchone()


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


def test_02_04_luu_ket_qua_phan_loai_diem_lon_nhat(as_user, conn):
    ma = _phieu_chua_kq(conn)
    r = _ket_qua(as_user("N3"), ma)
    assert "sức khỏe loại 3" in r.get_data(as_text=True)
    p = conn.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_phieu=?", (ma,)).fetchone()
    assert p["phan_loai_sk"] == 3 and p["chieu_cao"] == 170 and p["da_chot"] == 0
    assert conn.execute("SELECT COUNT(*) FROM CT_PHIEUSUCKHOE WHERE ma_phieu=?", (ma,)).fetchone()[0] == 8


@pytest.mark.parametrize("kw,loi", [
    ({"diem": (7, 1, 1, 1, 1, 1, 1, 1)}, "từ 1 đến 6"),
    ({"chieu_cao": "90"}, "chiều cao"),
    ({"huyet_ap": "abc"}, "huyết áp"),
    ({"ngay_ket_luan": "2026-10-20"}, "thời gian khám"),
    ({"ngay_ket_luan": "2026-12-10"}, "không sau ngày hiện tại"),
])
def test_ks03_02_04_gia_tri_sai(as_user, conn, kw, loi):
    ma = _phieu_chua_kq(conn)
    r = _ket_qua(as_user("N3"), ma, **kw)
    assert loi in r.get_data(as_text=True).lower()
    assert conn.execute("SELECT phan_loai_sk FROM PHIEUSUCKHOE WHERE ma_phieu=?", (ma,)).fetchone()[0] is None


def test_ks06_02_04_da_chot_khong_sua(as_user, conn):
    ma, pl = conn.execute("SELECT ma_phieu, phan_loai_sk FROM PHIEUSUCKHOE WHERE ma_dot=? AND da_chot=1 LIMIT 1",
                          (DOT,)).fetchone()
    r = _ket_qua(as_user("N3"), ma, diem=(6, 6, 6, 6, 6, 6, 6, 6))
    assert "KS06" in r.get_data(as_text=True)
    assert conn.execute("SELECT phan_loai_sk FROM PHIEUSUCKHOE WHERE ma_phieu=?", (ma,)).fetchone()[0] == pl


def test_ks06_02_04_chot_va_ma_kiem_tra(as_user, conn):
    c = as_user("N3")
    ma = _phieu_chua_kq(conn)
    _ket_qua(c, ma)
    cho = conn.execute("SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_dot=? AND da_chot=0 AND phan_loai_sk IS NOT NULL",
                       (DOT,)).fetchone()[0]
    r = post(c, "/suc-khoe/0204", {"dot": DOT, "hanh_dong": "chot"}, token_url=_tok("/suc-khoe/0204"))
    assert f"Đã chốt {cho} kết quả" in r.get_data(as_text=True)
    p = conn.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_phieu=?", (ma,)).fetchone()
    assert p["da_chot"] == 1 and core.psk_dung_ma(conn, p)
    assert "KS06" in _ket_qua(c, ma).get_data(as_text=True)


def test_02_04_ghi_vang_kham(as_user, conn):
    ma = _phieu_chua_kq(conn)
    post(as_user("N3"), "/suc-khoe/0204", {"dot": DOT, "hanh_dong": "vang", "ma_phieu": ma},
         token_url=_tok("/suc-khoe/0204"))
    assert conn.execute("SELECT g.co_mat FROM GIAYTRIEUTAP g JOIN PHIEUSUCKHOE p ON p.ma_cd=g.ma_cd AND "
                        "p.ma_dot=g.ma_dot WHERE p.ma_phieu=? AND g.loai_giay='KHAM_SK'", (ma,)).fetchone()[0] == 0


# ---------------------------------------------------------------- 02.05
def _lenh_cho_phuc_tra(conn):
    return conn.execute("SELECT l.so_lenh, l.ma_cd FROM LENHGOI l JOIN PHIEUSUCKHOE p ON p.ma_cd=l.ma_cd "
                        "AND p.ma_dot=l.ma_dot WHERE l.ma_dot='DOT2026' AND l.kq_giao_nhan='DA_GIAO' "
                        "AND p.kq_phuc_tra IS NULL").fetchone()


def _phuc_tra(c, so_lenh, kq, ly_do=""):
    return post(c, "/suc-khoe/0205", {"dot": "DOT2026", "so_lenh": so_lenh, "kq_phuc_tra": kq, "ly_do": ly_do},
                token_url="/suc-khoe/0205?dot=DOT2026")


def test_02_05_tra_ve_chuyen_bu_doi(as_user, conn):
    so, ma = _lenh_cho_phuc_tra(conn)
    c = as_user("N3")
    assert "lý do trả về" in _phuc_tra(c, so, "TRA_VE").get_data(as_text=True)
    r = _phuc_tra(c, so, "TRA_VE", "Phát hiện bệnh thuộc diện không đủ sức khỏe")
    assert "chuyển danh sách bù đổi" in r.get_data(as_text=True)
    assert conn.execute("SELECT kq_giao_nhan FROM LENHGOI WHERE so_lenh=?", (so,)).fetchone()[0] == "TRA_VE"
    cd = conn.execute("SELECT * FROM CONGDAN WHERE ma_cd=?", (ma,)).fetchone()
    assert cd["tinh_trang"] == "DA_DK" and cd["nam_nhap_ngu"] is None
    assert so in c.get("/suc-khoe/0205?dot=DOT2026").get_data(as_text=True)
    # Ghi lại bị chặn
    assert "Chỉ phúc tra công dân đã giao" in _phuc_tra(c, so, "DAT").get_data(as_text=True)
    assert conn.execute("SELECT kq_phuc_tra FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot='DOT2026'",
                        (ma,)).fetchone()[0] == "TRA_VE"


def test_02_05_chi_phuc_tra_nguoi_da_giao(as_user, conn):
    so = conn.execute("SELECT so_lenh FROM LENHGOI WHERE kq_giao_nhan='TRA_VE' LIMIT 1").fetchone()[0]
    r = _phuc_tra(as_user("N3"), so, "DAT")
    assert "Chỉ phúc tra công dân đã giao" in r.get_data(as_text=True)


def test_02_05_phuc_tra_dat(as_user, conn):
    so, ma = _lenh_cho_phuc_tra(conn)
    c = as_user("N3")
    _phuc_tra(c, so, "DAT")
    assert "không ghi lại" in _phuc_tra(c, so, "TRA_VE", "x").get_data(as_text=True)
    assert conn.execute("SELECT kq_phuc_tra FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot='DOT2026'",
                        (ma,)).fetchone()[0] == "DAT"
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma,)).fetchone()[0] == "DA_NHAP_NGU"


# ---------------------------------------------------------------- hồi quy sau /code-review
def test_02_01_khong_ha_chi_tieu_duoi_so_chinh_thuc(as_user, conn):
    # 2 người đủ điều kiện (đã chốt khám, chính trị đạt) được đưa vào diện gọi chính thức
    ds = [r[0] for r in conn.execute(
        "SELECT p.ma_cd FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd WHERE p.ma_dot=? AND p.da_chot=1 "
        "AND l.kl_chinh_tri='DAT' LIMIT 2", (DOT,))]
    for i, ma in enumerate(ds):
        conn.execute("INSERT INTO XETDUYET (ma_xd, ma_cd, ma_dot, du_dieu_kien, dien_goi, ma_nd, ten_nd) "
                     "VALUES (?,?,?,1,'CHINH_THUC','ND02','Trần Thị Bình')", (f"XDT{i}", ma, DOT))
    conn.commit()
    r = post(as_user("N1"), "/suc-khoe/0201", _chi_tieu(chi_tieu="1"), token_url=_tok("/suc-khoe/0201"))
    assert "chỉ tiêu không được nhỏ hơn" in r.get_data(as_text=True)
    assert conn.execute("SELECT chi_tieu FROM DOTTUYENQUAN WHERE ma_dot=?", (DOT,)).fetchone()[0] == 12


def test_02_01_khong_doi_thoi_gian_kham_khi_da_co_giay_kham(as_user, conn):
    r = post(as_user("N1"), "/suc-khoe/0201", _chi_tieu(ngay_kham_tu="2026-11-20"), token_url=_tok("/suc-khoe/0201"))
    assert "không đổi thời gian khám" in r.get_data(as_text=True)
    r = post(as_user("N1"), "/suc-khoe/0201", _chi_tieu(ngay_giao_quan="2027-03-01"), token_url=_tok("/suc-khoe/0201"))
    assert "không đổi ngày giao quân" in r.get_data(as_text=True)


def test_02_03_dot_chua_co_thoi_gian_kham(as_user, conn):
    ma = _vang_so_tuyen(conn)[0][0]
    _so_tuyen(as_user("N3"), ma, "DAT")
    conn.execute("UPDATE DOTTUYENQUAN SET ngay_kham_tu=NULL, ngay_kham_den=NULL WHERE ma_dot=?", (DOT,))
    conn.commit()
    r = _giay(as_user("N1"), "/suc-khoe/0203", ma, "2027-06-01T07:30")
    assert "chưa có thời gian khám" in r.get_data(as_text=True)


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


def test_02_02_tien_su_qua_dai(as_user, conn):
    ma = _vang_so_tuyen(conn)[0][0]
    r = post(as_user("N3"), "/suc-khoe/0202", {"dot": DOT, "ma_cd": ma, "kl_so_tuyen": "DAT", "co_mat": "1",
                                               "tien_su_gd": "x" * 301}, token_url=_tok("/suc-khoe/0202"))
    assert "tối đa 300" in r.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot=?", (ma, DOT)).fetchone()


def test_02_04_vong_nguc_sai(as_user, conn):
    assert "vòng ngực" in _ket_qua(as_user("N3"), _phieu_chua_kq(conn), vong_nguc="-5").get_data(as_text=True).lower()


def test_02_05_khong_phuc_tra_dot_cu(as_user, conn):
    so = conn.execute("SELECT so_lenh FROM LENHGOI WHERE ma_dot='DOT2025' LIMIT 1").fetchone()[0]
    r = post(as_user("N3"), "/suc-khoe/0205", {"dot": "DOT2025", "so_lenh": so, "kq_phuc_tra": "TRA_VE",
                                               "ly_do": "x"}, token_url="/suc-khoe/0205?dot=DOT2025")
    assert "đợt vừa giao quân" in r.get_data(as_text=True)


# ---------------------------------------------------------------- 02.04 công khai kết quả (khoản 6 Điều 40)
CONG_KHAI = "/suc-khoe/0204/cong-khai"


@pytest.mark.parametrize("nhom,ma", [("N1", 403), ("N2", 403), ("N3", 200), ("N4", 403)])
def test_cong_khai_phan_quyen(as_user, nhom, ma):
    assert as_user(nhom).get(_tok(CONG_KHAI)).status_code == ma


def _xuat(c):
    return post(c, CONG_KHAI, {"dot": DOT}, token_url=_tok(CONG_KHAI)).get_data(as_text=True)


def test_cong_khai_get_chua_hien_ban_in(as_user):
    """KS04: bản in chỉ hiện sau khi bấm Xuất (đã ghi nhật ký), không in lén từ trang xem."""
    assert 'class="print-page"' not in as_user("N3").get(_tok(CONG_KHAI)).get_data(as_text=True)


def test_cong_khai_chi_ket_qua_da_chot_khong_lo_cccd(as_user, conn):
    html = _xuat(as_user("N3"))
    rows = conn.execute("SELECT c.ho_ten, c.so_cccd, p.da_chot, p.phan_loai_sk FROM PHIEUSUCKHOE p "
                        "JOIN CONGDAN c ON c.ma_cd=p.ma_cd WHERE p.ma_dot=?", (DOT,)).fetchall()
    chot = [r for r in rows if r["da_chot"] == 1 and r["phan_loai_sk"] is not None]
    assert chot
    for r in chot:
        assert r["ho_ten"] in html
    for r in rows:
        assert r["so_cccd"] not in html          # không công khai số CCCD
    assert f"Tổng số: {len(chot)} công dân" in html


def test_cong_khai_thoi_han_20_ngay_tu_ngay_chot(as_user, conn):
    c = as_user("N3")
    ma = _phieu_chua_kq(conn)
    _ket_qua(c, ma)
    post(c, "/suc-khoe/0204", {"dot": DOT, "hanh_dong": "chot"}, token_url=_tok("/suc-khoe/0204"))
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
    html = _xuat(as_user("N3"))
    assert "KS06" in html and ma in html
    bang = html.split('class="print-page"', 1)[1]
    assert ten not in bang


def test_cong_khai_xuat_ghi_nhat_ky(as_user, conn):
    c = as_user("N3")
    truoc = conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE hanhdong='Xuất báo cáo' "
                         "AND noidung LIKE '%CONG_KHAI_SK%'").fetchone()[0]
    r = post(c, CONG_KHAI, {"dot": DOT}, token_url=_tok(CONG_KHAI))
    assert r.status_code == 200 and "Đã ghi nhật ký" in r.get_data(as_text=True)
    sau = conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE hanhdong='Xuất báo cáo' "
                       "AND noidung LIKE '%CONG_KHAI_SK%'").fetchone()[0]
    assert sau == truoc + 1


def test_cong_khai_chua_chot_khong_ghi_nhat_ky(as_user, conn):
    conn.execute("DROP TRIGGER trg_phieusk_chot")
    conn.execute("UPDATE PHIEUSUCKHOE SET da_chot=0 WHERE ma_dot=?", (DOT,))
    conn.commit()
    c = as_user("N3")
    truoc = conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG").fetchone()[0]
    html = post(c, CONG_KHAI, {"dot": DOT}, token_url=_tok(CONG_KHAI)).get_data(as_text=True)
    assert "Chưa có kết quả khám đã chốt" in html
    assert conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG").fetchone()[0] == truoc


def test_cong_khai_dot_khong_ton_tai(as_user):
    assert as_user("N3").get(CONG_KHAI + "?dot=KHONGCO").status_code == 404
