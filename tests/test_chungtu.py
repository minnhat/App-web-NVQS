"""Bảng 2.7 – tiếp nhận nguồn, phiên bản, phạm vi và báo cáo qua endpoint thật."""
import io
import uuid
import pytest
from backend.bieumau import EXAM_PLACE, EXAM_TIME, FORMS
import core
from backend.chungtu import META, OPTIONS
from conftest import post

PREFIX = {"01":"nguon","02":"suc-khoe","03":"xet-duyet","04":"goi-nhap-ngu"}
# KS09: giấy triệu tập, lệnh gọi giao trước ít nhất 15 ngày (ngày văn bản mặc định 03/12/2026)
GIAO_TRUOC_15 = ("0102", "0201", "0203", "0402", "0404")
# B03: trường hợp tạm hoãn đầu tiên (Điểm a khoản 1 Điều 41) hiển thị trên đơn MB05
TRUONG_HOP = "Điểm a khoản 1 Điều 41: Chưa đủ sức khỏe phục vụ tại ngũ theo kết luận của Hội đồng khám sức khỏe"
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
    if code == "0301":
        values["Trường hợp tạm hoãn"] = TRUONG_HOP
    return values


def baseline_screening(conn, cid, result=None, dot="DOT2027"):
    if not conn.execute("SELECT 1 FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot=?", (cid, dot)).fetchone():
        ident = core.next_id(conn, "PHIEUSUCKHOE", "ma_phieu", "PSK", 5)
        conn.execute(
            "INSERT INTO PHIEUSUCKHOE(ma_phieu,ma_cd,ma_dot,ngay_khai,kl_so_tuyen,ma_nd,ten_nd) "
            "VALUES (?,?,?,'2026-12-01',?,'ND03','Cán bộ y tế kiểm thử')", (ident, cid, dot, result),
        )
    conn.commit()


def hoi_dong_du(db, cid, dien_goi=None):
    """Hồ sơ Hội đồng đã xác nhận đủ điều kiện (B07 chính trị đạt, B12 đã chốt, B13 đủ điều kiện, đúng mã kiểm tra);
    dien_goi ghi sẵn danh sách cấp tỉnh đã phê duyệt với diện gọi đó."""
    if not db.execute("SELECT 1 FROM LYLICH WHERE ma_cd=?", (cid,)).fetchone():
        db.execute("INSERT INTO LYLICH(ma_ll,ma_cd,ngay_khai,dan_toc,ma_nd,ten_nd) "
                   "VALUES (?,?,'2026-04-10','Kinh','ND01','Cán bộ kiểm thử')",
                   (core.next_id(db, "LYLICH", "ma_ll", "LL", 4), cid))
    db.execute("UPDATE LYLICH SET nhan_xet_xa='Lý lịch rõ ràng',ngay_nhan_xet='2026-11-28',kl_chinh_tri='DAT',"
               "nguoi_nhan_xet='Trưởng Công an xã (giả lập)',ma_nd_xm='ND02' WHERE ma_cd=?", (cid,))
    card = db.execute("SELECT ma_phieu,da_chot FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot='DOT2027'", (cid,)).fetchone()
    if not card:
        ident = core.next_id(db, "PHIEUSUCKHOE", "ma_phieu", "PSK", 5)
        db.execute("INSERT INTO PHIEUSUCKHOE(ma_phieu,ma_cd,ma_dot,ngay_khai,ma_nd,ten_nd) "
                   "VALUES (?,?,'DOT2027','2026-11-01','ND03','Cán bộ y tế kiểm thử')", (ident, cid))
        card = {"ma_phieu": ident, "da_chot": 0}
    if not card["da_chot"]:
        db.execute("UPDATE PHIEUSUCKHOE SET phan_loai_sk=1,ngay_ket_luan='2026-12-01',"
                   "nguoi_ket_luan='Chủ tịch hội đồng khám (giả lập)' WHERE ma_phieu=?", (card["ma_phieu"],))
        db.execute("UPDATE PHIEUSUCKHOE SET da_chot=1 WHERE ma_phieu=?", (card["ma_phieu"],))
        db.execute("UPDATE PHIEUSUCKHOE SET ma_kiem_tra=? WHERE ma_phieu=?",
                   (core.ma_kiem_tra_psk(db, card["ma_phieu"]), card["ma_phieu"]))
    row = db.execute("SELECT ma_xd FROM XETDUYET WHERE ma_cd=? AND ma_dot='DOT2027'", (cid,)).fetchone()
    ident = row[0] if row else core.next_id(db, "XETDUYET", "ma_xd", "XD", 5)
    if not row:
        db.execute("INSERT INTO XETDUYET(ma_xd,ma_cd,ma_dot,ma_nd,ten_nd) VALUES (?,?,'DOT2027','ND02','Hội đồng')",
                   (ident, cid))
    db.execute("UPDATE XETDUYET SET ngay_xet='2026-12-02',du_dieu_kien=1,ly_do_khong_du=NULL,"
               "tt_xet_duyet=COALESCE(?,COALESCE(tt_xet_duyet,'HD_THONG_QUA')),so_qd_ds_tinh=COALESCE(?,so_qd_ds_tinh),"
               "dien_goi=COALESCE(?,dien_goi) WHERE ma_xd=?",
               ("TINH_PD" if dien_goi else None, "QD-DS-KT" if dien_goi else None, dien_goi, ident))
    db.execute("UPDATE XETDUYET SET ma_kiem_tra=? WHERE ma_xd=?", (core.ma_kiem_tra_xd(db, ident), ident))


