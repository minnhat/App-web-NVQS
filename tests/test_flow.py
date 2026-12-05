"""Giai đoạn 11: luồng 10 bước tuyển quân (mục 1.1.3) qua giao diện web cho đợt 2027 và mỗi giải pháp kiểm soát
KS01 – KS13 (mục 4.2.3) có ít nhất một trường hợp bị chặn. Dữ liệu giả lập; ngày nghiệp vụ đổi bằng NVQS_TODAY."""
from pathlib import Path

import core
from conftest import login, post

DOT = "DOT2027"
CCCD_MOI = "099209777001"


def _q(conn, sql, args=()):
    return conn.execute(sql, args).fetchone()[0]


def _tok(url, dot=DOT):
    return f"{url}?dot={dot}"


def _text(r):
    return r.get_data(as_text=True)


# ================================================================ luồng 10 bước
def _buoc_1_dang_ky(c, conn):
    """Bước 1: lập danh sách (01.01) → giấy triệu tập (01.02) → đăng ký lần đầu, cấp GCN (01.03)."""
    post(c, "/nguon/0101", {"ho_ten": "Công Dân Luồng", "ngay_sinh": "2009-05-05", "so_cccd": CCCD_MOI,
                            "ma_thon": "T01", "noi_thuong_tru": "Thôn Đông, xã giả lập", "trinh_do_vh": "12/12",
                            "ma_th": ""})
    cd = conn.execute("SELECT * FROM CONGDAN WHERE so_cccd=?", (CCCD_MOI,)).fetchone()
    assert cd["tinh_trang"] == "TRONG_DIEN"
    assert "Đã lập 1 giấy" in _text(post(c, "/nguon/0102", {
        "ma_cd": cd["ma_cd"], "ngay_ky": "2026-12-04", "nguoi_ky": "Chủ tịch UBND xã",
        "thoi_gian_co_mat": "2026-12-20T07:30", "dia_diem": "Trụ sở Ban CHQS xã"}))
    post(c, "/nguon/0103", {"ma_cd": cd["ma_cd"], "ho_ten": cd["ho_ten"], "ngay_sinh": cd["ngay_sinh"],
                            "so_cccd": cd["so_cccd"], "noi_thuong_tru": cd["noi_thuong_tru"], "trinh_do_vh": "12/12",
                            "dan_toc": "Kinh", "qua_trinh_ban_than": "2015–2026: học phổ thông tại xã.",
                            "tn1_ho_ten": "Người Cha Thử", "tn1_quan_he": "Cha", "tn1_nam_sinh": "1975"},
         token_url=f"/nguon/0103?ma_cd={cd['ma_cd']}")
    assert _q(conn, "SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (cd["ma_cd"],)) == "DA_DK"
    assert _q(conn, "SELECT COUNT(*) FROM GIAYCHUNGNHAN WHERE ma_cd=?", (cd["ma_cd"],)) == 1
    assert c.get(f"/in/mb04/{cd['ma_cd']}").status_code == 200


def _buoc_2_3_kham(conn, as_user):
    """Bước 2 – 3: sơ tuyển đã có trong dữ liệu đợt 2027; Y tế ghi kết quả khám còn thiếu (02.04) và chốt (KS06)."""
    c = as_user("N3")
    phieu = [r[0] for r in conn.execute(
        "SELECT p.ma_phieu FROM PHIEUSUCKHOE p JOIN GIAYTRIEUTAP g ON g.ma_cd=p.ma_cd AND g.ma_dot=p.ma_dot "
        "AND g.loai_giay='KHAM_SK' WHERE p.ma_dot=? AND p.phan_loai_sk IS NULL", (DOT,))]
    for ma in phieu:
        data = {"dot": DOT, "hanh_dong": "luu", "ma_phieu": ma, "chieu_cao": "170", "can_nang": "62.5",
                "vong_nguc": "86", "mach": "76", "huyet_ap": "120/80", "ngay_ket_luan": "2026-12-04",
                **{f"diem_CT0{i}": "2" for i in range(1, 9)}}
        post(c, "/suc-khoe/0204", data, token_url=_tok("/suc-khoe/0204"))
    post(c, "/suc-khoe/0204", {"dot": DOT, "hanh_dong": "chot"}, token_url=_tok("/suc-khoe/0204"))
    assert _q(conn, "SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_dot=? AND phan_loai_sk IS NOT NULL AND da_chot=0",
              (DOT,)) == 0


def _buoc_4_chinh_tri(conn, as_user):
    """Bước 4: Hội đồng ghi kết luận chính trị theo nhận xét Công an xã (03.04, KS07)."""
    c = as_user("N2")
    can = [r[0] for r in conn.execute(
        "SELECT p.ma_cd FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd WHERE p.ma_dot=? AND p.da_chot=1 "
        f"AND p.phan_loai_sk <= 3 AND NOT ({core.SQL_KL_DOT})", (DOT, "2026-01-01"))]
    for ma in can:
        post(c, "/xet-duyet/0304", {"dot": DOT, "ma_cd": ma, "nhan_xet_xa": "Chấp hành tốt pháp luật (giả lập)",
                                    "nguoi_nhan_xet": "Trưởng Công an xã", "ngay_nhan_xet": "2026-12-04",
                                    "kl_chinh_tri": "DAT"}, token_url=_tok("/xet-duyet/0304"))
    return len(can)


def _buoc_5_xet_duyet(conn, as_user):
    """Bước 5: đơn tạm hoãn (03.01) → Hội đồng đề nghị (03.02) → quyết định tỉnh (03.03); xét, thông qua (03.05)."""
    ma = _q(conn, "SELECT ma_cd FROM CONGDAN c WHERE tinh_trang='DA_DK' AND NOT EXISTS (SELECT 1 FROM PHIEUSUCKHOE p "
                  "WHERE p.ma_cd=c.ma_cd) AND NOT EXISTS (SELECT 1 FROM DONTAMHOAN d WHERE d.ma_cd=c.ma_cd) LIMIT 1")
    post(as_user("N1"), "/xet-duyet/0301", {"dot": DOT, "loai_don": "tam_hoan", "ma_cd": ma, "ma_th": "TH_A",
                                            "ngay_don": "2026-12-01", "kinh_gui": "Hội đồng NVQS xã",
                                            "ly_do": "Là lao động duy nhất (giả lập)",
                                            "giay_to_kem": "Xác nhận của UBND xã (giả lập)"},
         token_url=_tok("/xet-duyet/0301"))
    post(as_user("N2"), "/xet-duyet/0302", {"dot": DOT, "ma_cd": ma, "de_nghi_hd": "TAM_HOAN", "ma_th": "TH_A"},
         token_url=_tok("/xet-duyet/0302"))
    post(as_user("N1"), "/xet-duyet/0303", {"dot": DOT, "ma_cd": ma, "so_qd_th_mien": "TH-2027/QĐ-UBND",
                                            "ket_qua": "CHAP_THUAN"}, token_url=_tok("/xet-duyet/0303"))
    assert _q(conn, "SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma,)) == "TAM_HOAN"
    c = as_user("N2")
    for hd in ("xet", "thong_qua"):
        post(c, "/xet-duyet/0305", {"dot": DOT, "hanh_dong": hd}, token_url=_tok("/xet-duyet/0305"))
    du = [r[0] for r in conn.execute("SELECT ma_cd FROM XETDUYET WHERE ma_dot=? AND du_dieu_kien=1 "
                                     "AND tt_xet_duyet='HD_THONG_QUA' ORDER BY ma_cd", (DOT,))]
    assert len(du) >= 3
    return du


def _buoc_6_7_chot_lenh(conn, as_user, du):
    """Bước 6: chốt quân số theo QĐ tỉnh, không vượt chỉ tiêu (04.01). Bước 7: lệnh gọi (04.02), in MB09."""
    chi_tieu = _q(conn, "SELECT chi_tieu FROM DOTTUYENQUAN WHERE ma_dot=?", (DOT,))
    ct = du[:min(chi_tieu, len(du) - 1)]
    dp = [m for m in du if m not in ct]
    c = as_user("N1")
    post(c, "/goi-nhap-ngu/0401", {"dot": DOT, "so_qd_ds_tinh": "DS-2027/QĐ-UBND",
                                   **{f"dien_{m}": "CHINH_THUC" for m in ct}, **{f"dien_{m}": "DU_PHONG" for m in dp}},
         token_url=_tok("/goi-nhap-ngu/0401"))
    assert _q(conn, "SELECT COUNT(*) FROM XETDUYET WHERE ma_dot=? AND tt_xet_duyet='TINH_PD'", (DOT,)) == len(du)
    r = post(c, "/goi-nhap-ngu/0402", {"dot": DOT, "ma_cd": ct, "ngay_ky": "2026-12-04", "nguoi_ky": "Chủ tịch UBND xã",
                                       "thoi_gian_co_mat": "2027-02-20T07:00", "dia_diem": "Sân vận động xã"},
             token_url=_tok("/goi-nhap-ngu/0402"))
    assert f"Đã lập {len(ct)} lệnh" in _text(r)
    assert c.get("/in/mb09/LG2027-001").status_code == 200
    return ct, dp


def _buoc_8_9_giao_quan(conn, as_user, monkeypatch, dp):
    """Bước 8: giao nhận quân (04.03). Bước 9: phúc tra trả về (02.05) → bù đổi bằng dự phòng (04.04, KS10)."""
    monkeypatch.setenv("NVQS_TODAY", "2027-02-20")
    c = as_user("N1")
    lenh = [r[0] for r in conn.execute("SELECT so_lenh FROM LENHGOI WHERE ma_dot=? ORDER BY so_lenh", (DOT,))]
    for so in lenh:
        post(c, "/goi-nhap-ngu/0403", {"dot": DOT, "so_lenh": so, "kq_giao_nhan": "DA_GIAO",
                                       "ngay_giao_nhan": "2027-02-20", "don_vi_nhan": "Đơn vị nhận quân (giả lập)"},
             token_url=_tok("/goi-nhap-ngu/0403"))
    assert _q(conn, "SELECT COUNT(*) FROM LENHGOI WHERE ma_dot=? AND kq_giao_nhan='DA_GIAO'", (DOT,)) == len(lenh)
    post(as_user("N3"), "/suc-khoe/0205", {"dot": DOT, "so_lenh": lenh[0], "kq_phuc_tra": "TRA_VE",
                                           "ly_do": "Phát hiện bệnh khi phúc tra (giả lập)"},
         token_url=_tok("/suc-khoe/0205"))
    assert _q(conn, "SELECT kq_giao_nhan FROM LENHGOI WHERE so_lenh=?", (lenh[0],)) == "TRA_VE"
    c = as_user("N1")
    r = post(c, "/goi-nhap-ngu/0404", {"dot": DOT, "so_lenh_thay": lenh[0], "ma_cd": dp[0], "ngay_ky": "2027-02-20",
                                       "thoi_gian_co_mat": "2027-03-08T07:00", "dia_diem": "Điểm giao nhận quân"},
             token_url=_tok("/goi-nhap-ngu/0404"))
    bu = conn.execute("SELECT so_lenh FROM LENHGOI WHERE so_lenh_thay=?", (lenh[0],)).fetchone()
    assert bu is not None, _text(r)
    monkeypatch.setenv("NVQS_TODAY", "2027-03-08")
    post(as_user("N1"), "/goi-nhap-ngu/0403", {"dot": DOT, "so_lenh": bu[0], "kq_giao_nhan": "DA_GIAO",
                                               "ngay_giao_nhan": "2027-03-08", "don_vi_nhan": "Đơn vị nhận quân"},
         token_url=_tok("/goi-nhap-ngu/0403"))
    return len(lenh)


def test_luong_10_buoc_dot_2027(as_user, conn, monkeypatch):
    _buoc_1_dang_ky(as_user("N1"), conn)
    _buoc_2_3_kham(conn, as_user)
    so_kl = _buoc_4_chinh_tri(conn, as_user)
    assert so_kl > 0 and _q(conn, "SELECT COUNT(*) FROM LYLICH WHERE ngay_nhan_xet='2026-12-04' "
                                  "AND kl_chinh_tri='DAT'") == so_kl
    du = _buoc_5_xet_duyet(conn, as_user)
    ct, dp = _buoc_6_7_chot_lenh(conn, as_user, du)
    so_lenh = _buoc_8_9_giao_quan(conn, as_user, monkeypatch, dp)
    # Bước 10: báo cáo MB08 (Hội đồng), MB10 (Trợ lý)
    html = _text(as_user("N2").get(f"/bao-cao/0501?dot={DOT}"))
    assert "sai mã kiểm tra" not in html and f'class="num">{len(du)}</td>' in html
    html = _text(as_user("N1").get("/bao-cao/0502?loai=quy&quy=1&nam=2027"))
    assert f"<td>2027</td><td class=\"num\">{so_lenh}</td>" in html     # (chính thức − 1 trả về) + 1 bù đổi
    assert _q(conn, "SELECT COUNT(*) FROM CONGDAN c JOIN LENHGOI l ON l.ma_cd=c.ma_cd WHERE l.ma_dot=? "
                    "AND l.kq_giao_nhan='DA_GIAO' AND c.tinh_trang='DA_NHAP_NGU'", (DOT,)) == so_lenh
    # KS04: mọi bước đều để lại nhật ký; KS11: người lập lấy từ phiên
    hanh_dong = {r[0] for r in conn.execute("SELECT DISTINCT hanhdong FROM NHATKY_HOATDONG")}
    assert {"Thêm", "Sửa", "Duyệt", "Xuất báo cáo"} <= hanh_dong
    assert _q(conn, "SELECT COUNT(*) FROM LENHGOI WHERE ma_dot=? AND ma_nd<>'ND01'", (DOT,)) == 0


# ================================================================ KS01 – KS13: trường hợp bị chặn
def test_ks01_khoa_tam_sau_5_lan_sai(client, conn):
    for _ in range(core.MAX_SAI):
        login(client, "troly", "sai-mat-khau")
    r = login(client, "troly")
    assert "khóa" in _text(r) and "Đăng xuất" not in _text(r)
    assert _q(conn, "SELECT COUNT(*) FROM NHATKY_DANGNHAP WHERE ketqua<>'Thành công'") >= core.MAX_SAI


def test_ks01_mat_khau_luu_bam(conn):
    for (mk,) in conn.execute("SELECT matkhau FROM NGUOIDUNG"):
        assert mk != "Demo@2026" and mk.startswith("pbkdf2:")


def test_ks02_y_te_khong_duoc_xet_duyet(as_user, conn):
    r = post(as_user("N3"), "/xet-duyet/0305", {"dot": DOT, "hanh_dong": "xet"}, token_url="/")
    assert r.status_code == 403 and _q(conn, "SELECT COUNT(*) FROM XETDUYET WHERE ma_dot=? AND tt_xet_duyet IS NOT NULL "
                                             "AND du_dieu_kien IS NOT NULL", (DOT,)) == 0


def test_ks03_cccd_trung_bi_chan(as_user, conn):
    cccd = _q(conn, "SELECT so_cccd FROM CONGDAN LIMIT 1")
    truoc = _q(conn, "SELECT COUNT(*) FROM CONGDAN")
    r = post(as_user("N1"), "/nguon/0101", {"ho_ten": "Trùng CCCD", "ngay_sinh": "2009-05-05", "so_cccd": cccd,
                                            "ma_thon": "T01", "noi_thuong_tru": "x", "ma_th": ""})
    assert r.status_code == 200 and f"Số CCCD {cccd} đã có trong hồ sơ" in _text(r) and 'data-ks="KS03"' in _text(r)
    assert _q(conn, "SELECT COUNT(*) FROM CONGDAN") == truoc


def test_ks04_khong_doi_tinh_trang_tuy_tien(as_user, conn):
    ma = _q(conn, "SELECT ma_cd FROM CONGDAN WHERE tinh_trang='DA_NHAP_NGU' LIMIT 1")
    c = as_user("N1")
    truoc = _q(conn, "SELECT COUNT(*) FROM NHATKY_HOATDONG")
    r = post(c, "/nguon/0104", {"ma_cd": ma, "loai_bd": "CHUYEN_DI", "ngay_bd": "2026-12-01",
                                        "noi_di_den": "Xã khác"})
    assert "Không ghi chuyển đi cho công dân đang ở tình trạng đã nhập ngũ" in _text(r)
    assert _q(conn, "SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (ma,)) == "DA_NHAP_NGU"
    assert _q(conn, "SELECT COUNT(*) FROM NHATKY_HOATDONG") == truoc     # không đổi thì không ghi nhật ký


def test_ks05_don_thieu_giay_to(as_user, conn):
    ma = _q(conn, "SELECT ma_cd FROM CONGDAN c WHERE tinh_trang='DA_DK' AND NOT EXISTS (SELECT 1 FROM DONTAMHOAN d "
                  "WHERE d.ma_cd=c.ma_cd) LIMIT 1")
    r = post(as_user("N1"), "/xet-duyet/0301", {"dot": DOT, "loai_don": "tam_hoan", "ma_cd": ma, "ma_th": "TH_A",
                                                "ngay_don": "2026-12-01", "kinh_gui": "Hội đồng", "ly_do": "x",
                                                "giay_to_kem": ""}, token_url=_tok("/xet-duyet/0301"))
    assert "KS05" in _text(r) and _q(conn, "SELECT COUNT(*) FROM DONTAMHOAN WHERE ma_cd=?", (ma,)) == 0


def test_ks06_khong_sua_ket_qua_kham_da_chot(as_user, conn):
    p = conn.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_dot=? AND da_chot=1 LIMIT 1", (DOT,)).fetchone()
    data = {"dot": DOT, "hanh_dong": "luu", "ma_phieu": p["ma_phieu"], "chieu_cao": "199", "can_nang": "62.5",
            "vong_nguc": "86", "mach": "76", "huyet_ap": "120/80", "ngay_ket_luan": "2026-12-04",
            **{f"diem_CT0{i}": "1" for i in range(1, 9)}}
    r = post(as_user("N3"), "/suc-khoe/0204", data, token_url=_tok("/suc-khoe/0204"))
    assert "Kết quả khám đã chốt, không được sửa" in _text(r) and 'data-ks="KS06"' in _text(r)
    assert _q(conn, "SELECT chieu_cao FROM PHIEUSUCKHOE WHERE ma_phieu=?", (p["ma_phieu"],)) == p["chieu_cao"]


def test_ks07_ket_luan_chinh_tri_thieu_nhan_xet(as_user, conn):
    ma = _q(conn, "SELECT p.ma_cd FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd WHERE p.ma_dot=? "
                  "AND l.kl_chinh_tri IS NULL LIMIT 1", (DOT,))
    r = post(as_user("N2"), "/xet-duyet/0304", {"dot": DOT, "ma_cd": ma, "nhan_xet_xa": "", "nguoi_nhan_xet": "",
                                                "ngay_nhan_xet": "2026-12-04", "kl_chinh_tri": "DAT"},
             token_url=_tok("/xet-duyet/0304"))
    assert "KS07" in _text(r) and _q(conn, "SELECT kl_chinh_tri FROM LYLICH WHERE ma_cd=?", (ma,)) is None


def test_ks08_ban_ghi_xet_duyet_bi_sua_khong_chot_duoc(as_user, conn):
    c = as_user("N2")
    for hd in ("xet", "thong_qua"):
        post(c, "/xet-duyet/0305", {"dot": DOT, "hanh_dong": hd}, token_url=_tok("/xet-duyet/0305"))
    ma = _q(conn, "SELECT ma_cd FROM XETDUYET WHERE ma_dot=? AND du_dieu_kien=1 LIMIT 1", (DOT,))
    conn.execute("UPDATE XETDUYET SET ly_do_khong_du='sửa ngoài chương trình' WHERE ma_cd=? AND ma_dot=?", (ma, DOT))
    conn.commit()
    r = post(as_user("N1"), "/goi-nhap-ngu/0401", {"dot": DOT, "so_qd_ds_tinh": "DS-2027", f"dien_{ma}": "CHINH_THUC"},
             token_url=_tok("/goi-nhap-ngu/0401"))
    assert "KS08" in _text(r) and _q(conn, "SELECT COUNT(*) FROM XETDUYET WHERE ma_dot=? AND dien_goi IS NOT NULL",
                                     (DOT,)) == 0


def test_ks09_giay_trieu_tap_duoi_15_ngay(as_user, conn):
    ma = _q(conn, "SELECT ma_cd FROM CONGDAN c WHERE tinh_trang='TRONG_DIEN' AND NOT EXISTS (SELECT 1 FROM "
                  "GIAYTRIEUTAP g WHERE g.ma_cd=c.ma_cd) LIMIT 1") if _q(
        conn, "SELECT COUNT(*) FROM CONGDAN c WHERE tinh_trang='TRONG_DIEN' AND NOT EXISTS (SELECT 1 FROM GIAYTRIEUTAP g "
              "WHERE g.ma_cd=c.ma_cd)") else None
    c = as_user("N1")
    if ma is None:
        post(c, "/nguon/0101", {"ho_ten": "Công Dân KS09", "ngay_sinh": "2009-05-05", "so_cccd": CCCD_MOI,
                                "ma_thon": "T01", "noi_thuong_tru": "x", "trinh_do_vh": "12/12", "ma_th": ""})
        ma = _q(conn, "SELECT ma_cd FROM CONGDAN WHERE so_cccd=?", (CCCD_MOI,))
    r = post(c, "/nguon/0102", {"ma_cd": ma, "ngay_ky": "2026-12-04", "nguoi_ky": "Chủ tịch UBND xã",
                                "thoi_gian_co_mat": "2026-12-10T07:30", "dia_diem": "Ban CHQS xã"})
    assert "KS09" in _text(r) and _q(conn, "SELECT COUNT(*) FROM GIAYTRIEUTAP WHERE ma_cd=?", (ma,)) == 0


def test_ks10_khong_bu_cho_lenh_khong_tra_ve(as_user, conn):
    so = _q(conn, "SELECT so_lenh FROM LENHGOI WHERE ma_dot='DOT2026' AND kq_giao_nhan='DA_GIAO' LIMIT 1")
    dp = _q(conn, "SELECT x.ma_cd FROM XETDUYET x JOIN CONGDAN c ON c.ma_cd=x.ma_cd WHERE x.ma_dot='DOT2026' "
                  "AND x.dien_goi='DU_PHONG' AND c.tinh_trang='DA_DK' LIMIT 1")
    assert so and dp
    truoc = _q(conn, "SELECT COUNT(*) FROM LENHGOI")
    r = post(as_user("N1"), "/goi-nhap-ngu/0404", {"dot": "DOT2026", "so_lenh_thay": so, "ma_cd": dp,
                                               "ngay_ky": "2026-12-04", "thoi_gian_co_mat": "2026-12-20T07:00",
                                               "dia_diem": "Điểm giao nhận quân"},
         token_url=_tok("/goi-nhap-ngu/0404", "DOT2026"))
    assert r.status_code == 200 and "Chỉ bù đổi cho lệnh bị trả về" in _text(r) and 'data-ks="KS10"' in _text(r)
    assert _q(conn, "SELECT COUNT(*) FROM LENHGOI") == truoc


def test_ks11_nguoi_lap_lay_tu_phien_khong_nhap_tay(as_user, conn):
    c = as_user("N1")
    post(c, "/nguon/0101", {"ho_ten": "Công Dân KS11", "ngay_sinh": "2009-05-05", "so_cccd": CCCD_MOI, "ma_thon": "T01",
                            "noi_thuong_tru": "x", "trinh_do_vh": "12/12", "ma_th": ""})
    ma = _q(conn, "SELECT ma_cd FROM CONGDAN WHERE so_cccd=?", (CCCD_MOI,))
    post(c, "/nguon/0102", {"ma_cd": ma, "ngay_ky": "2026-12-04", "nguoi_ky": "Chủ tịch UBND xã",
                            "thoi_gian_co_mat": "2026-12-20T07:30", "dia_diem": "Ban CHQS xã",
                            "ma_nd": "ND04", "ten_nd": "Người giả mạo"})
    g = conn.execute("SELECT ma_nd, ten_nd FROM GIAYTRIEUTAP WHERE ma_cd=?", (ma,)).fetchone()
    assert g["ma_nd"] == "ND01" and g["ten_nd"] != "Người giả mạo"


def test_ks12_bao_cao_chi_nhom_duoc_cap_va_bo_ban_ghi_sai_ma(as_user, conn):
    assert as_user("N1").get("/bao-cao/0501").status_code == 403
    ma = _q(conn, "SELECT ma_xd FROM XETDUYET WHERE ma_dot='DOT2026' AND du_dieu_kien=1 LIMIT 1")
    conn.execute("UPDATE XETDUYET SET dien_goi='DU_PHONG' WHERE ma_xd=?", (ma,))
    conn.commit()
    html = _text(as_user("N2").get("/bao-cao/0501?dot=DOT2026"))
    assert 'data-ks="KS08 KS12"' in html and ma in html and "bị sửa ngoài quy trình" in html


def test_ks13_chi_quan_tri_sao_luu_va_ghi_nhat_ky(as_user, conn, app):
    assert post(as_user("N1"), "/quan-tri/sao-luu", {"hanh_dong": "sao_luu"}, token_url="/").status_code == 403
    post(as_user("N4"), "/quan-tri/sao-luu", {"hanh_dong": "sao_luu"})
    log = conn.execute("SELECT noidung FROM NHATKY_HOATDONG WHERE hanhdong='Sao lưu'").fetchone()
    assert log is not None
    assert any(Path(app.config["BACKUP_DIR"]).glob("*.db"))


def test_seed_dung_quy_mo_gia_lap(conn):
    """Dữ liệu giả lập theo seed.py (Bảng 5.2): 6 thôn, 138 công dân."""
    assert _q(conn, "SELECT COUNT(*) FROM CONGDAN") == 138 and _q(conn, "SELECT COUNT(*) FROM THON") == 6
