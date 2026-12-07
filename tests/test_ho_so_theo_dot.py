from conftest import post
from backend.bieumau import EXEMPT_REASON, POLITICAL_RESULT
from test_chungtu import baseline_screening, save

DOT = "DOT2027"
ROSTER = "/ho-so?dot=" + DOT
ADD = "/nguon/cong-dan/them"


def add_person(client, conn, suffix, source):
    village = conn.execute("SELECT ma_thon FROM THON ORDER BY ma_thon LIMIT 1").fetchone()[0]
    cccd = "0402080000" + suffix
    data = {"dot": DOT, "ve": source, "ho_ten": "Công dân thử " + suffix,
            "ngay_sinh": "2008-03-15", "so_cccd": cccd, "quoc_tich": "Việt Nam",
            "noi_thuong_tru": "Địa chỉ kiểm thử", "ma_thon": village, "gioi_tinh": "Nam"}
    reply = post(client, ADD + f"?dot={DOT}&ve={source}", data, follow=False)
    assert reply.status_code == 302
    cid = conn.execute("SELECT ma_cd FROM CONGDAN WHERE so_cccd=?", (cccd,)).fetchone()[0]
    return cid, reply.location, cccd


def test_first_registration_can_add_one_citizen_and_continue(as_user, conn):
    client = as_user("N1")
    initial = client.get("/nguon/0103?dot=" + DOT).get_data(as_text=True)
    assert initial.count(">Đăng ký hồ sơ NVQS</summary>") == 1
    assert "Công dân chưa có hồ sơ" in initial and "Đăng ký công dân đã có hồ sơ" not in initial
    cid, location, _ = add_person(client, conn, "03", "dang_ky")
    assert "/nguon/0103" in location and "ma_cd=" + cid in location and DOT in location
    form = client.get(location).get_data(as_text=True)
    assert f'value="{cid}" selected' in form and "Ngày khai lý lịch và thân nhân" in form
    receipt = save(client, "0103", cid, **{"Giấy căn cước xuất trình": "Thẻ căn cước"})
    html = client.get(receipt).get_data(as_text=True)
    assert "Thêm công dân tiếp theo" in html and "Nội dung đã lưu" in html and ">Sửa</a>" in html
    assert conn.execute("SELECT 1 FROM GIAYCHUNGNHAN WHERE ma_cd=?", (cid,)).fetchone()
    page = client.get(ROSTER + "&q=" + cid).get_data(as_text=True)
    assert "Thêm hồ sơ" not in page and "data-roster-actions" in page
    assert "Xóa khỏi danh sách đợt" not in page
    blocked = post(client, f"/nguon/cong-dan/{cid}/go-khoi-dot", {"dot": DOT}, token_url=ROSTER)
    assert "đã có nghiệp vụ trong đợt này" in blocked.get_data(as_text=True)
    assert conn.execute("SELECT 1 FROM HOSO_DOT WHERE ma_cd=? AND ma_dot=?", (cid, DOT)).fetchone()


def test_roster_roles_and_remove_unreferenced_membership(as_user, conn):
    client = as_user("N1")
    cid, location, cccd = add_person(client, conn, "04", "danh_sach")
    assert location == ROSTER
    html = client.get(ROSTER + "&q=" + cid).get_data(as_text=True)
    assert "<th scope=\"col\">STT</th>" in html and "Sửa hồ sơ" in html
    assert "data-roster-actions" in html and "data-roster-row" in html and 'class="roster-actions"' not in html
    assert "Xóa khỏi danh sách đợt" in html and cccd in html
    assert "Công dân thử 04" not in client.get("/ho-so?dot=DOT2026&q=" + cid).get_data(as_text=True)
    for role in ("N2", "N3"):
        viewer = as_user(role)
        html = viewer.get(ROSTER + "&q=" + cid).get_data(as_text=True)
        assert "Công dân thử 04" in html and cccd[-4:] in html and cccd not in html
        assert "Sửa hồ sơ" not in html and "Xóa khỏi danh sách đợt" not in html
        assert post(viewer, f"/nguon/cong-dan/{cid}/go-khoi-dot", {"dot": DOT}, token_url=ROSTER).status_code == 403
    assert as_user("N4").get(ROSTER).status_code == 403
    client = as_user("N1")
    post(client, f"/nguon/cong-dan/{cid}/go-khoi-dot", {"dot": DOT}, token_url=ROSTER)
    assert "Công dân thử 04" not in client.get(ROSTER + "&q=" + cid).get_data(as_text=True)
    assert "Công dân thử 04" in client.get("/ho-so?dot=all&q=" + cid).get_data(as_text=True)


def test_receipt_history_opens_current_document_directly(as_user, conn):
    baseline_screening(conn, "CD0138")
    client = as_user("N3")
    original = save(client, "0202", "CD0138", so_van_ban="KET-QUA-CU")
    latest = save(client, "0202", "CD0138", so_van_ban="KET-QUA-HIEN-TAI", truoc_id=original.split("/")[-1])
    html = client.get("/suc-khoe/0202?dot=" + DOT).get_data(as_text=True)
    assert "KET-QUA-CU" not in html and f'href="{latest}">Mở chứng từ</a>' in html
    opened = client.get(latest).get_data(as_text=True)
    assert "Nội dung đã lưu" in opened and ">Sửa</a>" in opened and original in opened


def test_roster_filters_real_conclusions_by_round_and_role(as_user):
    cid = "CD0138"
    save(as_user("N3"), "0204", cid, **{"Phân loại theo kết luận": "3"})
    save(as_user("N2"), "0304", cid, **{POLITICAL_RESULT: "Đạt"})
    client = as_user("N1")
    save(client, "0303", cid, **{"Nội dung quyết định": "Tạm hoãn", EXEMPT_REASON: "Lý do đã xác nhận"})
    query = "&q=" + cid + "&suc_khoe=3&chinh_tri=DAT&quyet_dinh=TAM_HOAN"
    html = client.get(ROSTER + query).get_data(as_text=True)
    assert 'data-roster-row="' + cid + '"' in html and "Lý do đã xác nhận" in html
    assert "Loại 3" in html and "Kết luận chính trị" in html and "Tạm hoãn" in html
    assert 'data-roster-row="' + cid + '"' not in client.get(ROSTER + "&q=" + cid + "&suc_khoe=1").get_data(as_text=True)
    assert "Lý do đã xác nhận" not in client.get("/ho-so?dot=DOT2026" + query).get_data(as_text=True)
    html = as_user("N3").get(ROSTER + query).get_data(as_text=True)
    assert 'data-roster-row="' + cid + '"' in html and "Loại 3" in html
    assert "Kết luận chính trị" not in html and "Lý do đã xác nhận" not in html
