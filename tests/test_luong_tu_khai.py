import io
import json
import uuid

from openpyxl import Workbook

from backend.bieumau import SCREENING_RESULT
from backend.nhapnguon import HEALTH_SOURCE, SHEETS
from conftest import post
from test_chungtu import payload, save

DOT = "DOT2027"
INTAKE = "/suc-khoe/0201"
SCREEN = "/suc-khoe/0202"
CALL = "/suc-khoe/0203"


def manual(client, citizen, history="Tiền sử cá nhân đã khai"):
    return post(client, INTAKE, {"dot": DOT, "cach_nhap": "ca_nhan", "khoa_gui": str(uuid.uuid4()),
                                "ma_cd": citizen, "ngay_khai": "2026-12-02", "tien_su_gd": "Không",
                                "tien_su_bt": history}, follow=False)


def xlsx(*ids):
    book = Workbook()
    tab = book.active
    tab.title = "Tu khai suc khoe"
    tab.append(SHEETS[tab.title])
    for cccd in ids:
        tab.append((cccd, "Không", "Theo phiếu đã nộp", "2026-12-02", "", ""))
    raw = io.BytesIO()
    book.save(raw)
    raw.seek(0)
    return raw


def test_health_pipeline_checks_role_round_and_current_self_report(as_user, conn):
    first, second = "CD0138", "CD0137"
    clerk = as_user("N1")
    assert "Tiếp nhận tự khai sức khỏe" in clerk.get(INTAKE).get_data(as_text=True)
    assert clerk.get(SCREEN).status_code == 403
    before = post(clerk, CALL, payload("0203", first))
    assert "Chỉ lưu giấy gọi khám cho công dân đạt sơ tuyển" in before.get_data(as_text=True)
    assert manual(clerk, first).status_code == 302
    cccd = conn.execute("SELECT so_cccd FROM CONGDAN WHERE ma_cd=?", (second,)).fetchone()[0]
    batch = post(clerk, INTAKE, {"dot": DOT, "cach_nhap": "excel", "tep_excel": (xlsx(cccd), "tu-khai.xlsx")})
    assert "Đã tiếp nhận tự khai" in batch.get_data(as_text=True)
    assert conn.execute("SELECT count(*) FROM CHUNGTU WHERE ma_cn=?", (HEALTH_SOURCE,)).fetchone()[0] == 2
    medical = as_user("N3")
    assert medical.get(INTAKE).status_code == medical.get(CALL).status_code == 403
    context = medical.get(f"/chung-tu/doi-chieu/0202?dot={DOT}&ma_cd={first}").get_data(as_text=True)
    assert "Tiền sử cá nhân đã khai" in context
    accepted = save(medical, "0202", first, **{SCREENING_RESULT: "Đạt"})
    save(medical, "0202", second, **{SCREENING_RESULT: "Không đạt"})
    clerk = as_user("N1")
    listing = clerk.get(f"{CALL}?dot={DOT}").get_data(as_text=True)
    assert f"ma_cd={first}" in listing and f"ma_cd={second}" not in listing
    assert "Chỉ lưu giấy gọi khám" in post(clerk, CALL, payload("0203", second)).get_data(as_text=True)
    assert "15 ngày" in post(clerk, CALL, {**payload("0203", first), "Thời gian có mặt": "2026-12-08T07:30"}).get_data(as_text=True)
    assert "/chung-tu/" in save(clerk, "0203", first)
    assert manual(clerk, first, "Tự khai đã điều chỉnh").status_code == 302
    assert "Chỉ lưu giấy gọi khám" in post(clerk, CALL, payload("0203", first)).get_data(as_text=True)
    data = json.loads(conn.execute("SELECT noi_dung FROM CHUNGTU WHERE id=?", (accepted.split("/")[-1],)).fetchone()[0])
    assert data["_tu_khai_id"]


def test_health_workbook_is_atomic_for_unknown_cccd(as_user, conn):
    cccd = conn.execute("SELECT so_cccd FROM CONGDAN WHERE ma_cd='CD0138'").fetchone()[0]
    client = as_user("N1")
    response = post(client, INTAKE, {"dot": DOT, "cach_nhap": "excel",
                                     "tep_excel": (xlsx(cccd, "000000000001"), "tu-khai.xlsx")})
    assert "chưa tìm thấy hồ sơ công dân" in response.get_data(as_text=True)
    assert conn.execute("SELECT count(*) FROM CHUNGTU WHERE ma_cn=?", (HEALTH_SOURCE,)).fetchone()[0] == 0