def chuan_bi(client, code, cid):
    """Tiền đề nghiệp vụ cho văn bản mới (KS09, Bảng 4.6): seed đã lưu sẵn giấy đăng ký (B06) cho mọi công dân,
    nên lập giấy đăng ký mới thì bỏ giấy lưu sẵn; ghi kết quả khám cần giấy gọi khám trong đợt;
    phúc tra cần phiếu khám đã chốt (B12); xác minh chính trị cần lý lịch (B07)."""
    if code == "0401" and isinstance(cid, list):
        db = core.connect(client.application.config["DATABASE"])
        try:
            for one in cid:
                hoi_dong_du(db, one)
            db.commit()
        finally:
            db.close()
    if not isinstance(cid, str) or not cid:
        return
    db = core.connect(client.application.config["DATABASE"])
    try:
        if code == "0401":
            hoi_dong_du(db, cid)
        if code == "0404":   # người thay thế thuộc diện dự phòng đã được cấp tỉnh phê duyệt
            hoi_dong_du(db, cid, "DU_PHONG")
        if code == "0102" and not db.execute("SELECT 1 FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) "
                                             "WHERE v.ma_cn='0102' AND c.ma_cd=?", (cid,)).fetchone():
            db.execute("DELETE FROM GIAYTRIEUTAP WHERE ma_cd=? AND loai_giay='DANG_KY'", (cid,))
        if code == "0204" and not db.execute(
                "SELECT 1 FROM GIAYTRIEUTAP WHERE ma_cd=? AND ma_dot='DOT2027' AND loai_giay='KHAM_SK' "
                "UNION SELECT 1 FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) WHERE v.ma_cn='0203' AND c.ma_cd=?",
                (cid, cid)).fetchone():
            db.execute("INSERT INTO GIAYTRIEUTAP VALUES (?, 'KHAM_SK', ?, 'DOT2027', '2026-11-20', 'Chủ tịch kiểm thử', "
                       "'2026-12-05 07:30:00', 'Trạm y tế', 1, 'ND01', 'Cán bộ kiểm thử')", ("GTT-KT-" + cid, cid))
        if code == "0205":
            card = db.execute("SELECT ma_phieu,da_chot FROM PHIEUSUCKHOE WHERE ma_cd=? AND ma_dot='DOT2027'",
                              (cid,)).fetchone()
            if not card:
                ident = core.next_id(db, "PHIEUSUCKHOE", "ma_phieu", "PSK", 5)
                db.execute("INSERT INTO PHIEUSUCKHOE(ma_phieu,ma_cd,ma_dot,ngay_khai,ma_nd,ten_nd) "
                           "VALUES (?,?,'DOT2027','2026-11-01','ND03','Cán bộ y tế kiểm thử')", (ident, cid))
                card = {"ma_phieu": ident, "da_chot": 0}
            if not card["da_chot"]:
                db.execute("UPDATE PHIEUSUCKHOE SET phan_loai_sk=2,ngay_ket_luan='2026-12-01',"
                           "nguoi_ket_luan='Chủ tịch hội đồng khám (giả lập)',da_chot=1 WHERE ma_phieu=?",
                           (card["ma_phieu"],))
        if code == "0304" and not db.execute("SELECT 1 FROM LYLICH WHERE ma_cd=?", (cid,)).fetchone():
            db.execute("INSERT INTO LYLICH(ma_ll,ma_cd,ngay_khai,dan_toc,ma_nd,ten_nd) "
                       "VALUES (?,?,'2026-04-10','Kinh','ND01','Cán bộ kiểm thử')",
                       (core.next_id(db, "LYLICH", "ma_ll", "LL", 4), cid))
        db.commit()
    finally:
        db.close()


def lenh_goc(client, cid="CD0137", so="LG-GOC"):
    """Lệnh gọi gốc đã lưu trong đợt để lệnh bổ sung tham chiếu (KS10)."""
    save(client, "0401", cid)
    save(client, "0402", cid, so_van_ban=so)
    # KS10: lệnh bổ sung chỉ thay lệnh có kết quả bị trả về (B14.kq_giao_nhan = TRA_VE)
    save(client, "0403", cid, **{"Số lệnh liên quan": so, "Tình trạng xác nhận": "Trả về"})
    return so


def lenh_da_ky(client, cid):
    """Lệnh gọi đã ký của công dân trong đợt (B14) để ghi kết quả giao nhận (04.04.03)."""
    db = core.connect(client.application.config["DATABASE"])
    try:
        row = db.execute("SELECT so_lenh FROM LENHGOI WHERE ma_cd=? AND ma_dot='DOT2027' ORDER BY so_lenh DESC",
                         (cid,)).fetchone()
        if row:
            return row[0]
        so = "LG-KT-" + cid
        db.execute("INSERT INTO LENHGOI(so_lenh,ma_cd,ma_dot,ngay_ky,nguoi_ky,thoi_gian_co_mat,dia_diem,ma_nd,ten_nd) "
                   "VALUES (?,?,'DOT2027','2026-11-01','Chủ tịch kiểm thử','2026-11-20 07:00:00','Sân UBND xã',"
                   "'ND01','Cán bộ kiểm thử')", (so, cid))
        db.commit()
        return so
    finally:
        db.close()


def save(client,code,cid,**overrides):
    chuan_bi(client, code, cid)
    if code == "0403" and "Số lệnh liên quan" not in overrides and isinstance(cid, str):
        overrides["Số lệnh liên quan"] = lenh_da_ky(client, cid)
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
    html = c.get("/nguon/don-tinh-nguyen").get_data(as_text=True)
    assert 'name="Sức khỏe hiện tại"' in html and 'name="Tài liệu kèm theo"' not in html
    c = as_user("N3")
    html = c.get("/suc-khoe/0204").get_data(as_text=True)
    assert 'select name="Phân loại theo kết luận"' in html
    assert 'select name="Mắt · Điểm"' in html and c.get("/nguon/0103").status_code == 403
