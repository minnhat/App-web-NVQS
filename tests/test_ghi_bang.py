"""Chương 3, Bảng 4.6: mỗi chức năng ghi kết quả vào đúng bảng của từ điển dữ liệu (B06, B07, B10 – B14).
Chứng từ nguồn vẫn lưu ở CHUNGTU; người lập (ma_nd, ten_nd) lấy từ phiên đăng nhập (KS11)."""
import core
from conftest import post
from test_chungtu import TRUONG_HOP, baseline_screening, lenh_goc, payload, save

CID = "CD0138"


def _nguoi(conn, tendangnhap):
    return tuple(conn.execute("SELECT ma_nd,ten_nd FROM NGUOIDUNG WHERE tendangnhap=?", (tendangnhap,)).fetchone())


def test_giay_trieu_tap_ghi_b06_va_dinh_chinh_cap_nhat(as_user, conn):
    c = as_user("N1")
    loc = save(c, "0201", CID, so_van_ban="GTT-ST-01")
    row = conn.execute("SELECT * FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay='SO_TUYEN' AND ma_dot='DOT2027'",
                       (CID,)).fetchone()
    assert row["so_giay"] == "GTT-ST-01" and row["ngay_ky"] == "2026-12-03"
    assert row["thoi_gian_co_mat"] == "2026-12-20 07:30:00" and (row["ma_nd"], row["ten_nd"]) == _nguoi(conn, "troly")
    save(c, "0201", CID, truoc_id=loc.split("/")[-1], so_van_ban="GTT-ST-01", **{"Địa điểm": "Trạm y tế xã"})
    rows = conn.execute("SELECT dia_diem FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay='SO_TUYEN'", (CID,)).fetchall()
    assert [r[0] for r in rows] == ["Trạm y tế xã"]
    html = post(c, "/suc-khoe/0201", {**payload("0201", "CD0137"), "so_van_ban": "X" * 21}).get_data(as_text=True)
    assert "tối đa 20 ký tự" in html


def test_don_tam_hoan_ghi_b10_don_tinh_nguyen_ghi_b11(as_user, conn):
    c = as_user("N1")
    html = c.get("/xet-duyet/0301?dot=DOT2027").get_data(as_text=True)
    assert TRUONG_HOP in html and "TH_A" not in html          # chọn theo nội dung Điều 41, không hiện mã
    loc = save(c, "0301", CID, **{"Lý do hoặc nguyện vọng": "Đang điều trị"})
    don = conn.execute("SELECT * FROM DONTAMHOAN WHERE ma_cd=? AND ma_dot='DOT2027'", (CID,)).fetchone()
    assert don["ma_th"] == "TH_A" and don["ly_do"] == "Đang điều trị" and don["kinh_gui"] == "Nội dung nguồn"
    save(c, "0301", CID, truoc_id=loc.split("/")[-1], **{"Lý do hoặc nguyện vọng": "Bổ sung giấy viện"})
    rows = conn.execute("SELECT ma_don,ly_do FROM DONTAMHOAN WHERE ma_cd=? AND ma_dot='DOT2027'", (CID,)).fetchall()
    assert [tuple(r) for r in rows] == [(don["ma_don"], "Bổ sung giấy viện")]   # phiên bản mới, cùng một đơn
    sai = post(c, "/xet-duyet/0301", {**payload("0301", CID), "Trường hợp tạm hoãn": "Tự chọn"})
    assert "Chọn trường hợp tạm hoãn" in sai.get_data(as_text=True)
    post(c, "/nguon/don-tinh-nguyen", {**payload("0301", CID), "Sức khỏe hiện tại": "Tốt"})
    tn = conn.execute("SELECT * FROM DONTINHNGUYEN WHERE ma_cd=? AND ma_dot='DOT2027'", (CID,)).fetchone()
    assert tn["tinh_trang_sk"] == "Tốt" and tn["ma_don"].startswith("DTN")


