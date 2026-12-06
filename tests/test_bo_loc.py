"""Bộ lọc nghiệp vụ phải chạy trước giới hạn và giữ đúng phạm vi quyền."""
import re

from test_chungtu import save


def test_citizen_filters_combine_and_search_unaccented(as_user, conn):
    p = conn.execute("SELECT ma_cd,so_cccd,ma_thon,tinh_trang,ngay_sinh FROM CONGDAN WHERE ma_cd='CD0001'").fetchone()
    c = as_user("N1")
    url = f"/ho-so?q={p['so_cccd']}&thon={p['ma_thon']}&tinh_trang={p['tinh_trang']}&nam_sinh={p['ngay_sinh'][:4]}"
    assert '/ho-so/CD0001' in c.get(url).get_data(as_text=True)
    assert 'Không tìm thấy công dân' in c.get(url + "1").get_data(as_text=True)
    name = conn.execute("SELECT ho_ten FROM CONGDAN WHERE ma_cd='CD0001'").fetchone()[0]
    from backend.core import text_search
    assert '/ho-so/CD0001' in c.get("/ho-so", query_string={"q": text_search(name)}).get_data(as_text=True)
    c = as_user("N3")
    assert '/ho-so/CD0001' not in c.get("/ho-so", query_string={"q": p["so_cccd"]}).get_data(as_text=True)
    html = c.get("/ho-so", query_string={"q": p["so_cccd"][-4:]}).get_data(as_text=True)
    assert '/ho-so/CD0001' in html and p["so_cccd"] not in html


def test_admin_log_filters_by_actor_state_dates_and_order(as_user, conn):
    conn.executemany("INSERT INTO NHATKY_DANGNHAP VALUES (?, 'ND01', ?, NULL, ?, '127.0.0.1')", [
        ("DN-F1", "2025-01-08 23:59:59", "Thất bại"),
        ("DN-F2", "2025-01-08 10:00:00", "Thất bại"),
        ("DN-F3", "2025-01-09 00:00:00", "Thất bại"),
        ("DN-F4", "2025-01-08 09:00:00", "Thành công"),
    ])
    conn.commit()
    c = as_user("N4")
    options = dict(q="troly", ketqua="Thất bại", tu_ngay="2025-01-08", den_ngay="2025-01-08", sap_xep="cu")
    html = c.get("/quan-tri/nhat-ky-dang-nhap", query_string=options).get_data(as_text=True)
    assert re.findall(r'data-ma="(DN-F\d)"', html) == ["DN-F2", "DN-F1"]
    assert "2 / 2 dòng" in html


def test_health_receipt_filter_columns_avoid_exposing_cccd(as_user, conn):
    c = as_user("N3")
    save(c, "0204", "CD0138", **{"Phân loại theo kết luận": "2", "so_van_ban": "SK-LỌC-01"})
    html = c.get("/suc-khoe/0204?dot=DOT2027").get_data(as_text=True)
    assert "SK-LỌC-01" in html and "data-filter-title=" in html and "4:select" in html
    raw_cccd = conn.execute("SELECT so_cccd FROM CONGDAN WHERE ma_cd='CD0138'").fetchone()[0]
    assert raw_cccd not in html

