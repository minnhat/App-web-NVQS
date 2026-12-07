"""Mã chức năng ba cấp theo Bảng 2.2, 4.8: 21 chức năng nghiệp vụ; tách 01.03.01 / 03.03.01; lệnh bổ sung thuộc 04.04.02."""
import json
import uuid

from backend import rights
from conftest import post
from test_chungtu import lenh_goc, payload, save

BANG_2_2 = ["01.01.01", "01.01.02", "01.01.03", "01.01.04", "01.01.05", "01.03.01",
            "02.02.01", "02.02.02", "02.02.03", "02.02.04", "02.02.05",
            "03.03.01", "03.03.02", "03.03.03", "03.03.04", "03.03.05", "03.05.01",
            "04.04.01", "04.04.02", "04.04.03", "04.05.02"]
TINH_NGUYEN = "/nguon/don-tinh-nguyen"
TAM_HOAN = "/xet-duyet/0301"


def test_danh_muc_dung_21_chuc_nang_bang_2_2_va_quyen_bang_4_8(conn):
    nghiep_vu = [c.ma for c in rights.CHUC_NANG if c.nhom_cn in ("01", "02", "03", "04")]
    assert nghiep_vu == BANG_2_2
    quyen = {r[0] for r in conn.execute("SELECT ma_quyen FROM QUYEN")}
    assert {"Q" + m.replace(".", "") for m in BANG_2_2} <= quyen
    assert not any(len(q) == 5 and q[1:3] in ("01", "02", "03", "04", "05") for q in quyen)   # không còn mã hai cấp cũ
    cap = {(n, q) for n, q in conn.execute("SELECT ma_nhom, ma_quyen FROM PHANQUYEN")}
    assert ("N1", "Q010301") in cap and ("N1", "Q030301") in cap and ("N2", "Q030501") in cap
    assert ("N1", "Q040502") in cap and ("N2", "Q040502") not in cap


def test_hai_loai_don_la_hai_chuc_nang_rieng(as_user, conn):
    c = as_user("N1")
    assert 'data-ma="01.03.01"' in c.get(TINH_NGUYEN).get_data(as_text=True)
    assert 'data-ma="03.03.01"' in c.get(TAM_HOAN).get_data(as_text=True)
    redirect = c.get(TAM_HOAN + "?mau=MB06&dot=DOT2027")
    assert redirect.status_code == 307 and redirect.location.startswith(TINH_NGUYEN)
    conn.execute("DELETE FROM PHANQUYEN WHERE ma_nhom='N1' AND ma_quyen='Q010301'")
    conn.commit()
    c = as_user("N1")
    assert c.get(TINH_NGUYEN).status_code == 403 and c.get(TAM_HOAN).status_code == 200


def test_loai_don_do_chuc_nang_quyet_dinh_khong_theo_truong_an(as_user, conn):
    c = as_user("N1")
    form = {**payload("0301", "CD0138"), "Mẫu đơn": "MB05"}
    r = post(c, TINH_NGUYEN, form, follow=False)
    assert r.status_code == 302 and "/chung-tu/" in r.location
    ident = r.location.rsplit("/", 1)[1]
    data = json.loads(conn.execute("SELECT noi_dung FROM CHUNGTU WHERE id=?", (ident,)).fetchone()[0])
    assert data["Mẫu đơn"] == "MB06"
    assert c.get(f"{TAM_HOAN}?dot=DOT2027&sua={ident}").status_code == 404      # không sửa đơn tình nguyện ở 03.03.01
    assert c.get(f"{TINH_NGUYEN}?dot=DOT2027&sua={ident}").status_code == 200
    tam_hoan = save(c, "0301", "CD0137", **{"Mẫu đơn": "MB06", "Tài liệu kèm theo": "Giấy xác nhận"})
    data = json.loads(conn.execute("SELECT noi_dung FROM CHUNGTU WHERE id=?",
                                   (tam_hoan.rsplit("/", 1)[1],)).fetchone()[0])
    assert data["Mẫu đơn"] == "MB05"
    conn.execute("DELETE FROM PHANQUYEN WHERE ma_nhom='N1' AND ma_quyen='Q010301'")
    conn.commit()
    c = as_user("N1")
    assert c.get(f"/chung-tu/{ident}").status_code == 403          # xem đơn theo quyền của đúng chức năng
    assert c.get(tam_hoan).status_code == 200


def test_lenh_bo_sung_thuoc_04_04_02(as_user, conn):
    c = as_user("N1")
    html = c.get("/").get_data(as_text=True)
    assert 'href="/goi-nhap-ngu/0404"' not in html          # không còn mục menu riêng
    assert 'href="/goi-nhap-ngu/0404' in c.get("/goi-nhap-ngu/0402?dot=DOT2027").get_data(as_text=True)
    assert "/chung-tu/" in save(c, "0404", "CD0138", **{"Số lệnh liên quan": lenh_goc(c)})
    conn.execute("DELETE FROM PHANQUYEN WHERE ma_nhom='N1' AND ma_quyen='Q040402'")
    conn.commit()
    c = as_user("N1")
    assert c.get("/goi-nhap-ngu/0404").status_code == c.get("/goi-nhap-ngu/0402").status_code == 403


def test_nang_cap_csdl_doi_ma_quyen_cu_giu_quyen_da_cap(conn):
    from database.upgrade import upgrade

    # Dựng lại trạng thái CSDL cũ (mã hai cấp) từ phân quyền hiện tại
    moi_sang_cu = {"Q" + rights.CN_CHUNG_TU[ma].replace(".", ""): "Q" + ma
                   for ma in ("0101", "0102", "0103", "0104", "0105", "0201", "0202", "0203", "0204", "0205",
                              "0302", "0303", "0304", "0305", "0401", "0402", "0403")}
    moi_sang_cu.update({"Q010301": "Q0301", "Q030301": "Q0301", "Q030501": "Q0501", "Q040502": "Q0502"})
    conn.execute("DELETE FROM PHANQUYEN WHERE ma_nhom='N2' AND ma_quyen='Q030304'")   # quyền đã thu hồi phải giữ nguyên
    conn.commit()
    truoc = {(n, q) for n, q in conn.execute("SELECT ma_nhom, ma_quyen FROM PHANQUYEN")}
    conn.executemany("INSERT OR IGNORE INTO QUYEN VALUES (?, ?, '')", [(q, q) for q in {*moi_sang_cu.values(), "Q0404"}])
    conn.executemany("INSERT OR IGNORE INTO PHANQUYEN SELECT ma_nhom, ? FROM PHANQUYEN WHERE ma_quyen=?",
                     [(old, new) for new, old in moi_sang_cu.items()])
    conn.execute("INSERT INTO PHANQUYEN VALUES ('N1', 'Q0404')")
    conn.execute(f"DELETE FROM PHANQUYEN WHERE ma_quyen IN ({','.join('?' * len(moi_sang_cu))})", list(moi_sang_cu))
    conn.execute(f"DELETE FROM QUYEN WHERE ma_quyen IN ({','.join('?' * len(moi_sang_cu))})", list(moi_sang_cu))
    conn.execute("PRAGMA user_version=2")
    conn.commit()
    upgrade(conn)
    sau = {(n, q) for n, q in conn.execute("SELECT ma_nhom, ma_quyen FROM PHANQUYEN")}
    assert sau == truoc and ("N2", "Q030304") not in sau
    assert not conn.execute("SELECT 1 FROM QUYEN WHERE ma_quyen IN ('Q0301','Q0404','Q0501')").fetchone()
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 3
