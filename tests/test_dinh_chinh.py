import io
import json

import pytest

from backend.bieumau import BAN_THAN_FIELD, BAN_THAN_LABEL
from backend.lylich import RELATIVE_FIELDS
from conftest import post
from test_chungtu import PREFIX, baseline_screening, payload, save


@pytest.mark.parametrize(("role", "code", "field"), [
    ("N1", "0102", "Địa điểm"),
    ("N2", "0304", "Nội dung xác nhận"),
    ("N3", "0202", "Kết luận sơ tuyển"),
])
def test_role_corrects_current_receipt(role, code, field, as_user, conn):
    if code == "0202":
        baseline_screening(conn, "CD0138")
    client = as_user(role)
    old = save(client, code, "CD0138", tep=(io.BytesIO(b"source"), "nguon.pdf"),
               **{field: "Giá trị trước"})
    base = f"/{PREFIX[code[:2]]}/{code}"
    old_id = old.split("/")[-1]
    edit = f"{base}?dot=DOT2027&sua={old_id}"
    html = client.get(edit).get_data(as_text=True)
    assert "Giá trị trước" in html and ">Cập nhật</button>" in html
    assert 'name="truoc_id" value="' + old_id + '"' in html
    assert as_user("N4").get(edit).status_code == 403
    client = as_user(role)
    wrong = post(client, edit, {**payload(code, "CD0137"), "truoc_id": old_id})
    assert "Phiên bản phải thuộc cùng hồ sơ" in wrong.get_data(as_text=True)
    new = save(client, code, "CD0138", truoc_id=old_id, **{field: "Giá trị đã chỉnh"})
    rows = conn.execute("SELECT id,truoc_id,phien_ban,noi_dung FROM CHUNGTU ORDER BY id").fetchall()
    assert [json.loads(row["noi_dung"])[field] for row in rows] == ["Giá trị trước", "Giá trị đã chỉnh"]
    assert rows[1]["phien_ban"] == 2 and rows[1]["truoc_id"] == rows[0]["id"]
    assert client.get(new + "/tep").data == client.get(old + "/tep").data == b"source"
    assert "Xem phiên bản trước" in client.get(new).get_data(as_text=True)
    assert client.get(edit).status_code == 302
    stale = post(client, base, {**payload(code, "CD0138"), "truoc_id": old_id})
    assert "Chỉ được cập nhật phiên bản hiện tại" in stale.get_data(as_text=True)
    assert conn.execute("SELECT count(*) FROM CHUNGTU").fetchone()[0] == 2


def test_registration_correction_updates_personal_section_and_keeps_verification(as_user, conn):
    client = as_user("N1")
    registration = {
        "Giấy căn cước xuất trình": "Thẻ căn cước",
        "Ngày khai và chữ ký công dân": "2026-12-03",
        BAN_THAN_FIELD: "Kinh tế: làm việc tại địa phương. Chính trị: tham gia Đoàn.",
    }
    original = save(client, "0103", "CD0138", **registration)
    before = conn.execute("SELECT kl_chinh_tri FROM LYLICH WHERE ma_cd='CD0138'").fetchone()[0]
    edit_id = original.split("/")[-1]
    html = client.get(f"/nguon/0103?dot=DOT2027&sua={edit_id}").get_data(as_text=True)
    assert BAN_THAN_LABEL in html and registration[BAN_THAN_FIELD] in html and "data-add-relative" in html
    registration[BAN_THAN_FIELD] = "Kinh tế: làm nông. Chính trị: sinh hoạt Đoàn từ năm 2024."
    updated = save(client, "0103", "CD0138", truoc_id=edit_id, than_nhan_batch="1",
                   than_nhan_stt="", than_nhan_ho_ten_tn="Thân nhân trên phiếu", than_nhan_quan_he="Anh",
                   than_nhan_nam_sinh_tn="", than_nhan_nghe_nghiep_tn="", than_nhan_tinh_hinh_kt_ct="",
                   **registration)
    assert registration[BAN_THAN_FIELD] in client.get(updated).get_data(as_text=True)
    dossier = client.get("/ho-so/CD0138").get_data(as_text=True)
    assert BAN_THAN_LABEL in dossier and registration[BAN_THAN_FIELD] in dossier
    assert "Thân nhân trên phiếu" in dossier
    bio = conn.execute("SELECT qua_trinh_ban_than,kl_chinh_tri FROM LYLICH WHERE ma_cd='CD0138'").fetchone()
    assert tuple(bio) == (registration[BAN_THAN_FIELD], before)


