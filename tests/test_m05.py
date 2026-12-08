"""Giai đoạn 8: M05 Báo cáo MB08 (05.01), MB10 (05.02) – KS02, KS04, KS08, KS12."""
import re

import pytest

from conftest import post

DOT = "DOT2027"


@pytest.mark.parametrize("nhom,url", [("N1", "/bao-cao/0501"), ("N3", "/bao-cao/0501"), ("N4", "/bao-cao/0501"),
                                      ("N2", "/bao-cao/0502"), ("N3", "/bao-cao/0502"), ("N4", "/bao-cao/0502")])
def test_ks02_phan_quyen_m05(as_user, nhom, url):
    assert as_user(nhom).get(url).status_code == 403


def _so_dong(html):
    return len(re.findall(r"<tr><td>\d+</td><td>", html.split("II. DANH SÁCH")[1]))


def test_05_01_mb08_chi_ket_qua_da_thong_qua(as_user, conn):
    from test_chungtu import DU_XAC_NHAN, save
    c = as_user("N2")
    assert _so_dong(c.get("/bao-cao/0501?dot=DOT2027").get_data(as_text=True)) == 0
    save(c,"0305",DU_XAC_NHAN)
    assert _so_dong(c.get("/bao-cao/0501?dot=DOT2027").get_data(as_text=True)) == 1


def test_ks12_05_01_bo_ban_ghi_sai_ma(as_user, conn):
    c = as_user("N2")
    html = c.get("/bao-cao/0501?dot=DOT2026").get_data(as_text=True)
    so = _so_dong(html)
    ma = conn.execute("SELECT ma_xd FROM XETDUYET WHERE ma_dot='DOT2026' AND du_dieu_kien=1 LIMIT 1").fetchone()[0]
    conn.execute("UPDATE XETDUYET SET dien_goi='DU_PHONG' WHERE ma_xd=?", (ma,))
    conn.commit()
    html = c.get("/bao-cao/0501?dot=DOT2026").get_data(as_text=True)
    assert "sai mã kiểm tra" in html and ma in html and _so_dong(html) == so - 1


def test_ks04_05_01_xuat_bao_cao_ghi_nhat_ky(as_user, conn):
    c = as_user("N2")
    r = post(c, "/bao-cao/0501", {"dot": "DOT2026", "so_bc": "15"}, token_url="/bao-cao/0501?dot=DOT2026")
    html = r.get_data(as_text=True)
    assert "Đã ghi nhật ký xuất báo cáo" in html and "15/BC-HĐNVQS" in html and "data-print" in html
    log = conn.execute("SELECT noidung FROM NHATKY_HOATDONG WHERE hanhdong='Xuất báo cáo'").fetchone()[0]
    assert '"MB08"' in log and "DOT2026" in log


def test_05_02_mb10_tiep_tuc_den_khi_co_su_kien_ket_thuc(as_user):
    c = as_user("N1")
    assert _so_dong(c.get("/bao-cao/0502?nam=2024").get_data(as_text=True)) == 0
    assert _so_dong(c.get("/bao-cao/0502?nam=2030").get_data(as_text=True)) == 19


def test_05_02_tra_ve_khong_con_tai_ngu(as_user, conn):
    from test_chungtu import save
    cid = conn.execute("SELECT ma_cd FROM LENHGOI WHERE kq_giao_nhan='DA_GIAO' LIMIT 1").fetchone()[0]
    c = as_user("N1")
    save(c,"0403",cid,**{"Tình trạng xác nhận":"Trả về"})
    assert _so_dong(c.get("/bao-cao/0502?nam=2026").get_data(as_text=True)) == 18


def test_05_02_ky_sai_khong_loi(as_user):
    r = as_user("N1").get("/bao-cao/0502?loai=quy&quy=7&nam=2026")
    assert r.status_code == 200 and "Kỳ báo cáo không hợp lệ" in r.get_data(as_text=True)


def test_ks04_05_02_xuat_ghi_nhat_ky(as_user, conn):
    post(as_user("N1"), "/bao-cao/0502", {"loai": "quy", "quy": "4", "nam": "2026"},
         token_url="/bao-cao/0502?loai=quy&quy=4&nam=2026")
    log = conn.execute("SELECT noidung FROM NHATKY_HOATDONG WHERE hanhdong='Xuất báo cáo'").fetchone()[0]
    assert '"MB10"' in log and "2026-12-31" in log


def test_ks08_05_01_bo_phieu_kham_bi_sua(as_user, conn):
    c = as_user("N2")
    so = _so_dong(c.get("/bao-cao/0501?dot=DOT2026").get_data(as_text=True))
    ma_cd = conn.execute("SELECT ma_cd FROM XETDUYET WHERE ma_dot='DOT2026' AND du_dieu_kien=1 LIMIT 1").fetchone()[0]
    conn.execute("DROP TRIGGER trg_phieusk_chot")
    conn.execute("UPDATE PHIEUSUCKHOE SET chieu_cao=chieu_cao+1 WHERE ma_cd=? AND ma_dot='DOT2026'", (ma_cd,))
    conn.commit()
    html = c.get("/bao-cao/0501?dot=DOT2026").get_data(as_text=True)
    assert "sai mã kiểm tra" in html and _so_dong(html) == so - 1


def test_05_01_dot_khong_ton_tai_bao_404_khong_ghi_nhat_ky(as_user, conn):
    r = post(as_user("N2"), "/bao-cao/0501", {"dot": "DOT2099", "so_bc": "1"}, token_url="/bao-cao/0501")
    assert r.status_code == 404 and "Không có đợt tuyển quân này" in r.get_data(as_text=True)
    assert conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE hanhdong='Xuất báo cáo'").fetchone()[0] == 0


def test_ks04_05_02_ky_sai_khong_ghi_nhat_ky(as_user, conn):
    r = post(as_user("N1"), "/bao-cao/0502", {"loai": "quy", "quy": "7", "nam": "2026"}, token_url="/bao-cao/0502")
    html = r.get_data(as_text=True)
    assert "Kỳ báo cáo không hợp lệ" in html and "Đã ghi nhật ký" not in html
    assert conn.execute("SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE hanhdong='Xuất báo cáo'").fetchone()[0] == 0
