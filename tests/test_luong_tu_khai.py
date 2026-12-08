import base64
import io
import json
import uuid

from openpyxl import Workbook

from backend.bieumau import SCREENING_RESULT
from backend.nhapnguon import HEALTH_PLEDGE, HEALTH_SOURCE, LEGACY_HEALTH, SHEETS
from conftest import post
from test_chungtu import payload, save

DOT = "DOT2027"
INTAKE = "/suc-khoe/0202/tu-khai"   # 02.02.02 (BP3) gom tiếp nhận tự khai, Bảng 2.1
SUMMON = "/suc-khoe/0201"
SCREEN = "/suc-khoe/0202"
CALL = "/suc-khoe/0203"


def manual(client, citizen, history="Tiền sử cá nhân đã khai"):
    return post(client, INTAKE, {"dot": DOT, "cach_nhap": "ca_nhan", "khoa_gui": str(uuid.uuid4()),
                                "ma_cd": citizen, "ngay_khai": "2026-12-02", "tien_su_gd": "Không",
                                "tien_su_bt": history}, follow=False)


def xlsx(*ids, legacy=False):
    book = Workbook()
    tab = book.active
    tab.title = "Tu khai suc khoe"
    columns = ("so_cccd", *LEGACY_HEALTH) if legacy else SHEETS[tab.title]
    tab.append(columns)
    for cccd in ids:
        row = {"so_cccd": cccd, "tien_su_gd": "Không", "tien_su_bt": "Theo phiếu đã nộp",
               "ngay_khai": "2026-12-02", "nguoi_khai": "Người khai trên Excel", "tinh": "Tỉnh trên Excel"}
        tab.append([row.get(column) for column in columns])
    raw = io.BytesIO()
    book.save(raw)
    raw.seek(0)
    return raw


def test_health_pipeline_checks_role_round_and_current_self_report(as_user, conn):
    first, second = "CD0138", "CD0137"
    clerk = as_user("N1")
    assert "Lập giấy triệu tập sơ tuyển sức khỏe" in clerk.get(f"{SUMMON}?dot={DOT}").get_data(as_text=True)
    assert clerk.get(INTAKE).status_code == clerk.get(SCREEN).status_code == 403
    before = post(clerk, CALL, payload("0203", first))
    assert "Chỉ lưu giấy gọi khám cho công dân đạt sơ tuyển" in before.get_data(as_text=True)
    medical = as_user("N3")
    assert "Nhập tự khai sức khỏe" in medical.get(INTAKE).get_data(as_text=True)
    assert manual(medical, first).status_code == 302
    cccd = conn.execute("SELECT so_cccd FROM CONGDAN WHERE ma_cd=?", (second,)).fetchone()[0]
    batch = post(medical, INTAKE, {"dot": DOT, "cach_nhap": "excel", "tep_excel": (xlsx(cccd), "tu-khai.xlsx")})
    assert "Đã tiếp nhận tự khai" in batch.get_data(as_text=True)
    saved = conn.execute("SELECT ban_chup FROM CT_CHUNGTU WHERE ma_cd=? ORDER BY id DESC LIMIT 1", (second,)).fetchone()
    assert json.loads(saved["ban_chup"])["tu_khai"]["Tỉnh"] == "Tỉnh trên Excel"
    assert conn.execute("SELECT count(*) FROM CHUNGTU WHERE ma_cn=?", (HEALTH_SOURCE,)).fetchone()[0] == 2
    assert medical.get(SUMMON).status_code == medical.get(CALL).status_code == 403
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
    assert manual(as_user("N3"), first, "Tự khai đã điều chỉnh").status_code == 302
    clerk = as_user("N1")
    assert "Chỉ lưu giấy gọi khám" in post(clerk, CALL, payload("0203", first)).get_data(as_text=True)
    data = json.loads(conn.execute("SELECT noi_dung FROM CHUNGTU WHERE id=?", (accepted.split("/")[-1],)).fetchone()[0])
    assert data["_tu_khai_id"]