def test_n1_updates_canonical_biography_and_relatives(as_user, conn):
    cid = conn.execute("SELECT ma_cd FROM LYLICH ORDER BY ma_cd LIMIT 1").fetchone()[0]
    edit = f"/nguon/ly-lich/{cid}"
    assert as_user("N2").get(edit).status_code == 403
    client = as_user("N1")
    bio = dict(conn.execute("SELECT * FROM LYLICH WHERE ma_cd=?", (cid,)).fetchone())
    answer = "Kinh tế: phụ giúp gia đình. Chính trị: sinh hoạt Đoàn."
    data = {key: value for key, value in bio.items() if value is not None}
    data.update(qua_trinh_ban_than=answer, kl_chinh_tri="KHONG_DAT" if bio["kl_chinh_tri"] == "DAT" else "DAT")
    assert BAN_THAN_LABEL in client.get(edit).get_data(as_text=True)
    assert post(client, edit, data, follow=False).status_code == 302
    updated = conn.execute("SELECT qua_trinh_ban_than,kl_chinh_tri FROM LYLICH WHERE ma_cd=?", (cid,)).fetchone()
    assert tuple(updated) == (answer, bio["kl_chinh_tri"])
    relative = {"quan_he": "Anh", "ho_ten_tn": "Nguyễn Văn Kiểm Thử", "tinh_hinh_kt_ct": "Làm nông"}
    assert post(client, edit + "?them_than_nhan=1", relative, follow=False).status_code == 302
    number = conn.execute("SELECT max(stt) FROM CT_LYLICH WHERE ma_ll=?", (bio["ma_ll"],)).fetchone()[0]
    url = f"{edit}?than_nhan={number}"
    assert post(client, url, {**relative, "tinh_hinh_kt_ct": "Làm việc tại địa phương"}, follow=False).status_code == 302
    assert "Làm việc tại địa phương" in client.get(f"/ho-so/{cid}").get_data(as_text=True)


def test_n1_saves_biography_and_multiple_relatives_together(as_user, conn):
    bio = dict(conn.execute(
        "SELECT * FROM LYLICH l WHERE (SELECT count(*) FROM CT_LYLICH WHERE ma_ll=l.ma_ll)>=2 LIMIT 1"
    ).fetchone())
    ma_cd, ma_ll = bio["ma_cd"], bio["ma_ll"]
    client = as_user("N1")
    edit = f"/nguon/ly-lich/{ma_cd}"
    profile = client.get(f"/ho-so/{ma_cd}").get_data(as_text=True)
    assert f'href="{edit}">Sửa lý lịch</a>' in profile and 'them_than_nhan=1' not in profile
    assert 'data-add-relative' in client.get(edit).get_data(as_text=True)
    rows = [dict(row) for row in conn.execute("SELECT * FROM CT_LYLICH WHERE ma_ll=? ORDER BY stt", (ma_ll,))]
    number_before = len(rows)
    for index, row in enumerate(rows[:2], 1):
        row["tinh_hinh_kt_ct"] = f"Nội dung đã sửa {index}"
    rows.append({"stt": "", "ho_ten_tn": "Người thân mới", "quan_he": "Anh"})
    data = {k: v for k, v in bio.items() if v is not None}
    data.update(qua_trinh_ban_than="Kinh tế và chính trị đã sửa", than_nhan_batch="1")
    for name in ("stt", *RELATIVE_FIELDS):
        data["than_nhan_" + name] = [row[name] if row.get(name) is not None else "" for row in rows]
    result = post(client, edit, data, follow=False)
    assert result.status_code == 302
    html = client.get(result.location).get_data(as_text=True)
    for value in ("Kinh tế và chính trị đã sửa", "Nội dung đã sửa 1", "Nội dung đã sửa 2", "Người thân mới"):
        assert value in html
    assert conn.execute("SELECT count(*) FROM CT_LYLICH WHERE ma_ll=?", (ma_ll,)).fetchone()[0] == number_before + 1
    data["than_nhan_stt"][0] = "99999"
    data["qua_trinh_ban_than"] = "Không được lưu khi một dòng bị lỗi"
    assert post(client, edit, data).status_code == 200
    assert conn.execute("SELECT qua_trinh_ban_than FROM LYLICH WHERE ma_ll=?", (ma_ll,)).fetchone()[0] == "Kinh tế và chính trị đã sửa"


