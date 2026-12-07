import io

from test_chungtu import DU_XAC_NHAN, save


def test_registration_and_approval_follow_dates_and_scope(as_user, conn):
    c = as_user("N1")
    expected = conn.execute(
        "SELECT COUNT(*) FROM GIAYCHUNGNHAN WHERE ngay_dang_ky BETWEEN '2025-01-01' AND '2025-12-31'"
    ).fetchone()[0]
    home = c.get("/?nam=2025").get_data(as_text=True)
    assert "Thống kê đăng ký và phê duyệt" in home
    assert f'data-metric="1">{expected}</dd>' in home
    assert f'data-chart-total="{expected}">\n  <figcaption>Đăng ký theo quý' in home

    source = save(c, "0401", ["CD0137", "CD0138"], so_van_ban="QD-THU-2025",
                  ngay_van_ban="2025-02-14", ngay_nhan="2025-02-17")
    pdf = (io.BytesIO(b"qd dieu chinh"), "qd.pdf")
    save(c, "0401", "CD0137", so_van_ban="QD-THAY-2026", tep=pdf,
         ngay_van_ban="2026-01-10", ngay_nhan="2026-01-10", truoc_id=source.rsplit("/", 1)[1])
    page = c.get("/goi-nhap-ngu/0401?dot=DOT2027&nam=2025").get_data(as_text=True)
    assert 'data-metric="1">2</dd>' in page and 'data-metric="2">1</dd>' in page
    updated = c.get("/goi-nhap-ngu/0401?dot=DOT2027&nam=2026").get_data(as_text=True)
    assert 'data-metric="1">1</dd>' in updated and 'data-metric="2">1</dd>' in updated
    excluded = c.get("/goi-nhap-ngu/0401?dot=DOT2026&nam=2025").get_data(as_text=True)
    assert 'data-metric="1">0</dd>' in excluded
    day = c.get("/goi-nhap-ngu/0401?dot=DOT2027&nam=2025&tu_ngay=2025-02-14&den_ngay=2025-02-14").get_data(as_text=True)
    assert 'data-metric="1">2</dd>' in day
    filtered = c.get("/?nam=2025&tu_ngay=2025-02-14&den_ngay=2025-02-14").get_data(as_text=True)
    assert 'data-chart-total="2">\n  <figcaption>Phê duyệt theo quý' in filtered
    assert 'class="ring-piece series-1"' in filtered
    assert 'data-chart-total="0">\n  <figcaption>Đăng ký theo quý' in filtered
    assert "Chưa có số liệu." in filtered
    assert "Khoảng ngày chưa hợp lệ" in c.get("/?nam=2025&tu_ngay=2025-10-10&den_ngay=2025-01-01").get_data(as_text=True)


def test_administration_has_daily_log_totals_and_account_counts_without_citizen_data(as_user, conn):
    for ident, date, state in (
        ("TEST-1", "2025-03-01 23:59:59", "Thành công"),
        ("TEST-2", "2025-03-01 10:00:00", "Thất bại"),
        ("TEST-3", "2025-03-02 00:00:00", "Thành công"),
    ):
        conn.execute("INSERT INTO NHATKY_DANGNHAP VALUES (?, 'ND01', ?, NULL, ?, '127.0.0.1')",
                     (ident, date, state))
    conn.commit()
    c = as_user("N4")
    html = c.get("/?nam=2025&tu_ngay=2025-03-01&den_ngay=2025-03-01").get_data(as_text=True)
    assert "Thống kê quản trị" in html
    assert 'data-metric="1">1</dd>' in html and 'data-metric="2">1</dd>' in html
    assert "Tài khoản theo nhóm" in html and "Công dân đã đăng ký" not in html
    assert 'data-chart-total="2">\n  <figcaption>Kết quả đăng nhập' in html
    assert "Trạng thái tài khoản hiện tại" in html and "Đăng ký theo quý" not in html
    assert c.get("/goi-nhap-ngu/0401?nam=2025").status_code == 403
    for role in ("N2", "N3"):
        page = as_user(role).get("/?nam=2025").get_data(as_text=True)
        assert "Thống kê quản trị" not in page and "Thống kê đăng ký và phê duyệt" not in page




def test_review_and_health_dashboards_count_permitted_receipt_versions(as_user, conn):
    council = as_user("N2")
    original = save(council, "0304", "CD0138", ngay_van_ban="2025-02-14", ngay_nhan="2025-02-14")
    save(council, "0304", "CD0138", ngay_van_ban="2025-06-01", ngay_nhan="2025-06-01",
         truoc_id=original.rsplit("/", 1)[1])
    save(council, "0305", DU_XAC_NHAN, ngay_van_ban="2025-03-02", ngay_nhan="2025-03-02")
    year = council.get("/?nam=2025").get_data(as_text=True)
    assert "Thống kê xét duyệt" in year and "Thống kê sức khỏe" not in year
    assert 'data-chart-total="2"' in year and "<figcaption>Chứng từ theo loại</figcaption>" in year
    assert 'data-metric="1">1</dd>' in year and 'data-metric="3">1</dd>' in year
    february = "/?nam=2025&tu_ngay=2025-02-01&den_ngay=2025-02-28"
    assert 'data-metric="1">1</dd>' in council.get(february).get_data(as_text=True)

    from test_chungtu import baseline_screening
    baseline_screening(conn, "CD0138")
    medical = as_user("N3")
    save(medical, "0202", "CD0138", ngay_van_ban="2025-02-14", ngay_nhan="2025-02-14")
    health = medical.get(february).get_data(as_text=True)
    assert "Thống kê sức khỏe" in health and "Thống kê xét duyệt" not in health
    assert 'data-chart-total="1"' in health and 'data-metric="1">1</dd>' in health

    conn.execute("DELETE FROM PHANQUYEN WHERE ma_nhom='N2' AND ma_quyen='Q030304'")
    conn.commit()
    limited = as_user("N2").get("/?nam=2025").get_data(as_text=True)
    assert "Kết quả xác minh" not in limited and 'data-chart-total="1"' in limited


def test_registration_table_matches_certificate_period_and_saved_members(as_user, conn):
    c = as_user("N1")
    people = conn.execute(
        "SELECT c.ma_cd,c.so_cccd,c.que_quan FROM CONGDAN c JOIN GIAYCHUNGNHAN n USING(ma_cd) "
        "WHERE n.ngay_dang_ky BETWEEN '2025-01-01' AND '2025-12-31'"
    ).fetchall()
    html = c.get("/nguon/0101?nam=2025").get_data(as_text=True)
    body = html.split('class="citizen-roster"', 1)[1].split("</table>", 1)[0]
    assert "STT" in body and "Quê quán" in body and "CCCD" in body
    assert len(people) == 6
    for person in people:
        assert person["so_cccd"] in body and "/ho-so/" + person["ma_cd"] in body
    outside = c.get("/nguon/0101?nam=1900").get_data(as_text=True)
    assert "Chưa có giấy chứng nhận trong khoảng ngày" in outside
    loc = save(c, "0101", ["CD0138", "CD0137"])
    receipt = c.get(loc).get_data(as_text=True)
    assert receipt.index("/ho-so/CD0138") < receipt.index("/ho-so/CD0137")
    assert "Công dân trong danh sách" in receipt and "data-print" not in receipt
    assert as_user("N4").get("/nguon/0101?nam=2025").status_code == 403
