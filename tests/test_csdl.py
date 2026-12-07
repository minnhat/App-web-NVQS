"""Giai đoạn 2: lược đồ 25 bảng, ràng buộc CSDL, dữ liệu giả lập (Bảng 5.1), hàm lõi."""
import sqlite3
from datetime import date

import pytest

from backend import core
from backend import rights

BANG = ["THON", "DOTTUYENQUAN", "TRUONGHOP", "CHITIEUSK", "CONGDAN", "GIAYTRIEUTAP", "LYLICH",
        "CT_LYLICH", "GIAYCHUNGNHAN", "BIENDONG", "DONTAMHOAN", "DONTINHNGUYEN", "PHIEUSUCKHOE",
        "CT_PHIEUSUCKHOE", "XETDUYET", "LENHGOI", "NHOMNGUOIDUNG", "NGUOIDUNG", "QUYEN", "PHANQUYEN",
        "NHATKY_DANGNHAP", "NHATKY_HOATDONG", "DOICHIEU", "CANHBAO", "XACMINH"]


def test_du_25_bang(conn):
    co = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert set(BANG) <= co


def test_truong_kiem_soat_bang_4_10(conn):
    def cot(b):
        return {r[1] for r in conn.execute(f"PRAGMA table_info({b})")}
    assert {"da_chot", "ma_kiem_tra", "ma_nd", "ten_nd"} <= cot("PHIEUSUCKHOE")
    assert {"tt_tam_hoan", "tt_xet_duyet", "ma_kiem_tra"} <= cot("XETDUYET")
    assert {"nguoi_nhan_xet", "ma_nd_xm"} <= cot("LYLICH")
    assert "co_mat" in cot("GIAYTRIEUTAP") and "co_mat" in cot("LENHGOI")


def test_du_lieu_gia_lap_bang_5_1(conn):
    assert conn.execute("SELECT COUNT(*) FROM THON").fetchone()[0] == 6
    assert conn.execute("SELECT COUNT(*) FROM CONGDAN").fetchone()[0] == 138
    nam = [r[0] for r in conn.execute("SELECT nam_tuyen_quan FROM DOTTUYENQUAN ORDER BY 1")]
    assert nam == [2025, 2026, 2027]
    # Đợt 2027 đang ở bước 3 – 4: đã có kết quả khám, chưa có xét duyệt đủ điều kiện, chưa có lệnh gọi
    assert conn.execute("SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_dot='DOT2027' AND phan_loai_sk IS NOT NULL").fetchone()[0] > 0
    assert conn.execute("SELECT COUNT(*) FROM XETDUYET WHERE ma_dot='DOT2027' AND du_dieu_kien=1").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM LENHGOI WHERE ma_dot='DOT2027'").fetchone()[0] == 0


def test_tai_khoan_thu_va_phan_quyen(conn):
    users = {r["tendangnhap"]: r["ma_nhom"] for r in conn.execute("SELECT * FROM NGUOIDUNG")}
    assert users == {"troly": "N1", "hoidong": "N2", "yte": "N3", "quantri": "N4"}
    q = {(r[0], r[1]) for r in conn.execute("SELECT ma_nhom, ma_quyen FROM PHANQUYEN")}
    assert ("N3", "Q030305") not in q and ("N2", "Q030305") in q
    assert ("N1", "Q030304") not in q and ("N2", "Q030304") in q
    assert ("N4", "Q0007") in q and ("N1", "Q0007") not in q
    assert len(rights.CHUC_NANG) == 32


def test_mat_khau_luu_dang_bam(conn):
    mk = conn.execute("SELECT matkhau FROM NGUOIDUNG WHERE tendangnhap='troly'").fetchone()[0]
    assert "Demo@2026" not in mk and core.check_pw(mk, "Demo@2026")


def test_cccd_phai_12_chu_so(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE CONGDAN SET so_cccd='12345678901' WHERE ma_cd='CD0001'")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE CONGDAN SET so_cccd='12345678901A' WHERE ma_cd='CD0001'")


def test_cccd_khong_trung(conn):
    so = conn.execute("SELECT so_cccd FROM CONGDAN WHERE ma_cd='CD0002'").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE CONGDAN SET so_cccd=? WHERE ma_cd='CD0001'", (so,))


def test_giay_trieu_tap_15_ngay_rang_buoc_csdl(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO GIAYTRIEUTAP VALUES ('X1','SO_TUYEN','CD0130','DOT2027','2026-12-01','A',"
                     "'2026-12-10 07:00:00','B',NULL,'ND01','A')")


def test_trigger_ks06_chot_khong_sua(conn):
    ma = conn.execute("SELECT ma_phieu FROM PHIEUSUCKHOE WHERE da_chot=1 LIMIT 1").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE PHIEUSUCKHOE SET phan_loai_sk=1 WHERE ma_phieu=?", (ma,))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE CT_PHIEUSUCKHOE SET diem=1 WHERE ma_phieu=?", (ma,))


