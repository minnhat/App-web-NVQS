"""Giai đoạn 9: M07 ISR – 07.01 đối chiếu, 07.02 phân tích nguồn, 07.03 giám sát (7 quy tắc), 07.04 xác minh."""
import io
import json

import pytest

from conftest import post


def _dem(conn, sql, args=()):
    return conn.execute(sql, args).fetchone()[0]


# ---------------------------------------------------------------- KS02
@pytest.mark.parametrize("nhom,url,ma", [
    ("N2", "/isr/0701", 403), ("N3", "/isr/0701", 403), ("N4", "/isr/0701", 403),
    ("N2", "/isr/0702", 200), ("N3", "/isr/0702", 403), ("N4", "/isr/0702", 403),
    ("N2", "/isr/0703", 403), ("N3", "/isr/0703", 403), ("N4", "/isr/0703", 403),
    ("N2", "/isr/0704", 403), ("N3", "/isr/0704", 403), ("N4", "/isr/0704", 403),
    ("N1", "/isr/0701", 200), ("N1", "/isr/0702", 200), ("N1", "/isr/0703", 200), ("N1", "/isr/0704", 200)])
def test_ks02_phan_quyen_m07(as_user, nhom, url, ma):
    assert as_user(nhom).get(url).status_code == ma


# ---------------------------------------------------------------- 07.01
def _tep_csv(conn):
    a, b = conn.execute("SELECT * FROM CONGDAN ORDER BY ma_cd LIMIT 2").fetchall()
    dong = ["so_cccd,ho_ten,ngay_sinh,ma_thon",
            f"{a['so_cccd']},{a['ho_ten'].upper()},{a['ngay_sinh']},{a['ma_thon']}",   # khớp (không phân biệt hoa thường)
            f"{b['so_cccd']},{b['ho_ten']},2001-01-01,{b['ma_thon']}",                 # lệch ngày sinh
            f"099209000001,Công Dân Mới,2009-05-05,{a['ma_thon']}",                     # chưa có hồ sơ
            "12345,Sai CCCD,2009-01-01,",                                               # lỗi
            f"099209000001,Lặp Lại,2009-05-05,{a['ma_thon']}",                          # lỗi trùng trong tệp
            "099209000002,Thôn Sai,2009-05-05,XX99",                                    # lỗi thôn
            "099209000003,Tương Lai,2030-01-01,"]                                       # lỗi ngày sinh
    return "\n".join(dong).encode("utf-8")


def _doi_chieu(c, raw, ten="dan_cu.csv"):
    return post(c, "/isr/0701", {"tep": (io.BytesIO(raw), ten)})


def test_07_01_doi_chieu_khop_moi_lech(as_user, conn):
    r = _doi_chieu(as_user("N1"), _tep_csv(conn))
    html = r.get_data(as_text=True)
    assert "Đối chiếu xong: khớp 1, chưa có trong hồ sơ 1, lệch thông tin 1; bỏ 4 dòng lỗi" in html
    assert "Dòng 5: số CCCD phải gồm 12 chữ số" in html and "lặp lại trong tệp" in html
    assert "không có trong danh mục" in html and "ngày sinh không hợp lệ" in html
    kq = dict(conn.execute("SELECT ket_qua, COUNT(*) FROM DOICHIEU GROUP BY ket_qua").fetchall())
    assert kq == {"KHOP": 1, "LECH": 1, "MOI": 1}
    assert _dem(conn, "SELECT COUNT(*) FROM DOICHIEU WHERE ket_qua='MOI' AND ma_cd IS NULL") == 1
    log = json.loads(conn.execute("SELECT noidung FROM NHATKY_HOATDONG WHERE bang_tacdong='DOICHIEU'").fetchone()[0])
    assert log["MOI"] == 1 and log["dong_loi"] == 4


@pytest.mark.parametrize("raw,ten,thong_bao", [
    (b"so_cccd,ho_ten\n1,2", "a.csv", "Tệp phải có dòng tiêu đề"),
    ("so_cccd,ho_ten,ngay_sinh,ma_thon\n".encode("utf-16"), "a.csv", "Tệp phải mã hóa UTF-8"),
    (b"so_cccd,ho_ten,ngay_sinh,ma_thon\n", "a.txt", "Chỉ nhận tệp .csv"),
])
def test_07_01_tep_sai_khong_ghi(as_user, conn, raw, ten, thong_bao):
    html = _doi_chieu(as_user("N1"), raw, ten).get_data(as_text=True)
    assert thong_bao in html and _dem(conn, "SELECT COUNT(*) FROM DOICHIEU") == 0