def test_suc_khoe_ghi_b12_b12_1_chot_va_phuc_tra(as_user, conn):
    baseline_screening(conn, CID)
    c = as_user("N3")
    save(c, "0202", CID)
    assert conn.execute("SELECT kl_so_tuyen FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot='DOT2027'",
                        (CID,)).fetchone()[0] == "DAT"
    loc = save(c, "0204", CID, **{"Thể lực · Điểm": "2", "Thần kinh · Điểm": "1", "Tâm thần · Điểm": "3",
                                 "Tâm thần · Lý do và kết quả": "Lo âu nhẹ",
                                 "Chiều cao, cân nặng, BMI và vòng ngực": "168 cm, 58,5 kg, 20.7, 84 cm",
                                 "Mạch và huyết áp": "76 lần/phút; 118/76 mmHg", "Phân loại theo kết luận": "2"})
    card = conn.execute("SELECT * FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot='DOT2027'", (CID,)).fetchone()
    assert card["da_chot"] == 1 and card["phan_loai_sk"] == 2 and core.psk_dung_ma(conn, card)
    assert (card["chieu_cao"], card["can_nang"], card["vong_nguc"], card["mach"], card["huyet_ap"]) == \
        (168, 58.5, 84, 76, "118/76")
    details = {r["ma_ctsk"]: (r["diem"], r["ly_do"]) for r in conn.execute(
        "SELECT * FROM CT_PHIEUSUCKHOE WHERE ma_phieu=?", (card["ma_phieu"],))}
    assert details == {"CT01": (2, "Nội dung nguồn"), "CT06": (3, "Nội dung nguồn; Lo âu nhẹ")}
    # Bảng 4.6: đính chính lưu phiên bản chứng từ, không ghi đè kết luận gốc đã chốt (KS06)
    save(c, "0204", CID, truoc_id=loc.split("/")[-1], **{"Phân loại theo kết luận": "4"})
    assert conn.execute("SELECT phan_loai_sk FROM PHIEUSUCKHOE WHERE ma_phieu=?",
                        (card["ma_phieu"],)).fetchone()[0] == 2
    assert "đã chốt" in post(c, "/suc-khoe/0202", payload("0202", CID)).get_data(as_text=True)
    save(c, "0205", CID, **{"Kết luận phúc tra": "Trả về"})
    assert conn.execute("SELECT kq_phuc_tra FROM PHIEUSUCKHOE WHERE ma_phieu=?",
                        (card["ma_phieu"],)).fetchone()[0] == "TRA_VE"


def test_xet_duyet_ghi_b13_de_nghi_khac_quyet_dinh(as_user, conn):
    save(as_user("N1"), "0301", CID)
    save(as_user("N2"), "0302", CID, **{"Đề nghị đã xác nhận": "Tạm hoãn"})
    xd = conn.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot='DOT2027'", (CID,)).fetchone()
    assert (xd["de_nghi_hd"], xd["tt_tam_hoan"], xd["so_qd_th_mien"], xd["ma_th"]) == \
        ("TAM_HOAN", "HD_DE_NGHI", None, "TH_A")
    save(as_user("N1"), "0303", CID, so_van_ban="QD-TH-01", **{"Nội dung quyết định": "Tạm hoãn"})
    xd = conn.execute("SELECT * FROM XETDUYET WHERE ma_cd=? AND ma_dot='DOT2027'", (CID,)).fetchone()
    assert (xd["tt_tam_hoan"], xd["so_qd_th_mien"]) == ("TINH_QD", "QD-TH-01") and core.xd_dung_ma(conn, xd)
    save(as_user("N2"), "0305", "CD0137", **{"Kết quả đã xác nhận": "Không đủ điều kiện",
                                             "Nội dung biên bản": "Chưa đạt tiêu chuẩn sức khỏe"})
    xd = conn.execute("SELECT * FROM XETDUYET WHERE ma_cd='CD0137' AND ma_dot='DOT2027'").fetchone()
    assert (xd["du_dieu_kien"], xd["ly_do_khong_du"], xd["tt_xet_duyet"]) == \
        (0, "Chưa đạt tiêu chuẩn sức khỏe", "HD_THONG_QUA")
    assert (xd["ma_nd"], xd["ten_nd"]) == _nguoi(conn, "hoidong")


def test_xac_minh_ghi_muc_iv_ly_lich_b07(as_user, conn):
    save(as_user("N2"), "0304", CID, nguoi_ky="Trưởng Công an xã (giả lập)",
         **{"Nội dung xác nhận": "Lý lịch rõ ràng", "Kết luận tiêu chuẩn chính trị": "Đạt"})
    ll = conn.execute("SELECT * FROM LYLICH WHERE ma_cd=?", (CID,)).fetchone()
    assert (ll["nhan_xet_xa"], ll["kl_chinh_tri"], ll["nguoi_nhan_xet"], ll["ngay_nhan_xet"]) == \
        ("Lý lịch rõ ràng", "DAT", "Trưởng Công an xã (giả lập)", "2026-12-03")
    assert ll["ma_nd_xm"] == _nguoi(conn, "hoidong")[0]


