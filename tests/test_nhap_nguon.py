"""Luồng nhập ba phần hồ sơ và bàn giao kết quả giữa các vai trò."""
import io
import json

from openpyxl import Workbook
from backend.nhapnguon import SHEETS

from conftest import post
from test_chungtu import save

IMPORT = "/nguon/bo-ho-so"
DOT = "DOT2027"
CCCD = "099008654321"


def workbook(client, invalid_last_row=False):
    assert client.get(IMPORT + "/mau").status_code == 404
    book = Workbook()
    book.remove(book.active)
    for tab, headers in SHEETS.items():
        book.create_sheet(tab).append(headers)
    data = {
        "Ho so": {"so_cccd": CCCD, "ho_ten": "Công dân thử nhập Excel", "ngay_sinh": "2008-05-04",
                   "gioi_tinh": "Nữ", "quoc_tich": "Việt Nam", "noi_thuong_tru": "Địa chỉ thử", "ma_thon": "T01"},
        "Ly lich": {"so_cccd": CCCD, "ngay_khai": "2026-12-04", "dan_toc": "Kinh", "cha_ho_ten": "Thân nhân thử"},
        "Tu khai suc khoe": {"so_cccd": CCCD, "ngay_khai": "2026-12-04", "tien_su_gd": "Không",
                             "tien_su_bt": "Tự khai riêng trên tệp thử"},
    }
    for tab, values in data.items():
        sheet = book[tab]
        sheet.append([values.get(cell.value) for cell in sheet[1]])
        if invalid_last_row:
            more = dict(values, so_cccd="099008654322")
            if tab == "Ho so":
                more["ma_thon"] = "SAI"
            sheet.append([more.get(cell.value) for cell in sheet[1]])
    stream = io.BytesIO()
    book.save(stream)
    return stream.getvalue()


def upload(client, raw):
    return post(client, IMPORT, {"dot": DOT, "bo_ho_so": (io.BytesIO(raw), "bo-ho-so.xlsx")}, follow=False)


def test_import_and_transfer_between_roles(as_user, conn):
    n1 = as_user("N1")
    raw = workbook(n1)
    r = upload(n1, raw)
    assert r.status_code == 302
    detail = r.location
    assert n1.get(detail + "/tep").data == raw
    assert upload(n1, raw).location == detail
    assert "bo-ho-so.xlsx" in n1.get(IMPORT + "?dot=" + DOT).get_data(as_text=True)
    person = conn.execute("SELECT * FROM CONGDAN WHERE so_cccd=?", (CCCD,)).fetchone()
    assert person["gioi_tinh"] == "Nu"
    cid = person["ma_cd"]
    assert conn.execute("SELECT dan_toc FROM LYLICH WHERE ma_cd=?", (cid,)).fetchone()[0] == "Kinh"
    assert conn.execute("SELECT ho_ten_tn FROM CT_LYLICH WHERE quan_he='Cha' AND ho_ten_tn='Thân nhân thử'").fetchone()
    assert conn.execute("SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_cd=?", (cid,)).fetchone()[0] == 0
    assert n1.get("/suc-khoe/0202").status_code == 403
    assert n1.get("/xet-duyet/0305").status_code == 403
    profile = n1.get("/ho-so/" + cid).get_data(as_text=True)
    assert "Lý lịch trong bộ hồ sơ Excel" in profile and "Thân nhân thử" in profile
    assert "Tự khai riêng trên tệp thử" in profile and "Tải bộ hồ sơ Excel đã nộp" in profile

    n3 = as_user("N3")
    assert n3.get(detail + "/tep").status_code == 403
    assert n3.get("/ket-qua-nhan").status_code == 403
    profile = n3.get("/ho-so/" + cid).get_data(as_text=True)
    assert "Tự khai riêng trên tệp thử" in profile and "Thân nhân thử" not in profile
    save(n3, "0202", cid, **{"Kết luận sơ tuyển": "Đủ theo tổ sơ tuyển", "Tiền sử bản thân": ""})
    stored = conn.execute("SELECT noi_dung FROM CHUNGTU WHERE ma_cn='0202'").fetchone()[0]
    assert json.loads(stored)["Tiền sử bản thân"] == "Tự khai riêng trên tệp thử"

    n2 = as_user("N2")
    assert n2.get(IMPORT).status_code == 403
    save(n2, "0305", cid, **{"Kết quả đã xác nhận": "Không đủ điều kiện"})
    assert as_user("N4").get(detail).status_code == 403

    inbox = as_user("N1").get("/ket-qua-nhan?dot=" + DOT).get_data(as_text=True)
    assert person["ho_ten"] in inbox
    # Kết quả lấy từ B12.kl_so_tuyen, B13.du_dieu_kien; chữ tự do trên chứng từ không thay kết luận đã mã hóa
    row = inbox[inbox.index(person["ho_ten"]):].split("</tr>")[0]
    assert "<td>Đạt</td>" in row and "Không đủ điều kiện" in row and "Đủ theo tổ sơ tuyển" not in row
    assert "Tự khai riêng trên tệp thử" not in inbox


def test_excel_validation_does_not_save_first_row_if_later_row_invalid(as_user, conn):
    c = as_user("N1")
    r = upload(c, workbook(c, invalid_last_row=True))
    assert r.status_code == 200 and "dòng 3" in r.get_data(as_text=True)
    assert conn.execute("SELECT COUNT(*) FROM CONGDAN WHERE so_cccd=?", (CCCD,)).fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM CHUNGTU").fetchone()[0] == 0


def test_approved_csv_is_one_file(as_user, conn):
    c = as_user("N1")
    raw = b"ma_cd\nCD0138\nCD0137\n"
    loc = save(c, "0401", [], tep=(io.BytesIO(raw), "da-phe-duyet.csv"))
    assert c.get(loc + "/tep").data == raw
    members = conn.execute("SELECT ma_cd FROM CT_CHUNGTU ORDER BY rowid").fetchall()
    assert [m[0] for m in members] == ["CD0138", "CD0137"]

