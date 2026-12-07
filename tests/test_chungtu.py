"""Bảng 2.7 – tiếp nhận nguồn, phiên bản, phạm vi và báo cáo qua endpoint thật."""
import io
import uuid
import pytest
from backend.bieumau import EXAM_PLACE, EXAM_TIME, FORMS
from backend import core
from backend.chungtu import META, OPTIONS
from conftest import post

PREFIX = {"01":"nguon","02":"suc-khoe","03":"xet-duyet","04":"goi-nhap-ngu"}
# KS09: giấy triệu tập, lệnh gọi giao trước ít nhất 15 ngày (ngày văn bản mặc định 03/12/2026)
GIAO_TRUOC_15 = ("0102", "0201", "0203", "0402", "0404")
# Seed: công dân đợt 2027 đã có đủ xác nhận (đăng ký, tuổi, khám loại 1 – 3, chính trị đạt, trình độ văn hóa)
DU_XAC_NHAN = "CD0010"


def role(code):
    if code in ("0202","0204","0205"):
        return "N3"
    return "N2" if code in ("0302","0304","0305") else "N1"


def payload(code,cid):
    fields = {k:OPTIONS[k][0] if k in OPTIONS else "Nội dung nguồn" for k in FORMS[code][1].split("|")}
    for date_field in ("Ngày cấp","Ngày đăng ký","Ngày sự kiện","Ngày hiệu lực","Dự kiến xuất ngũ theo văn bản"):
        if date_field in fields:
            fields[date_field]="2026-12-04"
    values = dict.fromkeys(META,"Nguồn xác nhận")
    values.update(fields,ma_cd=cid,khoa_gui=str(uuid.uuid4()),ngay_nhan="2026-12-04",ngay_van_ban="2026-12-03",dot="DOT2027")
    if code=="0401":
        values["tep"]=(io.BytesIO(b"approved list"),"approved.txt")
    if code in GIAO_TRUOC_15:
        values["Thời gian có mặt"] = "2026-12-20T07:30"
    if code == "0202":
        values.update({EXAM_TIME: "", EXAM_PLACE: ""})
    return values


def baseline_screening(conn, cid, result=None, dot="DOT2027"):
    if not conn.execute("SELECT 1 FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot=?", (cid, dot)).fetchone():
        ident = core.next_id(conn, "PHIEUSUCKHOE", "ma_phieu", "PSK", 5)
        conn.execute(
            "INSERT INTO PHIEUSUCKHOE(ma_phieu,ma_cd,ma_dot,ngay_khai,kl_so_tuyen,ma_nd,ten_nd) "
            "VALUES (?,?,?,'2026-12-01',?,'ND03','Cán bộ y tế kiểm thử')", (ident, cid, dot, result),
        )
    conn.commit()


def chuan_bi(client, code, cid):
    """Tiền đề nghiệp vụ cho văn bản mới (KS09, Bảng 4.6): seed đã lưu sẵn giấy đăng ký (B06) cho mọi công dân,
    nên lập giấy đăng ký mới thì bỏ giấy lưu sẵn; ghi kết quả khám cần giấy gọi khám trong đợt."""
    if not isinstance(cid, str) or not cid:
        return
    db = core.connect(client.application.config["DATABASE"])
    try:
        if code == "0102" and not db.execute("SELECT 1 FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) "
                                             "WHERE v.ma_cn='0102' AND c.ma_cd=?", (cid,)).fetchone():
            db.execute("DELETE FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay='DANG_KY'", (cid,))
        if code == "0204" and not db.execute(
                "SELECT 1 FROM GIAYTRIEUTAP WHERE ma_cd=? AND ma_dot='DOT2027' AND loai_giay='KHAM_SK' "
                "UNION SELECT 1 FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) WHERE v.ma_cn='0203' AND c.ma_cd=?",
                (cid, cid)).fetchone():
            db.execute("INSERT INTO GIAYTRIEUTAP VALUES (?, 'KHAM_SK', ?, 'DOT2027', '2026-11-20', 'Chủ tịch kiểm thử', "
                       "'2026-12-05 07:30:00', 'Trạm y tế', 1, 'ND01', 'Cán bộ kiểm thử')", ("GTT-KT-" + cid, cid))
        db.commit()
    finally:
        db.close()


def lenh_goc(client, cid="CD0137", so="LG-GOC"):
    """Lệnh gọi gốc đã lưu trong đợt để lệnh bổ sung tham chiếu (KS10)."""
    save(client, "0401", cid)
    save(client, "0402", cid, so_van_ban=so)
    return so


def save(client,code,cid,**overrides):
    chuan_bi(client, code, cid)
    url = "/"+PREFIX[code[:2]]+"/"+code
    r = post(client,url,{**payload(code,cid),**overrides},follow=False)
    assert r.status_code==302 and "/chung-tu/" in r.location, r.get_data(as_text=True)[-800:]
    return r.location