def test_lenh_goi_va_giao_nhan_ghi_b14(as_user, conn):
    c = as_user("N1")
    save(c, "0401", CID, so_van_ban="QD-DS-01")
    assert conn.execute("SELECT tt_xet_duyet,so_qd_ds_tinh FROM XETDUYET WHERE ma_cd=? AND ma_dot='DOT2027'",
                        (CID,)).fetchone()[:] == ("TINH_PD", "QD-DS-01")
    save(c, "0402", CID, so_van_ban="LG-01")
    lenh = conn.execute("SELECT * FROM LENHGOI WHERE so_lenh='LG-01'").fetchone()
    assert (lenh["ma_cd"], lenh["ma_dot"], lenh["so_lenh_thay"], lenh["kq_giao_nhan"]) == (CID, "DOT2027", None, None)
    save(c, "0403", CID, **{"Số lệnh liên quan": "LG-01", "Tình trạng xác nhận": "Đã giao nhận",
                            "Ngày sự kiện": "2026-12-04", "Đơn vị nhận": "Đơn vị nhận quân (giả lập)"})
    lenh = conn.execute("SELECT * FROM LENHGOI WHERE so_lenh='LG-01'").fetchone()
    assert (lenh["kq_giao_nhan"], lenh["ngay_giao_nhan"], lenh["don_vi_nhan"], lenh["co_mat"]) == \
        ("DA_GIAO", "2026-12-04", "Đơn vị nhận quân (giả lập)", 1)
    # KS10: lệnh bổ sung chỉ thay lệnh đã bị trả về
    html = post(c, "/goi-nhap-ngu/0404", {**payload("0404", "CD0136"), "Số lệnh liên quan": "LG-01",
                                          "Thời gian có mặt": "2026-12-20T07:30"}).get_data(as_text=True)
    assert "chưa có kết quả bị trả về" in html
    so = lenh_goc(c, cid="CD0137", so="LG-02")
    save(c, "0404", "CD0136", so_van_ban="LG-BS-01", **{"Số lệnh liên quan": so})
    assert conn.execute("SELECT so_lenh_thay FROM LENHGOI WHERE so_lenh='LG-BS-01'").fetchone()[0] == "LG-02"


def test_nang_cap_004_chep_chung_tu_cu_sang_bang_b(as_user, conn):
    """CSDL đã có chứng từ trước khi ghi bảng B: bước nâng cấp 004 chép kết quả hiện hành sang B06, B13, B14;
    đơn tạm hoãn cũ thiếu trường hợp (B10.ma_th NOT NULL) giữ ở chứng từ, không tự điền."""
    import json
    from database.upgrade import upgrade

    c = as_user("N1")
    save(c, "0201", CID, so_van_ban="GTT-CU-01")
    save(c, "0401", CID, so_van_ban="QD-DS-CU")
    save(c, "0402", CID, so_van_ban="LG-CU-01")
    save(c, "0301", "CD0137")
    # dựng trạng thái cũ: chưa có bản ghi bảng B, đơn tạm hoãn chưa có trường hợp
    conn.execute("DELETE FROM GIAYTRIEUTAP WHERE so_giay='GTT-CU-01'")
    conn.execute("DELETE FROM LENHGOI WHERE so_lenh='LG-CU-01'")
    conn.execute("UPDATE XETDUYET SET tt_xet_duyet=NULL,so_qd_ds_tinh=NULL WHERE ma_cd=? AND ma_dot='DOT2027'", (CID,))
    conn.execute("DELETE FROM DONTAMHOAN WHERE ma_cd='CD0137' AND ma_dot='DOT2027'")
    conn.execute("DROP TRIGGER chungtu_giu_lich_su")
    conn.execute("UPDATE CHUNGTU SET noi_dung=json_remove(noi_dung,'$.\"Trường hợp tạm hoãn\"','$._ma_don') "
                 "WHERE ma_cn='0301'")
    conn.execute("CREATE TRIGGER chungtu_giu_lich_su BEFORE UPDATE ON CHUNGTU "
                 "BEGIN SELECT RAISE(ABORT,'Văn bản đã lưu. Lập phiên bản mới.'); END")
    conn.execute("PRAGMA user_version=3")
    conn.commit()
    upgrade(conn)
    assert conn.execute("SELECT loai_giay FROM GIAYTRIEUTAP WHERE so_giay='GTT-CU-01'").fetchone()[0] == "SO_TUYEN"
    assert conn.execute("SELECT ma_cd FROM LENHGOI WHERE so_lenh='LG-CU-01'").fetchone()[0] == CID
    assert conn.execute("SELECT so_qd_ds_tinh FROM XETDUYET WHERE ma_cd=? AND ma_dot='DOT2027'",
                        (CID,)).fetchone()[0] == "QD-DS-CU"
    assert not conn.execute("SELECT 1 FROM DONTAMHOAN WHERE ma_cd='CD0137' AND ma_dot='DOT2027'").fetchone()
    don = conn.execute("SELECT noi_dung FROM CHUNGTU WHERE ma_cn='0301'").fetchone()[0]
    assert "Lý do hoặc nguyện vọng" in json.loads(don)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 4