def test_07_01_hai_lan_nhap_lien_tiep_khac_ma(as_user, conn):
    c = as_user("N1")
    _doi_chieu(c, _tep_csv(conn))
    _doi_chieu(c, _tep_csv(conn))
    assert _dem(conn, "SELECT COUNT(DISTINCT dot_nhap) FROM DOICHIEU") == 2


# ---------------------------------------------------------------- 07.02
def test_07_02_phan_tich_nguon_theo_thon(as_user, conn):
    c = as_user("N2")
    html = c.get("/isr/0702?dot=DOT2027").get_data(as_text=True)
    so_thon = _dem(conn, "SELECT COUNT(*) FROM THON")
    assert html.count("<tr><td>") == so_thon and "Đủ 17 tuổi năm 2029" in html and "đủ nguồn" in html
    conn.execute("UPDATE DOTTUYENQUAN SET chi_tieu=500 WHERE ma_dot='DOT2027'")
    conn.commit()
    assert "thiếu nguồn" in c.get("/isr/0702?dot=DOT2027").get_data(as_text=True)


def test_07_02_tinh_chi_so(app, conn):
    from backend import core
    from backend import m07
    with app.app_context():
        pt = m07.i_phantich(conn, core.dot(conn, "DOT2027"))
    assert sum(x["tam_hoan"] for x in pt["dong"]) == _dem(conn, "SELECT COUNT(*) FROM CONGDAN WHERE tinh_trang='TAM_HOAN'")
    assert sum(x["so_kham"] for x in pt["dong"]) == _dem(
        conn, "SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE da_chot=1 AND phan_loai_sk IS NOT NULL AND ma_dot<>'DOT2027'")
    assert all(x["du_kien"] == round(x["nguon"] * x["ty_le"]) for x in pt["dong"])
    assert sum(x["den_tuoi"][0] for x in pt["dong"]) == _dem(
        conn, "SELECT COUNT(*) FROM CONGDAN WHERE gioi_tinh='Nam' AND tinh_trang<>'RA_KHOI_DS' "
              "AND substr(ngay_sinh,1,4)='2010'")


# ---------------------------------------------------------------- 07.03
def test_07_03_quet_khi_dang_nhap_moi_ngay_mot_lan(as_user, conn):
    as_user("N1")
    n = _dem(conn, "SELECT COUNT(*) FROM CANHBAO")
    assert n > 0 and _dem(conn, "SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE hanhdong='Kiểm tra' "
                                "AND bang_tacdong='CANHBAO'") == 1
    as_user("N1")
    assert _dem(conn, "SELECT COUNT(*) FROM CANHBAO") == n
    loai = {r[0] for r in conn.execute("SELECT DISTINCT loai_cb FROM CANHBAO")}
    assert {"CHUA_DK", "HET_TH", "TAM_VANG", "VANG_TT", "CHUA_CT"} <= loai


def test_07_03_nhom_khong_quyen_khong_quet(as_user, conn):
    as_user("N3")
    assert _dem(conn, "SELECT COUNT(*) FROM CANHBAO") == 0


def test_07_03_khong_sinh_trung_khi_con_mo(as_user, conn):
    c = as_user("N1")
    n = _dem(conn, "SELECT COUNT(*) FROM CANHBAO")
    html = post(c, "/isr/0703", {"dot": "DOT2027", "hanh_dong": "quet"}, token_url="/isr/0703").get_data(as_text=True)
    assert "0 cảnh báo mới" in html and _dem(conn, "SELECT COUNT(*) FROM CANHBAO") == n


def test_07_03_dong_canh_bao(as_user, conn):
    c = as_user("N1")
    ma = _dem(conn, "SELECT MIN(ma_cb) FROM CANHBAO")
    html = post(c, "/isr/0703", {"dot": "DOT2027", "hanh_dong": "dong", "ma_cb": ma}).get_data(as_text=True)
    assert "Đã đóng cảnh báo." in html
    b = conn.execute("SELECT * FROM CANHBAO WHERE ma_cb=?", (ma,)).fetchone()
    assert b["trang_thai"] == "DA_XL" and b["ma_nd_xl"] and b["ngay_xl"] == "2026-12-04"
    html = post(c, "/isr/0703", {"dot": "DOT2027", "hanh_dong": "dong", "ma_cb": ma}).get_data(as_text=True)
    assert "đã xử lý" in html


