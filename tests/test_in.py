"""Giai đoạn 10: trang in MB02 (Hình 1.2), MB04 (Hình 1.7), MB09 (Hình 1.13) – KS02 quyền, KS04 nhật ký."""
import io

import pytest
from conftest import post
from test_chungtu import payload, save


def _mot(conn, sql, args=()):
    return conn.execute(sql, args).fetchone()[0]


@pytest.fixture
def so(conn):
    return {
        "dk": _mot(conn, "SELECT so_giay FROM GIAYTRIEUTAP WHERE loai_giay='DANG_KY' LIMIT 1"),
        "kh": _mot(conn, "SELECT so_giay FROM GIAYTRIEUTAP WHERE loai_giay='KHAM_SK' LIMIT 1"),
        "gcn": _mot(conn, "SELECT ma_cd FROM GIAYCHUNGNHAN n WHERE EXISTS (SELECT 1 FROM LYLICH l "
                          "WHERE l.ma_cd=n.ma_cd) LIMIT 1"),
        "lenh": _mot(conn, "SELECT so_lenh FROM LENHGOI WHERE ma_dot='DOT2026' AND kq_giao_nhan='DA_GIAO' LIMIT 1"),
    }


def _urls(so):
    return [f"/in/mb02/{so['dk']}", f"/in/mb02/{so['kh']}", f"/in/mb04/{so['gcn']}", f"/in/mb09/{so['lenh']}"]


@pytest.mark.parametrize("nhom", ["N2", "N3", "N4"])
def test_ks02_nhom_khong_lap_van_ban_khong_duoc_in(as_user, so, nhom):
    c = as_user(nhom)
    assert [c.get(u).status_code for u in _urls(so)] == [403] * 4


def test_ks02_chua_dang_nhap_chuyen_dang_nhap(client, so):
    r = client.get(_urls(so)[0])
    assert r.status_code == 302 and "/dang-nhap" in r.headers["Location"]


def test_mb02_giay_trieu_tap(as_user, conn, so):
    html = as_user("N1").get(f"/in/mb02/{so['dk']}").get_data(as_text=True)
    g = conn.execute("SELECT g.*, c.ho_ten FROM GIAYTRIEUTAP g JOIN CONGDAN c ON c.ma_cd=g.ma_cd WHERE so_giay=?",
                     (so["dk"],)).fetchone()
    assert "Sửa giấy triệu tập" in html and "Đăng ký nghĩa vụ quân sự lần đầu" in html
    assert g["ho_ten"] in html and g["dia_diem"] in html
    assert 'class="print-page no-print"' in html and "data-print" not in html
    html = as_user("N1").get(f"/in/mb02/{so['kh']}").get_data(as_text=True)
    assert "Khám sức khỏe nghĩa vụ quân sự" in html


def test_mb02_legacy_preview_then_attach_and_correct_source(as_user, conn, so):
    number = so["kh"]
    legacy = conn.execute("SELECT * FROM GIAYTRIEUTAP WHERE so_giay=?", (number,)).fetchone()
    url = f"/in/mb02/{number}"
    draft = url + "?xem=1"
    dot = legacy["ma_dot"]
    form = f"/suc-khoe/0203?dot={dot}&giay_goc={number}"
    assert as_user("N3").get(form).status_code == 403
    client = as_user("N1")
    assert "Sửa giấy triệu tập" in client.get(url).get_data(as_text=True)
    html = client.get(draft).get_data(as_text=True)
    assert 'class="print-page no-print"' in html and "Chưa đối chiếu văn bản nguồn" in html
    assert "data-print" not in html and legacy["dia_diem"] in html
    html = client.get(form).get_data(as_text=True)
    assert 'name="giay_goc" value="' + number + '"' in html and legacy["dia_diem"] in html
    data = {**payload("0203", legacy["ma_cd"]), "dot": dot, "giay_goc": number, "so_van_ban": number,
            "Căn cứ": "Căn cứ trên văn bản gốc", "Địa điểm": "Địa điểm đã xác nhận",
            "Thời gian có mặt": "2026-12-20T07:30", "co_quan": "Ủy ban nhân dân xã kiểm thử",
            "chuc_danh": "Chủ tịch", "nguoi_ky": "Người ký kiểm thử"}
    assert "Cần đính kèm văn bản nguồn" in post(client, form, data).get_data(as_text=True)
    result = post(client, form, {**data, "tep": (io.BytesIO(b"source"), "van-ban.pdf")}, follow=False)
    assert result.status_code == 302 and "/chung-tu/" in result.location
    assert client.get(url).location == result.location
    html = client.get(result.location).get_data(as_text=True)
    assert "data-print" in html and "Sửa thông tin trước khi in" in html
    assert "Địa điểm đã xác nhận" in html and data["nguoi_ky"] in html
    updated = post(client, f"/suc-khoe/0203?dot={dot}", {
        **data, "giay_goc": "", "khoa_gui": payload("0203", legacy["ma_cd"])["khoa_gui"],
        "truoc_id": result.location.split("/")[-1], "Địa điểm": "Địa điểm đính chính",
    }, follow=False)
    assert updated.status_code == 302 and client.get(url).location == updated.location
    assert "Địa điểm đính chính" in client.get(updated.location).get_data(as_text=True)
    assert client.get(updated.location + "/tep").data == b"source"
    assert conn.execute("SELECT dia_diem FROM GIAYTRIEUTAP WHERE so_giay=?", (number,)).fetchone()[0] == legacy["dia_diem"]


