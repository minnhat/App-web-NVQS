from backend.bieumau import EXAM_PLACE, EXAM_TIME, POLITICAL_RESULT, SCREENING_RESULT
from backend.chungtu import META
from conftest import post
from test_chungtu import payload, save

DOT = "DOT2027"


def test_registration_to_serving_and_reports(as_user, conn, monkeypatch):
    monkeypatch.setenv("NVQS_TODAY", "2027-03-15")
    conn.execute("UPDATE DOTTUYENQUAN SET ngay_giao_quan='2027-02-20' WHERE ma_dot=?", (DOT,))
    village = conn.execute("SELECT ma_thon FROM THON ORDER BY ma_thon LIMIT 1").fetchone()[0]
    conn.commit()
    clerk = as_user("N1")
    name = "Nguyễn Văn A Kiểm Thử"
    person = {"dot": DOT, "ve": "dang_ky", "ho_ten": name, "ngay_sinh": "2006-03-10",
              "so_cccd": "000206000019", "gioi_tinh": "Nam", "quoc_tich": "Việt Nam",
              "noi_thuong_tru": "Địa chỉ kiểm thử", "ma_thon": village, "trinh_do_vh": "12/12"}
    added = post(clerk, "/nguon/cong-dan/them", person, follow=False)
    cid = conn.execute("SELECT ma_cd FROM CONGDAN WHERE so_cccd=?", (person["so_cccd"],)).fetchone()[0]
    assert f"ma_cd={cid}" in added.location
    registration = {**{key: value for key, value in payload("0103", cid).items() if key not in META},
                    "tiep_nhan_day_du": "1", "ngay_khai_ly_lich": "2026-12-02",
                    "Giấy căn cước xuất trình": "Thẻ căn cước"}
    missing = post(clerk, "/nguon/0103", registration)
    assert "thiếu ngay_khai" in missing.get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM GIAYCHUNGNHAN WHERE ma_cd=?", (cid,)).fetchone()
    registration.update(sk_ngay_khai="2026-12-02", sk_tien_su_gd="Không", sk_tien_su_bt="Tự khai đồng thời",
                        sk_tinh="Tỉnh ghi khi đăng ký", sk_ho_ten_bo="Họ tên bố do A khai")
    accepted = post(clerk, "/nguon/0103", registration, follow=False)
    assert accepted.status_code == 302
    assert "Xem và in giấy chứng nhận" in clerk.get(accepted.location).get_data(as_text=True)
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (cid,)).fetchone()[0] == "DA_DK"
    assert conn.execute("SELECT ngay_khai FROM LYLICH WHERE ma_cd=?", (cid,)).fetchone()[0] == "2026-12-02"
    assert conn.execute("SELECT json_extract(ban_chup,'$.tu_khai') FROM CT_CHUNGTU WHERE ma_cd=?", (cid,)).fetchone()[0]

    query = f"?dot={DOT}&ma_cd={cid}"
    medical = as_user("N3")
    intake = medical.get("/chung-tu/doi-chieu/0202" + query).get_data(as_text=True)
    assert "Tự khai đồng thời" in intake and "Tỉnh ghi khi đăng ký" in intake and "Họ tên bố do A khai" in intake
    screening = save(medical, "0202", cid, **{SCREENING_RESULT: "Đạt", EXAM_TIME: "2026-12-23T08:00",
                                            EXAM_PLACE: "Điểm khám thử"})
    receipt_id = screening.rsplit("/", 1)[1]
    print_draft = medical.get(f"/suc-khoe/0202/{receipt_id}/trinh-ky?dot={DOT}").get_data(as_text=True)
    assert "In bản trình ký" in print_draft and "Điểm khám thử" in print_draft
    assert "Hồ sơ chưa có giấy gọi khám" in post(medical, "/suc-khoe/0204", payload("0204", cid)).get_data(as_text=True)
    clerk = as_user("N1")
    assert "Điểm khám thử" in clerk.get("/suc-khoe/0203" + query).get_data(as_text=True)
    save(clerk, "0203", cid, **{"Thời gian có mặt": "2026-12-23T08:00", "Địa điểm": "Điểm khám thử"})
    medical = as_user("N3")
    save(medical, "0204", cid, ngay_van_ban="2026-12-23", ngay_nhan="2026-12-23",
         **{"Phân loại theo kết luận": "2", "Lý do và nhận xét": "Kết luận khám của đơn vị"})
    council = as_user("N2")
    assert name in council.get("/xet-duyet/0305?dot=" + DOT).get_data(as_text=True)
    reading = council.get("/chung-tu/doi-chieu/0305" + query).get_data(as_text=True)
    assert "Kết luận khám của đơn vị" in reading and "Lý lịch trong hồ sơ" in reading
    assert "thiếu kết luận chính trị đạt" in post(council, "/xet-duyet/0305", payload("0305", cid)).get_data(as_text=True)
    save(council, "0304", cid, ngay_van_ban="2026-12-26", ngay_nhan="2026-12-26", **{POLITICAL_RESULT: "Đạt"})
    save(council, "0305", cid, ngay_van_ban="2026-12-27", ngay_nhan="2026-12-27")
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (cid,)).fetchone()[0] == "DU_DK"
    report = post(council, "/bao-cao/0501", {"dot": DOT, "so_bc": "08"})
    assert name in report.get_data(as_text=True) and 'data-mau="MB08"' in report.get_data(as_text=True)
    draft = "/xet-duyet/lenh-trinh-ky" + query
    assert council.get(draft).status_code == 404
    clerk = as_user("N1")
    save(clerk, "0401", cid, so_van_ban="DS-XAC-NHAN")
    council = as_user("N2")
    assert "DS-XAC-NHAN" in council.get(draft).get_data(as_text=True)
    signed_fields = {"dot": DOT, "ma_cd": cid, "ngay_ky": "2027-02-03", "thoi_gian": "2027-02-20T07:30",
                     "noi_thuong_tru": person["noi_thuong_tru"], "dia_diem": "Điểm giao quân kiểm thử",
                     "co_quan": "UBND xã kiểm thử", "chuc_danh": "Chủ tịch", "nguoi_ky": "Người trình ký",
                     "can_cu": "Căn cứ danh sách đã phê duyệt số DS-XAC-NHAN."}
    induction_draft = post(council, draft, signed_fields).get_data(as_text=True)
    assert "In bản trình ký" in induction_draft and 'data-mau="MB09"' in induction_draft
    assert not conn.execute("SELECT 1 FROM CHUNGTU WHERE ma_cn='0402'").fetchone()
    clerk = as_user("N1")
    order = "LENH-CONG-DAN-A"
    save(clerk, "0402", cid, so_van_ban=order, ngay_van_ban="2027-02-03", ngay_nhan="2027-02-03",
         **{"Thời gian có mặt": "2027-02-20T07:30"})
    save(clerk, "0403", cid, **{"Số lệnh liên quan": order, "Ngày sự kiện": "2027-02-04",
                                "Tình trạng xác nhận": "Đã thông báo", "Dự kiến xuất ngũ theo văn bản": ""})
    before = clerk.get("/bao-cao/0502?nam=2027").get_data(as_text=True)
    assert name not in before
    handover = {"Số lệnh liên quan": order, "Ngày sự kiện": "2027-02-20", "Tình trạng xác nhận": "Đã giao nhận",
                "Đơn vị nhận": "Đơn vị nhận A", "Dự kiến xuất ngũ theo văn bản": ""}
    future = {**payload("0403", cid), **handover, "Ngày sự kiện": "2027-03-16"}
    assert "Ngày giao nhận thực tế không được sau hôm nay" in post(clerk, "/goi-nhap-ngu/0403", future).get_data(as_text=True)
    save(clerk, "0403", cid, so_van_ban="BB-GIAO-NHAN-A", **handover)
    serving = clerk.get(f"/ho-so/{cid}").get_data(as_text=True)
    assert "Đơn vị nhận A" in serving and "20/02/2029" in serving and "Mốc tham chiếu 24 tháng" in serving
    assert "BB-GIAO-NHAN-A" in serving
    assert "Đơn vị nhận A" in clerk.get("/bao-cao/0502?nam=2027").get_data(as_text=True)
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (cid,)).fetchone()[0] == "DA_NHAP_NGU"