def test_07_03_chi_tieu_va_tra_ve(as_user, conn):
    c = as_user("N1")
    conn.execute("UPDATE DOTTUYENQUAN SET chi_tieu=200 WHERE ma_dot='DOT2027'")
    conn.commit()
    post(c, "/isr/0703", {"dot": "DOT2027", "hanh_dong": "quet"}, token_url="/isr/0703")
    post(c, "/isr/0703", {"dot": "DOT2027", "hanh_dong": "quet"}, token_url="/isr/0703")
    assert _dem(conn, "SELECT COUNT(*) FROM CANHBAO WHERE loai_cb='CHI_TIEU' AND ma_cd IS NULL") == 1
    so = conn.execute("SELECT l.so_lenh FROM LENHGOI l JOIN PHIEUSUCKHOE p ON p.ma_cd=l.ma_cd AND p.ma_dot=l.ma_dot "
                      "WHERE l.ma_dot='DOT2026' AND l.kq_giao_nhan='DA_GIAO' AND p.kq_phuc_tra IS NULL").fetchone()[0]
    conn.execute("UPDATE LENHGOI SET kq_giao_nhan='TRA_VE' WHERE so_lenh=?",(so,))
    conn.execute("UPDATE PHIEUSUCKHOE SET kq_phuc_tra='TRA_VE' WHERE ma_dot='DOT2026' AND ma_cd=(SELECT ma_cd FROM LENHGOI WHERE so_lenh=?)",(so,))
    conn.commit()
    c = as_user("N1")
    post(c, "/isr/0703", {"dot": "DOT2026", "hanh_dong": "quet"}, token_url="/isr/0703?dot=DOT2026")
    assert _dem(conn, "SELECT COUNT(*) FROM CANHBAO WHERE loai_cb='TRA_VE'") >= 1


def test_07_03_chua_dk_chi_sau_thang_4(app, conn, monkeypatch):
    from backend import core
    from backend import m07
    d = core.dot(conn, "DOT2027")
    assert len(m07._r_chua_dk(conn, d)) == _dem(conn, "SELECT COUNT(*) FROM CONGDAN WHERE tinh_trang='TRONG_DIEN'")
    monkeypatch.setenv("NVQS_TODAY", "2026-04-15")
    assert m07._r_chua_dk(conn, d) == []


# ---------------------------------------------------------------- 07.04
def _giao(c, nguon=None, **kw):
    data = {"hanh_dong": "giao", "nguon": nguon, "noi_dung_xm": "Xác minh tình hình công dân",
            "nguoi_thuc_hien": "Thôn đội trưởng", "han_xm": "2026-12-15", **kw}
    return post(c, "/isr/0704", data).get_data(as_text=True)


@pytest.mark.parametrize("kw,thong_bao", [
    ({"nguoi_thuc_hien": ""}, "Phải nhập nội dung cần xác minh và người thực hiện"),
    ({"han_xm": "2026-12-01"}, "Hạn báo cáo phải là ngày hợp lệ"),
    ({"noi_dung_xm": "x" * 301}, "tối đa 300 ký tự"),
    ({"nguon": "cb:99999"}, "Chọn cảnh báo đang mở"),
    ({"nguon": "abc"}, "Chọn cảnh báo đang mở"),
])
def test_07_04_giao_kiem_tra_dau_vao(as_user, conn, kw, thong_bao):
    c = as_user("N1")
    ma = _dem(conn, "SELECT MIN(ma_cb) FROM CANHBAO WHERE ma_cd IS NOT NULL")
    assert thong_bao in _giao(c, **{"nguon": f"cb:{ma}", **kw})
    assert _dem(conn, "SELECT COUNT(*) FROM XACMINH") == 0


def test_07_04_giao_ghi_ket_qua_dong_canh_bao(as_user, conn):
    c = as_user("N1")
    ma = _dem(conn, "SELECT MIN(ma_cb) FROM CANHBAO WHERE loai_cb='CHUA_CT'")
    assert "Đã giao nhiệm vụ xác minh" in _giao(c, f"cb:{ma}")
    assert "Chọn cảnh báo đang mở" in _giao(c, f"cb:{ma}")          # không giao trùng
    html = post(c, "/isr/0703", {"dot": "DOT2027", "hanh_dong": "dong", "ma_cb": ma}).get_data(as_text=True)
    assert "đang được xác minh" in html                              # chỉ đóng qua kết quả xác minh
    xm = _dem(conn, "SELECT ma_xm FROM XACMINH")
    kq = {"hanh_dong": "ket_qua", "ma_xm": xm, "ket_qua_xm": "Đã liên hệ gia đình, hẹn có mặt (giả lập)"}
    assert "Ngày báo cáo phải" in post(c, "/isr/0704", {**kq, "ngay_bc": "2026-12-05"}).get_data(as_text=True)
    html = post(c, "/isr/0704", {**kq, "ngay_bc": "2026-12-04"}).get_data(as_text=True)
    assert "Đã cập nhật nhiệm vụ xác minh. Cảnh báo gốc đã đóng" in html
    x = conn.execute("SELECT * FROM XACMINH WHERE ma_xm=?", (xm,)).fetchone()
    assert x["trang_thai"] == "DA_BC" and x["ngay_bc"] == "2026-12-04"
    assert conn.execute("SELECT trang_thai FROM CANHBAO WHERE ma_cb=?", (ma,)).fetchone()[0] == "DA_XL"
    assert "đã có kết quả" in post(c, "/isr/0704", {**kq, "ngay_bc": "2026-12-04"}).get_data(as_text=True)
    log = conn.execute("SELECT bang_tacdong, noidung FROM NHATKY_HOATDONG WHERE bang_tacdong LIKE 'XACMINH%' "
                       "ORDER BY ma_hoatdong").fetchall()
    assert [r[0] for r in log] == ["XACMINH", "XACMINH,CANHBAO"] and str(xm) in log[1][1]