def test_n1_adds_and_corrects_citizen_identity(as_user, conn):
    add = "/nguon/cong-dan/them"
    assert as_user("N3").get(add).status_code == 403
    client = as_user("N1")
    village = conn.execute("SELECT ma_thon FROM THON LIMIT 1").fetchone()[0]
    data = {"ho_ten": "Nguyễn Văn Kiểm Thử", "ngay_sinh": "2008-01-22", "so_cccd": "000208000001",
            "quoc_tich": "Việt Nam", "noi_thuong_tru": "Hộ kiểm thử", "ma_thon": village, "gioi_tinh": "Nam"}
    created = post(client, add, data, follow=False)
    assert created.status_code == 302
    citizen = conn.execute("SELECT ma_cd FROM CONGDAN WHERE so_cccd=?", (data["so_cccd"],)).fetchone()[0]
    url = f"/nguon/cong-dan/{citizen}/sua"
    assert "Sửa thông tin công dân" in client.get(url).get_data(as_text=True)
    response = post(client, url, {**data, "que_quan": "Quê quán đã sửa", "tinh_trang": "DA_NHAP_NGU"})
    assert "Quê quán đã sửa" in response.get_data(as_text=True)
    assert conn.execute("SELECT tinh_trang FROM CONGDAN WHERE ma_cd=?", (citizen,)).fetchone()[0] == "TRONG_DIEN"


def test_n4_can_delete_unused_catalog_but_foreign_key_preserves_records(as_user, conn):
    url = "/quan-tri/danh-muc"
    client = as_user("N4")
    post(client, url, {"loai": "thon", "ten_thon": "Thôn kiểm thử"})
    new = conn.execute("SELECT ma_thon FROM THON WHERE ten_thon='Thôn kiểm thử'").fetchone()[0]
    form = {"loai": "thon", "ma": new}
    assert "Thôn kiểm thử" in client.get(f"{url}?loai=thon&sua={new}").get_data(as_text=True)
    post(client, url, {**form, "hanh_dong": "sua", "ten_thon": "Thôn đã cập nhật"})
    assert conn.execute("SELECT ten_thon FROM THON WHERE ma_thon=?", (new,)).fetchone()[0] == "Thôn đã cập nhật"
    post(client, url, {**form, "hanh_dong": "xoa"})
    assert conn.execute("SELECT 1 FROM THON WHERE ma_thon=?", (new,)).fetchone() is None
    used = conn.execute("SELECT ma_thon FROM CONGDAN LIMIT 1").fetchone()[0]
    response = post(client, url, {**form, "ma": used, "hanh_dong": "xoa"})
    assert "đang được sử dụng trong hồ sơ" in response.get_data(as_text=True)
    assert conn.execute("SELECT 1 FROM THON WHERE ma_thon=?", (used,)).fetchone() is not None
    assert as_user("N1").get(url).status_code == 403
