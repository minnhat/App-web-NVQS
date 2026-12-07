"""KS09, KS10 (Bảng 4.5), điều kiện Bảng 4.6 áp dụng cho mọi hồ sơ, KS04 nhật ký giá trị trước, sau có che dữ liệu
nhạy cảm (chương 11) – theo BTL_NVQS.docx."""
import json

import pytest

from conftest import post
from test_chungtu import DU_XAC_NHAN, PREFIX, chuan_bi, lenh_goc, payload, save


def _url(code):
    return "/" + PREFIX[code[:2]] + "/" + code


def _gui(client, code, cid, **overrides):
    chuan_bi(client, code, cid)
    return post(client, _url(code), {**payload(code, cid), **overrides}).get_data(as_text=True)


def _so_chung_tu(conn, code):
    return conn.execute("SELECT count(*) FROM CHUNGTU WHERE ma_cn=?", (code,)).fetchone()[0]


def _nhat_ky(conn, bang="CHUNGTU"):
    row = conn.execute("SELECT noidung FROM NHATKY_HOATDONG WHERE bang_tacdong=? ORDER BY ma_hoatdong DESC LIMIT 1",
                       (bang,)).fetchone()
    return json.loads(row[0])


# ---------------------------------------------------------------- KS09: giao trước 15 ngày
@pytest.mark.parametrize("code", ["0102", "0201", "0402", "0404"])
def test_ks09_giay_lenh_giao_chua_du_15_ngay_bi_chan(code, as_user, conn):
    c = as_user("N1")
    extra = {}
    if code == "0402":
        save(c, "0401", "CD0138")
    if code == "0404":
        extra["Số lệnh liên quan"] = lenh_goc(c)
    truoc = _so_chung_tu(conn, code)
    html = _gui(c, code, "CD0138", **{"Thời gian có mặt": "2026-12-10T07:30"}, **extra)
    assert "Chưa lưu chứng từ" in html and "ít nhất 15 ngày" in html
    assert _so_chung_tu(conn, code) == truoc
    save(c, code, "CD0138", **{"Thời gian có mặt": "2026-12-18T07:30"}, **extra)   # đủ 15 ngày từ 03/12


def test_ks09_khong_lap_trung_giay_cho_cung_cong_dan(as_user, conn):
    c = as_user("N1")
    html = post(c, _url("0102"), payload("0102", "CD0137")).get_data(as_text=True)   # đã có giấy đăng ký lưu sẵn
    assert "không lập trùng" in html and _so_chung_tu(conn, "0102") == 0
    loc = save(c, "0102", "CD0138")
    assert "không lập trùng" in post(c, _url("0102"), payload("0102", "CD0138")).get_data(as_text=True)
    save(c, "0102", "CD0138", truoc_id=loc.split("/")[-1], **{"Địa điểm": "Địa điểm đính chính"})
    assert _so_chung_tu(conn, "0102") == 2


# ---------------------------------------------------------------- KS10: lệnh bổ sung tham chiếu lệnh gốc
def test_ks10_lenh_bo_sung_phai_tham_chieu_lenh_goc_va_khong_ghi_trung(as_user, conn):
    c = as_user("N1")
    html = _gui(c, "0404", "CD0138", **{"Số lệnh liên quan": "KHONG-CO"})
    assert "không khớp lệnh gọi nào" in html
    assert "Chưa lưu chứng từ" in _gui(c, "0404", "CD0138", **{"Số lệnh liên quan": ""})
    so = lenh_goc(c)
    loc = save(c, "0404", "CD0138", **{"Số lệnh liên quan": so})
    assert "đã có lệnh bổ sung" in _gui(c, "0404", "CD0136", **{"Số lệnh liên quan": so})
    save(c, "0404", "CD0138", truoc_id=loc.split("/")[-1], **{"Số lệnh liên quan": so, "Địa điểm": "Đính chính"})
    assert _so_chung_tu(conn, "0404") == 2


# ---------------------------------------------------------------- Bảng 4.6 cho mọi hồ sơ
def test_bang_4_6_ap_dung_ca_ho_so_khong_tu_khai(as_user, conn):
    medical = as_user("N3")
    html = post(medical, _url("0204"), payload("0204", "CD0138")).get_data(as_text=True)
    assert "Hồ sơ chưa có giấy gọi khám" in html
    council = as_user("N2")
    html = post(council, _url("0305"), payload("0305", "CD0138")).get_data(as_text=True)
    assert "Chưa thể xác nhận đủ điều kiện" in html
    save(council, "0305", DU_XAC_NHAN)
    clerk = as_user("N1")
    html = _gui(clerk, "0402", "CD0138")
    assert "Hồ sơ chưa có trong danh sách đã phê duyệt" in html
    assert _so_chung_tu(conn, "0204") == _so_chung_tu(conn, "0402") == 0