def test_mb04_giay_chung_nhan_ca_cha_me(as_user, conn, so):
    html = as_user("N1").get(f"/in/mb04/{so['gcn']}").get_data(as_text=True)
    n = conn.execute("SELECT n.*, c.ho_ten, c.so_cccd FROM GIAYCHUNGNHAN n JOIN CONGDAN c ON c.ma_cd=n.ma_cd "
                     "WHERE n.ma_cd=?", (so["gcn"],)).fetchone()
    assert "GIẤY CHỨNG NHẬN<br>ĐĂNG KÝ NGHĨA VỤ QUÂN SỰ" in html and "Biểu số: 04/GNN-2025" in html
    assert n["ho_ten"] in html and n["so_cccd"] in html and f"{n['so_gcn'].strip()}/CN-ĐK" in html
    assert "NHỮNG ĐIỀU CẦN LƯU Ý" in html and "the-gcn" in html


def test_mb04_edits_registration_and_returns_directly_to_print(as_user):
    client = as_user("N1")
    cid = "CD0138"
    old = save(client, "0103", cid, **{"Giấy căn cước xuất trình": "Thẻ căn cước"})
    paper = f"/in/mb04/{cid}"
    html = client.get(paper).get_data(as_text=True)
    assert "Sửa trước khi in" in html and "data-print" in html
    correct = f"/nguon/0103?dot=DOT2027&sua={old.split('/')[-1]}&in_gcn=1"
    values = {**payload("0103", cid), "truoc_id": old.split("/")[-1], "Số giấy chứng nhận": "CN-KIEM-TRA",
              "Giấy căn cước xuất trình": "Thẻ căn cước"}
    result = post(client, correct, values, follow=False)
    assert result.status_code == 302 and result.location == paper
    assert "CN-KIEM-TRA" in client.get(paper).get_data(as_text=True)


def test_signed_documents_link_to_next_work_with_the_same_citizen_and_round(as_user):
    client = as_user("N1")
    cid = "CD0138"
    summons = save(client, "0102", cid)
    summons_html = client.get(summons).get_data(as_text=True)
    assert f'href="/nguon/0103?dot=DOT2027&amp;ma_cd={cid}">Đăng ký lần đầu</a>' in summons_html
    save(client, "0401", cid)
    order = save(client, "0402", cid, so_van_ban="LENH-KIEM-TRA")
    next_step = f"/goi-nhap-ngu/0403?dot=DOT2027&ma_cd={cid}&so_lenh=LENH-KIEM-TRA"
    assert next_step.replace("&", "&amp;") in client.get(order).get_data(as_text=True)
    handover = client.get(next_step).get_data(as_text=True)
    assert 'value="LENH-KIEM-TRA"' in handover and f'value="{cid}" selected' in handover


def test_mb09_lenh_goi_nhap_ngu(as_user, conn, so):
    html = as_user("N1").get(f"/in/mb09/{so['lenh']}").get_data(as_text=True)
    cha = _mot(conn, "SELECT ct.ho_ten_tn FROM CT_LYLICH ct JOIN LYLICH l ON l.ma_ll=ct.ma_ll JOIN LENHGOI g "
                     "ON g.ma_cd=l.ma_cd WHERE g.so_lenh=? AND ct.quan_he='Cha'", (so["lenh"],))
    assert "LỆNH GỌI NHẬP NGŨ" in html and "data-print" not in html
    assert f"Là con Ông: {cha}" in html and "Có mặt tại:" in html


