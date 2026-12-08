from conftest import post
from test_chungtu import DU_XAC_NHAN, baseline_screening, save

DOT = "DOT2027"
CID = "CD0138"
REVIEW = "/xet-duyet/0305?dot=" + DOT
DRAFT = "/xet-duyet/lenh-trinh-ky"


def test_review_reads_political_and_health_records_in_role_scope(as_user, conn):
    citizen = conn.execute("SELECT ma_cd FROM LYLICH LIMIT 1").fetchone()[0]
    conn.execute("UPDATE LYLICH SET qua_trinh_ban_than=? WHERE ma_cd=?", ("Bản khai chính trị để đối chiếu", citizen))
    conn.commit()
    baseline_screening(conn, citizen)
    query = f"?dot={DOT}&ma_cd={citizen}"
    health_client = as_user("N3")
    save(health_client, "0202", citizen, **{"Kết luận sơ tuyển": "Kết luận sức khỏe đã xác nhận"})
    assert health_client.get("/chung-tu/doi-chieu/0304" + query).status_code == 403
    html = health_client.get("/chung-tu/doi-chieu/0204" + query).get_data(as_text=True)
    assert "Kết luận sức khỏe đã xác nhận" in html and "Bản khai chính trị để đối chiếu" not in html
    older = health_client.get(f"/chung-tu/doi-chieu/0204?dot=DOT2026&ma_cd={citizen}").get_data(as_text=True)
    assert "Kết luận sức khỏe đã xác nhận" not in older
    council = as_user("N2")
    html = council.get("/chung-tu/doi-chieu/0304" + query).get_data(as_text=True)
    assert "Bản khai chính trị để đối chiếu" in html and "Kết luận sức khỏe đã xác nhận" not in html
    html = council.get("/chung-tu/doi-chieu/0305" + query).get_data(as_text=True)
    assert "Bản khai chính trị để đối chiếu" in html and "Kết luận sức khỏe đã xác nhận" in html


def test_council_filters_confirmed_results_and_prints_eligible_report(as_user, conn):
    other = "CD0137"
    council = as_user("N2")
    save(council, "0305", DU_XAC_NHAN, so_van_ban="BB-DU", ngay_van_ban="2026-12-03")
    save(council, "0305", other, so_van_ban="BB-KHONG-DU", ngay_van_ban="2026-12-04",
         **{"Kết quả đã xác nhận": "Không đủ điều kiện"})
    village = conn.execute("SELECT ma_thon FROM CONGDAN WHERE ma_cd=?", (DU_XAC_NHAN,)).fetchone()[0]
    html = council.get(REVIEW + f"&thon={village}&ket_qua=1&tu_ngay=2026-12-03&den_ngay=2026-12-03").get_data(as_text=True)
    results = html.split('aria-labelledby="ket-qua-xet-duyet"')[1].split("</section>")[0]
    assert "BB-DU" in results and "BB-KHONG-DU" not in results
    html = council.get(REVIEW + "&ket_qua=0").get_data(as_text=True)
    results = html.split('aria-labelledby="ket-qua-xet-duyet"')[1].split("</section>")[0]
    assert "BB-KHONG-DU" in results and "BB-DU" not in results
    report = post(council, "/bao-cao/0501", {"dot": DOT, "so_bc": "18"})
    assert 'data-mau="MB08"' in report.get_data(as_text=True)
    approved, rejected = [conn.execute("SELECT ho_ten FROM CONGDAN WHERE ma_cd=?", (cid,)).fetchone()[0]
                          for cid in (DU_XAC_NHAN, other)]
    paper = report.get_data(as_text=True).split('class="print-page mb08"')[1]
    assert approved in paper and rejected not in paper


def test_council_prepares_and_prints_but_clerk_records_signed_order(as_user, conn):
    draft = f"{DRAFT}?dot={DOT}&ma_cd={CID}"
    council = as_user("N2")
    assert council.get(draft).status_code == 404
    assert council.get("/goi-nhap-ngu/0402").status_code == 403
    clerk = as_user("N1")
    assert clerk.get(draft).status_code == 403
    save(clerk, "0401", CID, so_van_ban="DS-PD-01")
    council = as_user("N2")
    assert "DS-PD-01" in council.get(draft).get_data(as_text=True)
    data = {"dot": DOT, "ma_cd": CID, "ngay_ky": "2026-12-04", "thoi_gian": "2026-12-25T07:30",
            "noi_thuong_tru": "Địa chỉ đã đối chiếu", "dia_diem": "Điểm tập trung kiểm thử",
            "co_quan": "Ủy ban nhân dân xã kiểm thử", "chuc_danh": "Chủ tịch",
            "nguoi_ky": "Người trình ký", "can_cu": "Căn cứ danh sách đã phê duyệt số DS-PD-01."}
    html = post(council, draft, data).get_data(as_text=True)
    assert "In bản trình ký" in html and 'data-mau="MB09"' in html
    assert "Điểm tập trung kiểm thử" in html and "Địa chỉ đã đối chiếu" in html
    assert "15 ngày" in post(council, draft, {**data, "thoi_gian": "2026-12-10T07:30"}).get_data(as_text=True)
    assert conn.execute("SELECT count(*) FROM CHUNGTU WHERE ma_cn='0402'").fetchone()[0] == 0
    clerk = as_user("N1")
    loc = save(clerk, "0402", CID, nguoi_ky="Người đã ký", **{"Địa điểm": "Điểm tập trung trên lệnh đã ký"})
    html = clerk.get(loc).get_data(as_text=True)
    assert "In lệnh gọi nhập ngũ" in html and "Người đã ký" in html
    assert as_user("N2").get(loc).status_code == 403