def test_chot_quan_so_chinh_thuc_du_phong_khong_vuot_chi_tieu(as_user, conn):
    """Bảng 5.4 (04.01, 04.02, 04.04), KS09: diện gọi theo văn bản; chính thức không vượt chỉ tiêu;
    lệnh gọi cho diện chính thức, lệnh bổ sung cho diện dự phòng."""
    import io
    from test_chungtu import hoi_dong_du

    for cid in ("CD0136", "CD0137", CID):
        hoi_dong_du(conn, cid)
    conn.execute("UPDATE DOTTUYENQUAN SET chi_tieu=2 WHERE ma_dot='DOT2027'")
    conn.commit()
    c = as_user("N1")
    html = c.get("/goi-nhap-ngu/0401?dot=DOT2027").get_data(as_text=True)
    assert 'name="du_phong"' in html
    qua = post(c, "/goi-nhap-ngu/0401", {**payload("0401", ""), "ma_cd": ["CD0136", "CD0137", CID]})
    assert "vượt chỉ tiêu (2)" in qua.get_data(as_text=True)
    save(c, "0401", ["CD0136", "CD0137", CID], so_van_ban="QD-DS-02", du_phong=CID)
    kinds = dict(conn.execute("SELECT ma_cd,dien_goi FROM XETDUYET WHERE ma_dot='DOT2027' AND so_qd_ds_tinh='QD-DS-02'"))
    assert kinds == {"CD0136": "CHINH_THUC", "CD0137": "CHINH_THUC", CID: "DU_PHONG"}
    du_phong = post(c, "/goi-nhap-ngu/0402", {**payload("0402", CID), "Thời gian có mặt": "2026-12-20T07:30"})
    assert "diện chính thức" in du_phong.get_data(as_text=True)
    save(c, "0402", "CD0137", so_van_ban="LG-CT-01")
    save(c, "0403", "CD0137", **{"Số lệnh liên quan": "LG-CT-01", "Tình trạng xác nhận": "Trả về"})
    chinh_thuc = post(c, "/goi-nhap-ngu/0404", {**payload("0404", "CD0136"), "Số lệnh liên quan": "LG-CT-01",
                                                "Thời gian có mặt": "2026-12-20T07:30"})
    assert "diện dự phòng" in chinh_thuc.get_data(as_text=True)
    save(c, "0404", CID, so_van_ban="LG-BS-02", **{"Số lệnh liên quan": "LG-CT-01"})
    # CSV có cột dien_goi
    csv = "ma_cd,dien_goi\nCD0136,Chính thức\nCD0137,Dự phòng\n".encode("utf-8")
    save(c, "0401", [], so_van_ban="QD-DS-03", tep=(io.BytesIO(csv), "danh-sach.csv"))
    assert conn.execute("SELECT dien_goi FROM XETDUYET WHERE ma_cd='CD0137' AND ma_dot='DOT2027'").fetchone()[0] \
        == "DU_PHONG"


def test_tra_ve_dua_cong_dan_ve_dien_da_dang_ky(as_user, conn):
    """Bảng 5.4 (02.05, 04.03): bị trả về sau phúc tra → lệnh TRA_VE, công dân về diện đã đăng ký."""
    c = as_user("N1")
    save(c, "0401", CID, so_van_ban="QD-DS-04")
    save(c, "0402", CID, so_van_ban="LG-TV-01")
    save(c, "0403", CID, **{"Số lệnh liên quan": "LG-TV-01", "Tình trạng xác nhận": "Đã giao nhận",
                            "Ngày sự kiện": "2026-12-04", "Đơn vị nhận": "Đơn vị (giả lập)"})
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (CID,)).fetchone()[0] == "DA_NHAP_NGU"
    save(as_user("N3"), "0205", CID, **{"Kết luận phúc tra": "Trả về"})
    person = conn.execute("SELECT tinh_trang,nam_nhap_ngu,don_vi_nhap_ngu FROM CONGDAN WHERE ma_cd=?", (CID,)).fetchone()
    assert tuple(person) == ("DA_DK", None, None)
    assert conn.execute("SELECT kq_giao_nhan FROM LENHGOI WHERE so_lenh='LG-TV-01'").fetchone()[0] == "TRA_VE"