def test_health_workbook_is_atomic_for_unknown_cccd(as_user, conn):
    cccd = conn.execute("SELECT so_cccd FROM CONGDAN WHERE ma_cd='CD0138'").fetchone()[0]
    client = as_user("N3")
    response = post(client, INTAKE, {"dot": DOT, "cach_nhap": "excel",
                                     "tep_excel": (xlsx(cccd, "000000000001"), "tu-khai.xlsx")})
    assert "chưa tìm thấy hồ sơ công dân" in response.get_data(as_text=True)
    assert conn.execute("SELECT count(*) FROM CHUNGTU WHERE ma_cn=?", (HEALTH_SOURCE,)).fetchone()[0] == 0


def test_full_mb07_intake_preserves_photo_and_displays_declaration_to_medical(as_user, conn):
    citizen = "CD0138"
    image = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+X2TkAAAAASUVORK5CYII=")
    clerk = as_user("N3")
    form = clerk.get(INTAKE + "?dot=" + DOT).get_data(as_text=True)
    assert 'name="ho_ten_bo"' in form and 'name="nam_sinh_me"' in form and 'name="anh_4x6"' in form
    fields = {"dot": DOT, "cach_nhap": "ca_nhan", "khoa_gui": str(uuid.uuid4()), "ma_cd": citizen,
              "ngay_khai": "2026-12-02", "tien_su_gd": "Không", "tien_su_bt": "Theo giấy đã nộp",
              "ho_ten_bo": "Bố theo phiếu", "nam_sinh_bo": "1971", "ho_ten_me": "Mẹ theo phiếu",
              "nam_sinh_me": "1974", "tinh": "Tỉnh theo phiếu", "huyen": "Huyện theo phiếu",
              "noi_thuong_tru": "Thường trú theo phiếu", "nguoi_khai": "Người ký trên phiếu", "cam_doan": HEALTH_PLEDGE}
    invalid = post(clerk, INTAKE, {**fields, "nam_sinh_me": "20", "anh_4x6": (io.BytesIO(image), "anh.png")})
    assert "Năm sinh của mẹ chưa hợp lệ" in invalid.get_data(as_text=True)
    assert conn.execute("SELECT count(*) FROM CHUNGTU WHERE ma_cn=?", (HEALTH_SOURCE,)).fetchone()[0] == 0
    assert post(clerk, INTAKE, {**fields, "anh_4x6": (io.BytesIO(image), "anh.png")}, follow=False).status_code == 302
    entry = conn.execute("SELECT id,ban_chup FROM CT_CHUNGTU WHERE ma_cd=? ORDER BY id DESC LIMIT 1", (citizen,)).fetchone()
    health = json.loads(entry["ban_chup"])["tu_khai"]
    assert health["Họ và tên bố"] == "Bố theo phiếu" and health["Nơi đăng ký thường trú"] == "Thường trú theo phiếu"
    photo_url = f'/suc-khoe/tu-khai/{entry["id"]}/{citizen}/anh'
    yte = as_user("N3")
    context = yte.get(f"/chung-tu/doi-chieu/0202?dot={DOT}&ma_cd={citizen}").get_data(as_text=True)
    assert "Người ký trên phiếu" in context and "Huyện theo phiếu" in context and photo_url in context
    photo = yte.get(photo_url)
    assert photo.data == image and photo.content_type == "image/png" and photo.cache_control.no_store
    assert as_user("N2").get(photo_url).status_code == 403


def test_legacy_six_column_health_excel_still_imports(as_user, conn):
    cccd = conn.execute("SELECT so_cccd FROM CONGDAN WHERE ma_cd='CD0138'").fetchone()[0]
    clerk = as_user("N3")
    response = post(clerk, INTAKE, {"dot": DOT, "cach_nhap": "excel",
                                   "tep_excel": (xlsx(cccd, legacy=True), "tu-khai-cu.xlsx")})
    assert "Đã tiếp nhận tự khai" in response.get_data(as_text=True)