def test_trigger_ks08_chua_kl_chinh_tri(conn):
    ma_cd = conn.execute("SELECT p.ma_cd FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd "
                         "WHERE p.ma_dot='DOT2027' AND p.da_chot=1 AND l.kl_chinh_tri IS NULL LIMIT 1").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO XETDUYET (ma_xd, ma_cd, ma_dot, du_dieu_kien, ma_nd, ten_nd) "
                     "VALUES ('XT1', ?, 'DOT2027', 1, 'ND02', 'x')", (ma_cd,))


def test_trigger_ks10_bu_doi_chi_cho_lenh_tra_ve(conn):
    lenh = conn.execute("SELECT so_lenh FROM LENHGOI WHERE kq_giao_nhan='DA_GIAO' LIMIT 1").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO LENHGOI VALUES ('LGX','CD0001','DOT2026',?,'2026-03-01','A',"
                     "'2026-03-20 07:00:00','B',NULL,NULL,NULL,NULL,'ND01','A')", (lenh,))


def test_ma_kiem_tra_phat_hien_sua_truc_tiep(conn):
    row = conn.execute("SELECT * FROM PHIEUSUCKHOE WHERE da_chot=1 LIMIT 1").fetchone()
    assert core.psk_dung_ma(conn, row)
    conn.execute("DROP TRIGGER trg_phieusk_chot")  # giả lập người sửa trực tiếp trong CSDL
    conn.execute("UPDATE PHIEUSUCKHOE SET chieu_cao=chieu_cao+1 WHERE ma_phieu=?", (row["ma_phieu"],))
    row2 = conn.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_phieu=?", (row["ma_phieu"],)).fetchone()
    assert not core.psk_dung_ma(conn, row2)


@pytest.mark.parametrize("ns,td,ok", [
    ("2009-02-20", "12/12", True),    # vừa đủ 18 tại ngày giao quân
    ("2009-02-21", "12/12", False),   # chưa đủ 18
    ("2001-02-21", "12/12", True),    # còn 25 tuổi
    ("2001-02-20", "12/12", False),   # đã 26
    ("1999-03-01", "Đại học", True),  # 27 với ĐH
    ("1999-02-20", "Đại học", False),  # 28
])
def test_do_tuoi_goi_dieu_30(ns, td, ok):
    assert core.trong_do_tuoi_goi(ns, td, "2027-02-20") is ok


def test_kiem_15_ngay():
    assert core.kiem_15("2026-12-01", "2026-12-16") is None
    assert "KS09" in core.kiem_15("2026-12-01", "2026-12-15")


def test_check_cd_ks03(conn):
    loi = core.check_cd(conn, {"so_cccd": "0123", "ho_ten": "", "ngay_sinh": "x", "noi_thuong_tru": "", "ma_thon": ""})
    assert any("12 chữ số" in e for e in loi) and len(loi) == 5
    assert core.today() == date(2026, 12, 4)


# ---- Hồi quy sau /code-review giai đoạn 2
def test_ks06_khong_bo_chot_khong_xoa_chi_tiet(conn):
    ma = conn.execute("SELECT ma_phieu FROM PHIEUSUCKHOE WHERE da_chot=1 LIMIT 1").fetchone()[0]
    for sql in ("UPDATE PHIEUSUCKHOE SET da_chot=0 WHERE ma_phieu=?",
                "UPDATE PHIEUSUCKHOE SET kl_so_tuyen='MIEN' WHERE ma_phieu=?",
                "DELETE FROM CT_PHIEUSUCKHOE WHERE ma_phieu=?"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql, (ma,))


def test_ks09_ngay_sai_dinh_dang_bi_chan(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO GIAYTRIEUTAP VALUES ('X2','SO_TUYEN','CD0130','DOT2027','01/12/2026','A',"
                     "'2026-12-02 07:00:00','B',NULL,'ND01','A')")


def test_ks08_khong_chuyen_ket_qua_sang_cong_dan_khac(conn):
    ma_xd = conn.execute("SELECT ma_xd FROM XETDUYET WHERE du_dieu_kien=1 LIMIT 1").fetchone()[0]
    cd = conn.execute("SELECT l.ma_cd FROM LYLICH l WHERE kl_chinh_tri IS NULL LIMIT 1").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE XETDUYET SET ma_cd=? WHERE ma_xd=?", (cd, ma_xd))


def test_cccd_chu_so_unicode_bi_tu_choi(conn):
    loi = core.check_cd(conn, {"so_cccd": "１２３４５６７８９０１２", "ho_ten": "A", "ngay_sinh": "2008-01-01",
                               "noi_thuong_tru": "x", "ma_thon": "T01"})
    assert any("12 chữ số" in e for e in loi)


def test_tuoi_dau_vao_sai_khong_loi_500():
    import unicodedata
    assert core.trong_do_tuoi_goi("", "12/12", "2027-02-20") is False
    assert core.trong_do_tuoi_dang_ky("abc", None, 2026) is False
    assert core.co_cd_dh(unicodedata.normalize("NFD", "Đại học"))
    assert core.trong_do_tuoi_dang_ky("2001-12-15", "12/12", 2027)