def test_07_04_giao_tu_thong_tin_lech(as_user, conn):
    c = as_user("N1")
    _doi_chieu(c, _tep_csv(conn))
    ma_dc, ma_cd = conn.execute("SELECT ma_dc, ma_cd FROM DOICHIEU WHERE ket_qua='LECH'").fetchone()
    assert "Đã giao nhiệm vụ xác minh" in _giao(c, f"dc:{ma_dc}")
    x = conn.execute("SELECT * FROM XACMINH").fetchone()
    assert x["ma_cb"] is None and x["ma_cd"] == ma_cd
    assert "Chọn cảnh báo đang mở" in _giao(c, f"dc:{ma_dc}")


def test_07_02_du_bao_chi_tinh_nam_trong_tep_dan_cu(as_user, app, conn):
    from backend import core
    from backend import m07
    c = as_user("N1")
    with app.app_context():
        truoc = m07.i_phantich(conn, core.dot(conn, "DOT2027"))
    thon = conn.execute("SELECT ma_thon FROM THON ORDER BY ma_thon LIMIT 1").fetchone()[0]
    raw = ("so_cccd,ho_ten,ngay_sinh,ma_thon\n"
           f"099210000011,Nam Chưa Có Hồ Sơ,2010-03-03,{thon}\n"      # chữ số thứ 4 = 2: nam
           f"099310000012,Nữ Chưa Có Hồ Sơ,2010-03-03,{thon}\n").encode()  # = 3: nữ
    _doi_chieu(c, raw)
    with app.app_context():
        sau = m07.i_phantich(conn, core.dot(conn, "DOT2027"))
    assert sau["dong"][0]["den_tuoi"][0] == truoc["dong"][0]["den_tuoi"][0] + 1


def test_07_04_nguon_chu_so_unicode_khong_loi_500(as_user, conn):
    r = post(as_user("N1"), "/isr/0704", {"hanh_dong": "giao", "nguon": "cb:²", "noi_dung_xm": "x",
                                          "nguoi_thuc_hien": "y", "han_xm": "2026-12-15"})
    assert r.status_code == 200 and "Chọn cảnh báo đang mở" in r.get_data(as_text=True)


def test_07_04_lech_da_xac_minh_khong_giao_lai(as_user, conn):
    c = as_user("N1")
    _doi_chieu(c, _tep_csv(conn))
    ma_dc = conn.execute("SELECT ma_dc FROM DOICHIEU WHERE ket_qua='LECH'").fetchone()[0]
    _giao(c, f"dc:{ma_dc}")
    xm = _dem(conn, "SELECT ma_xm FROM XACMINH")
    post(c, "/isr/0704", {"hanh_dong": "ket_qua", "ma_xm": xm, "ket_qua_xm": "Sai ngày sinh trong tệp", "ngay_bc": "2026-12-04"})
    html = c.get("/isr/0704").get_data(as_text=True)
    assert f'value="dc:{ma_dc}"' not in html and "Chọn cảnh báo đang mở" in _giao(c, f"dc:{ma_dc}")


def test_07_03_chi_muc_chan_trung_canh_bao_mo(conn):
    import sqlite3
    conn.execute("INSERT INTO CANHBAO (ma_cd, loai_cb, noi_dung, ngay_phat_sinh, trang_thai) "
                 "VALUES (NULL, 'CHI_TIEU', 'a', '2026-12-04', 'MO')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO CANHBAO (ma_cd, loai_cb, noi_dung, ngay_phat_sinh, trang_thai) "
                     "VALUES (NULL, 'CHI_TIEU', 'b', '2026-12-04', 'MO')")


def test_07_03_loi_quet_khong_chan_dang_nhap(client, monkeypatch):
    import sqlite3
    from backend import m07
    from conftest import login

    def hong(*_a, **_k):
        raise sqlite3.OperationalError("database is locked")
    monkeypatch.setattr(m07, "quet", hong)
    r = login(client, "N1")
    assert r.status_code == 200 and "Đăng xuất" in r.get_data(as_text=True)