def test_bang_4_6_danh_sach_phe_duyet_lech_thi_bao_sai_lech_van_luu_nguyen_trang(as_user, conn):
    c = as_user("N1")
    html = post(c, _url("0401"), {**payload("0401", "CD0138")}).get_data(as_text=True)
    assert "Sai lệch cần đối chiếu: 1 công dân" in html
    assert _so_chung_tu(conn, "0401") == 1


# ---------------------------------------------------------------- KS04: giá trị trước, sau
def test_ks04_dinh_chinh_ghi_truoc_sau_va_tinh_trang(as_user, conn):
    c = as_user("N1")
    loc = save(c, "0102", "CD0138", **{"Địa điểm": "Hội trường cũ"})
    moi = _nhat_ky(conn)
    assert moi["phien_ban"] == 1 and "thay_doi" not in moi and "Địa điểm" not in moi["sau"]
    assert moi["sau"]["nguoi_ky"] == "Nguồn xác nhận"
    save(c, "0102", "CD0138", truoc_id=loc.split("/")[-1], **{"Địa điểm": "Hội trường mới"})
    sua = _nhat_ky(conn)
    assert sua["phien_ban"] == 2 and sua["truoc_id"] == int(loc.split("/")[-1])
    assert sua["thay_doi"]["Địa điểm"] == {"truoc": "Hội trường cũ", "sau": "Hội trường mới"}
    council = as_user("N2")
    save(council, "0305", DU_XAC_NHAN)
    assert _nhat_ky(conn)["tinh_trang"] == {DU_XAC_NHAN: {"truoc": "DA_DK", "sau": "DU_DK"}}


def test_ks04_nhat_ky_che_noi_dung_suc_khoe_va_cccd(as_user, conn):
    medical = as_user("N3")
    loc = save(medical, "0204", "CD0138", **{"Lý do và nhận xét": "Bệnh sử riêng tư", "Phân loại theo kết luận": "2"})
    save(medical, "0204", "CD0138", truoc_id=loc.split("/")[-1],
         **{"Lý do và nhận xét": "Bệnh sử đã đính chính", "Phân loại theo kết luận": "3"})
    sua = _nhat_ky(conn)
    assert sua["thay_doi"]["Phân loại theo kết luận"] == {"truoc": "2", "sau": "3"}
    assert sua["thay_doi"]["Lý do và nhận xét"] == {"truoc": "***", "sau": "***"}
    text = " ".join(r[0] for r in conn.execute("SELECT noidung FROM NHATKY_HOATDONG"))
    assert "Bệnh sử" not in text

    clerk = as_user("N1")
    cd = conn.execute("SELECT * FROM CONGDAN WHERE ma_cd='CD0138'").fetchone()
    form = {k: cd[k] or "" for k in ("ho_ten", "ngay_sinh", "quoc_tich", "que_quan", "noi_thuong_tru", "ngay_cap",
                                     "noi_cap", "trinh_do_vh", "nghe_nghiep", "ma_thon", "gioi_tinh")}
    moi_cccd = "079" + cd["so_cccd"][3:-1] + ("1" if cd["so_cccd"][-1] != "1" else "2")
    post(clerk, "/nguon/cong-dan/CD0138/sua", {**form, "so_cccd": moi_cccd, "nghe_nghiep": "Thợ mộc"})
    log = _nhat_ky(conn, "CONGDAN")
    assert log["thay_doi"]["nghe_nghiep"]["sau"] == "Thợ mộc"
    assert log["thay_doi"]["so_cccd"] == "***"
    text = " ".join(r[0] for r in conn.execute("SELECT noidung FROM NHATKY_HOATDONG"))
    assert cd["so_cccd"] not in text and moi_cccd not in text


def test_ks04_trang_nhat_ky_hien_truoc_sau_bang_loi(as_user, conn):
    c = as_user("N1")
    loc = save(c, "0102", "CD0138", **{"Địa điểm": "Hội trường cũ"})
    save(c, "0102", "CD0138", truoc_id=loc.split("/")[-1], **{"Địa điểm": "Hội trường mới"})
    save(as_user("N2"), "0305", DU_XAC_NHAN)
    html = as_user("N4").get("/quan-tri/nhat-ky-hoat-dong").get_data(as_text=True)
    assert "Địa điểm: Hội trường cũ → Hội trường mới" in html
    assert "Phiên bản" in html and "Số văn bản" in html
    assert "Sau</span>Số văn bản: Nguồn xác nhận" in html and "trống →" not in html
    assert "<span>id</span>" not in html and "<span>ma_cd</span>" not in html   # không lộ tên trường kỹ thuật
    assert "<span>Công dân</span>" + DU_XAC_NHAN in html   # chương 11: quản trị thấy mã giả danh, không thấy họ tên
