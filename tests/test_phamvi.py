import json
from conftest import post
from test_chungtu import save


def test_nhat_ky_cu_va_moi_khong_lo_giay_kem(as_user,conn):
    marker="XÁC-NHẬN-RIÊNG-7391"
    c=as_user("N1")
    loc=save(c,"0301","CD0138",**{"Mẫu đơn":"MB05","Tài liệu kèm theo":marker})
    assert marker in c.get(loc).get_data(as_text=True)
    assert not conn.execute("SELECT 1 FROM NHATKY_HOATDONG WHERE noidung LIKE ?",("%"+marker+"%",)).fetchone()
    conn.execute("INSERT INTO NHATKY_HOATDONG VALUES (?,?,?,?,?,?)",("HDCU","ND01","2026-12-04 08:00:00","Thêm","DONTAMHOAN",json.dumps({"ma_cd":"CD0138","giay_to_kem":marker},ensure_ascii=False)))
    conn.commit()
    admin=as_user("N4")
    html=admin.get("/quan-tri/nhat-ky-hoat-dong").get_data(as_text=True)
    assert marker not in html and "CD0138" in html
    assert admin.get(loc).status_code==403


def test_n3_khong_doc_nhan_xet_ly_lich(as_user,conn):
    cid=conn.execute("SELECT ma_cd FROM LYLICH LIMIT 1").fetchone()[0]
    marker="NHẬN-XÉT-RIÊNG-4491"
    conn.execute("UPDATE LYLICH SET nhan_xet_xa=? WHERE ma_cd=?",(marker,cid))
    conn.commit()
    assert marker in as_user("N2").get("/ho-so/"+cid).get_data(as_text=True)
    c=as_user("N3")
    assert marker not in c.get("/ho-so/"+cid).get_data(as_text=True)
    assert c.get("/bao-cao/0501").status_code==403


def test_ky_bao_cao_truoc_va_sau_xuat_ngu(as_user,conn):
    c=as_user("N1")
    cid=conn.execute("SELECT ma_cd FROM LENHGOI WHERE kq_giao_nhan='DA_GIAO' LIMIT 1").fetchone()[0]
    name=conn.execute("SELECT ho_ten FROM CONGDAN WHERE ma_cd=?",(cid,)).fetchone()[0]
    save(c,"0403",cid,**{"Ngày sự kiện":"2030-06-02","Tình trạng xác nhận":"Gia hạn"})
    save(c,"0403",cid,**{"Ngày sự kiện":"2030-07-02","Tình trạng xác nhận":"Xuất ngũ"})
    assert name in c.get("/bao-cao/0502?nam=2030&loai=quy&quy=2").get_data(as_text=True)
    assert name not in c.get("/bao-cao/0502?nam=2030&loai=quy&quy=3").get_data(as_text=True)


def test_mb10_loc_khoang_nam_nhap_ngu(as_user):
    c = as_user("N1")
    html = c.get("/bao-cao/0502?nam=2030&tu_nam=2025&den_nam=2025").get_data(as_text=True)
    assert "<td>2025</td>" in html and "<td>2026</td>" not in html
    assert "Kỳ báo cáo không hợp lệ" in c.get("/bao-cao/0502?tu_nam=2027&den_nam=2025").get_data(as_text=True)