@pytest.mark.parametrize("code",FORMS)
def test_source_roundtrip(code,as_user,conn):
    if code in ("0202", "0203"):
        baseline_screening(conn, "CD0138", "DAT" if code == "0203" else None)
    c=as_user(role(code))
    extra = {}
    if code == "0402":
        save(c, "0401", "CD0138")
    if code == "0404":
        extra["Số lệnh liên quan"] = lenh_goc(c)
    if code == "0305":
        extra["Kết quả đã xác nhận"] = "Không đủ điều kiện"
    loc=save(c,code,"CD0138",**extra)
    assert c.get(loc).status_code==200
    mode = "&mau=MB05" if code == "0301" else ""
    listing = c.get("/" + PREFIX[code[:2]] + "/" + code + "?dot=DOT2027" + mode).get_data(as_text=True)
    assert 'href="' + loc + '"' in listing
    row=conn.execute("SELECT v.*,c.ma_cd FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) WHERE v.ma_cn=?",(code,)).fetchone()
    assert row["ma_cn"]==code and row["ma_cd"]=="CD0138" and row["nguoi_ky"]=="Nguồn xác nhận"
    assert as_user("N4").get(loc).status_code==403
    assert as_user("N4").get(loc+"/tep").status_code==403


@pytest.mark.parametrize("code",FORMS)
def test_missing_source_rolls_back(code,as_user,conn):
    c=as_user(role(code))
    response=post(c,"/"+PREFIX[code[:2]]+"/"+code,{**payload(code,"CD0138"),"nguoi_ky":""})
    assert "Chưa lưu" in response.get_data(as_text=True)
    assert conn.execute("SELECT count(*) FROM CHUNGTU").fetchone()[0]==0


def test_version_retry_and_original(as_user,conn):
    c=as_user("N1")
    token=str(uuid.uuid4())
    loc=save(c,"0401","CD0138",khoa_gui=token)
    assert save(c,"0401","CD0138",khoa_gui=token)==loc
    assert c.get(loc+"/tep").data==b"approved list"
    new=save(c,"0401",["CD0137","CD0138"],truoc_id=loc.split("/")[-1])
    assert new!=loc and conn.execute("SELECT count(*) FROM CT_CHUNGTU").fetchone()[0]==3
    assert conn.execute("SELECT max(phien_ban) FROM CHUNGTU").fetchone()[0]==2



def test_csv_approved_roster_requires_original_and_preserves_order(as_user, conn):
    c = as_user("N1")
    source = b"\xef\xbb\xbfma_cd\r\nCD0138\r\nCD0137\r\n"
    url = "/goi-nhap-ngu/0401"
    for raw in (source, b"ma_cd\nCD0138\nCD0138\n"):
        response = post(c, url, {**payload("0401", ""), "tep": "",
                                 "ds_csv": (io.BytesIO(raw), "danh-sach.csv")})
        assert "Chưa lưu" in response.get_data(as_text=True)
    assert conn.execute("SELECT count(*) FROM CHUNGTU").fetchone()[0] == 0
    loc = save(c, "0401", [], tep="", ds_csv=(io.BytesIO(source), "danh-sach.csv"), csv_goc="1")
    assert c.get(loc+"/tep").data == source
    assert [r[0] for r in conn.execute("SELECT ma_cd FROM CT_CHUNGTU ORDER BY rowid")] == ["CD0138", "CD0137"]


def test_registration_uses_existing_identity_and_role_specific_forms(as_user, conn):
    import json

    c = as_user("N1")
    html = c.get("/nguon/0103?ma_cd=CD0138").get_data(as_text=True)
    assert 'value="CD0138" selected' in html and 'data-fill=' in html
    loc = save(c, "0103", "CD0138", **{"Họ tên khai sinh": "", "Quốc tịch": "", "Giới tính": ""})
    assert c.get(loc).status_code == 200
    saved = json.loads(conn.execute("SELECT noi_dung FROM CHUNGTU").fetchone()[0])
    citizen = conn.execute("SELECT ho_ten,gioi_tinh FROM CONGDAN WHERE ma_cd='CD0138'").fetchone()
    assert saved["Họ tên khai sinh"] == citizen[0] and saved["Giới tính"] == citizen[1]
    html = c.get("/xet-duyet/0301?mau=MB06").get_data(as_text=True)
    assert 'name="Sức khỏe hiện tại"' in html and 'name="Tài liệu kèm theo"' not in html
    c = as_user("N3")
    html = c.get("/suc-khoe/0204").get_data(as_text=True)
    assert 'select name="Phân loại theo kết luận"' in html
    assert 'select name="Mắt · Điểm"' in html and c.get("/nguon/0103").status_code == 403