def test_ks04_in_ghi_nhat_ky(as_user, conn, so):
    c = as_user("N1")
    for u in _urls(so):
        c.get(u)
    log = [r[0] for r in conn.execute("SELECT noidung FROM NHATKY_HOATDONG WHERE hanhdong='Xuất báo cáo' "
                                      "ORDER BY ma_hoatdong")]
    assert len(log) == 1 and '"MB04"' in log[0]


@pytest.mark.parametrize("url", ["/in/mb02/KHONGCO", "/in/mb04/CD9999", "/in/mb09/KHONGCO"])
def test_in_van_ban_khong_ton_tai_404(as_user, conn, url):
    assert as_user("N1").get(url).status_code == 404
    assert _mot(conn, "SELECT COUNT(*) FROM NHATKY_HOATDONG WHERE hanhdong='Xuất báo cáo'") == 0


def test_lien_ket_in_tren_trang_chuc_nang(as_user, so):
    c = as_user("N1")
    assert "/in/mb09/" in c.get("/goi-nhap-ngu/0402?dot=DOT2026").get_data(as_text=True)
    assert "/in/mb02/" in c.get("/nguon/0102").get_data(as_text=True)


def test_mb09_quan_he_nhap_tu_do_van_tim_cha_me(as_user, conn, so):
    ma_ll = _mot(conn, "SELECT l.ma_ll FROM LYLICH l JOIN LENHGOI g ON g.ma_cd=l.ma_cd WHERE g.so_lenh=?", (so["lenh"],))
    conn.execute("UPDATE CT_LYLICH SET quan_he='Cha đẻ' WHERE ma_ll=? AND quan_he='Cha'", (ma_ll,))
    conn.execute("UPDATE CT_LYLICH SET quan_he='MẸ ĐẺ' WHERE ma_ll=? AND quan_he='Mẹ'", (ma_ll,))
    conn.commit()
    html = as_user("N1").get(f"/in/mb09/{so['lenh']}").get_data(as_text=True)
    assert "Là con Ông: ……" not in html and "Và Bà: ……" not in html


def test_ks10_mb09_lenh_tra_ve_khong_in(as_user, conn):
    so = conn.execute("SELECT min(so_lenh) FROM LENHGOI WHERE kq_giao_nhan='TRA_VE'").fetchone()[0]
    if not so:
        so = _mot(conn,"SELECT so_lenh FROM LENHGOI LIMIT 1")
        conn.execute("UPDATE LENHGOI SET kq_giao_nhan='TRA_VE' WHERE so_lenh=?",(so,))
        conn.commit()
    assert as_user("N1").get("/in/mb09/"+so).status_code == 409


def test_ks02_mb02_bao_dung_chuc_nang_theo_loai_giay(as_user, so):
    html = as_user("N3").get(f"/in/mb02/{so['kh']}").get_data(as_text=True)
    assert "Lập giấy triệu tập khám sức khỏe" in html
    assert "02.03 Lập" not in html


def test_export_allowlist_after_source_receipt(as_user):
    from test_chungtu import save

    c = as_user("N1")
    save(c, "0401", "CD0138")
    for code, official in (("0101", None), ("0102", "MB02"), ("0103", None),
                           ("0301", None), ("0402", "MB09"), ("0403", None)):
        url = save(c, code, "CD0138")
        html = c.get(url).get_data(as_text=True)
        assert ("data-print" in html) == bool(official)
        if official:
            assert f'data-mau="{official}"' in html
            assert f">In {official}<" not in html
            assert "Văn bản đã tiếp nhận" in html and "Người tiếp nhận" in html
    yte = as_user("N3")
    url = save(yte, "0204", "CD0137")   # CD0138 đã có phiếu khám chốt khi vào danh sách phê duyệt (KS06)
    assert "data-print" not in yte.get(url).get_data(as_text=True)


def test_counts_on_pages_from_screenshot(as_user):
    c = as_user("N1")
    assert 'data-metric="1">6</dd>' in c.get("/nguon/0101?nam=2025").get_data(as_text=True)
    html = c.get("/ho-so/CD0106").get_data(as_text=True)
    assert "Đơn đã nhận" in html and "Bản ghi sức khỏe" in html
    assert "dossier-section" in html and "data-metric" in html
