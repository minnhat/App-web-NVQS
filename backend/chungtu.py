"""Tiếp nhận văn bản đã xác nhận. Một lần gửi lưu nguyên tử cả nguồn và thành viên."""
import csv
import io
import re
import json
import uuid
import sqlite3
from datetime import date

from flask import Blueprint, abort, flash, g, redirect, request, send_file, url_for
from backend import core, nhapnguon, thongke
from backend.bieumau import FORMS, TRANSFERS
from backend.kiemsoat import chon_dot, get_db, has, log, page

bp = Blueprint("chungtu", __name__, url_prefix="/chung-tu")
META = dict(so_van_ban="Số văn bản hoặc số tiếp nhận", ngay_van_ban="Ngày văn bản",
            ngay_nhan="Ngày nhận", co_quan="Cơ quan hoặc người cung cấp",
            chuc_danh="Chức danh hoặc tư cách người ký", nguoi_ky="Họ tên người ký")
OPTIONS = {"Nội dung quyết định":["Tạm hoãn","Miễn","Không chấp thuận","Hủy quyết định trước"],"Phân loại theo kết luận":[str(n) for n in range(1,7)],"Loại biến động":["Bổ sung","Chuyển đi","Chuyển đến","Tạm vắng"],"Tình trạng sau rà soát":["Giữ nguyên","Đưa khỏi danh sách theo quyết định"],
           "Mẫu đơn": ["MB05", "MB06"], "Kết quả đã xác nhận": ["Đủ điều kiện", "Không đủ điều kiện"],
           "Tình trạng xác nhận": ["Đã giao nhận", "Tiếp tục phục vụ", "Gia hạn", "Xuất ngũ", "Trả về"]}


REQUIRED_FIELDS = {"0102":["Thời gian có mặt","Địa điểm"],"0201":["Thời gian có mặt","Địa điểm"],
                               "0203":["Thời gian có mặt","Địa điểm"],"0402":["Thời gian có mặt","Địa điểm"],
                               "0404":["Thời gian có mặt","Địa điểm","Căn cứ"],"0204":["Phân loại theo kết luận"],
                               "0202":["Kết luận sơ tuyển"],"0205":["Kết luận phúc tra"],"0302":["Đề nghị đã xác nhận"],
                               "0303":["Nội dung quyết định","Ngày hiệu lực"],"0304":["Nội dung xác nhận"],
                               "0305":["Nội dung biên bản"],"0301":["Kính gửi","Lý do hoặc nguyện vọng"]}
UI_OPTIONS = {
    "Giới tính": ["Nam", "Nữ"],
    "Nhóm máu ABO": ["A", "B", "AB", "O"],
    "Tình trạng hồ sơ": ["Đã tiếp nhận", "Cần bổ sung"],
    "Tình trạng tiếp nhận": ["Đã tiếp nhận", "Cần bổ sung"],
}
OPTIONS.update(UI_OPTIONS)
HISTORY_RESULT = {
    "0104": "Loại biến động",
    "0105": "Tình trạng sau rà soát",
    "0202": "Kết luận sơ tuyển",
    "0204": "Phân loại theo kết luận",
    "0205": "Kết luận phúc tra",
    "0301": "Tình trạng tiếp nhận",
    "0302": "Đề nghị đã xác nhận",
    "0303": "Nội dung quyết định",
    "0305": "Kết quả đã xác nhận",
    "0403": "Tình trạng xác nhận",
}
BATCH_CODES = {"0101", "0105", "0401"}
CITIZEN_FIELDS = {"Họ tên khai sinh": "ho_ten", "Giới tính": "gioi_tinh",
                  "Quê quán": "que_quan", "Quốc tịch": "quoc_tich",
                  "Trình độ văn hóa": "trinh_do_vh", "Nghề nghiệp": "nghe_nghiep"}
BIOGRAPHY_FIELDS = {
    "Dân tộc":"dan_toc", "Tôn giáo":"ton_giao", "Nơi ở hiện nay":"noi_o_hien_tai",
    "Thành phần gia đình":"thanh_phan_gd", "Ngành nghề đào tạo":"nganh_dao_tao",
    "Ngày vào Đảng":"ngay_vao_dang", "Ngày vào Đoàn":"ngay_vao_doan",
    "Khen thưởng":"khen_thuong", "Kỷ luật":"ky_luat", "Nơi làm việc hoặc học tập":"noi_lam_viec",
    "III. Quá trình học tập, rèn luyện và công tác":"qua_trinh_ban_than",
}
FILE_LABELS = {
    "0101": "Tệp kế hoạch đăng ký",
    "0102": "Bản quyết định gọi đăng ký",
    "0103": "Bản phiếu lý lịch đã ký",
    "0104": "Giấy xác nhận hoặc khai báo biến động",
    "0105": "Văn bản yêu cầu hoặc quyết định rà soát",
    "0201": "Bản quyết định gọi sơ tuyển",
    "0202": "Phiếu tự khai hoặc kết luận sơ tuyển đã ký",
    "0203": "Bản quyết định gọi khám",
    "0204": "Phiếu kết luận khám đã ký",
    "0205": "Phiếu phúc tra của đơn vị",
    "0301": "Đơn hoặc giấy tờ chứng minh",
    "0302": "Văn bản đề nghị của Hội đồng",
    "0303": "Quyết định của cấp tỉnh",
    "0304": "Văn bản xác nhận lý lịch",
    "0305": "Biên bản xét duyệt đã ký",
    "0401": "Bản danh sách phê duyệt",
    "0402": "Bản quyết định gọi nhập ngũ",
    "0403": "Biên bản hoặc văn bản xác nhận của đơn vị",
    "0404": "Bản lệnh bổ sung",
}


def read_roster(upload):
    """Đọc một cột mã hồ sơ, giữ nguyên thứ tự tệp."""
    try:
        lines = io.StringIO(upload.read().decode("utf-8-sig"), newline="")
        rows = csv.reader(lines, strict=True)
        if next(rows, []) != ["ma_cd"]:
            raise ValueError("CSV cần đúng một cột có tiêu đề ma_cd.")
        ids = []
        for row in rows:
            if not row or not any(v.strip() for v in row):
                continue
            if len(row) != 1 or not re.fullmatch(r"CD[0-9]+", row[0].strip()):
                raise ValueError(f"Mã hồ sơ không hợp lệ ở dòng {rows.line_num} của CSV.")
            ids.append(row[0].strip())
    except (UnicodeError, csv.Error) as exc:
        raise ValueError("Hãy lưu danh sách bằng định dạng CSV UTF-8.") from exc
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("CSV cần có danh sách mã hồ sơ và mỗi mã xuất hiện một lần.")
    return ids


def field_groups(code, fields):
    if code == "0103":
        family = fields.index("Cha: họ tên, năm sinh, nghề nghiệp, còn sống hoặc đã mất")
        review = fields.index("IV. Nhận xét và đề nghị của chính quyền cấp xã")
        return [
            ("Đăng ký và giấy chứng nhận MB04", fields[:7] + ["Dân tộc"], True),
            ("MB03 · Sơ yếu lý lịch", [f for f in fields[7:family] if f != "Dân tộc"], False),
            ("MB03 · Gia đình và quá trình bản thân", fields[family:review], False),
            ("MB03 · Nhận xét, xác nhận và kết luận", fields[review:], False),
        ]
    if code == "0204":
        return [
            ("Kết luận trên phiếu MB07", fields[-3:], True),
            ("Xét nghiệm cận lâm sàng", fields[:11], False),
            ("Khám lâm sàng", fields[11:-3], False),
        ]
    if code == "0202":
        return [
            ("Kết luận sơ tuyển", fields[-2:], True),
            ("Thông tin tự khai trên MB07", fields[:-2], False),
        ]
    return [("Thông tin tiếp nhận", fields, True)]


def receive(code):
    db = get_db()
    dot = chon_dot(db)
    if dot is None:
        flash("Chưa có đợt tuyển quân.", "loi")
        return redirect(url_for("trang_chu"))
    fields = FORMS[code][1].split("|")
    mode = request.values.get("mau", "MB05") if code == "0301" else None
    if code == "0301" and mode not in OPTIONS["Mẫu đơn"]:
        mode = "MB05"
    if request.method == "POST":
        try:
            db.execute("BEGIN IMMEDIATE")
            try:
                key = str(uuid.UUID(request.form.get("khoa_gui", "")))
            except ValueError:
                raise ValueError("Mở lại biểu mẫu để lấy mã giao dịch hợp lệ.") from None
            existing = db.execute("SELECT id FROM CHUNGTU WHERE khoa_gui=? AND ma_cn=? AND ma_nd=?",
                                  (key, code, g.user["ma_nd"])).fetchone()
            if existing:
                db.rollback()
                return redirect(url_for("chungtu.detail", ident=existing[0]))
            meta = {k: request.form.get(k, "").strip() for k in META}
            data = {k: request.form.get(k, "").strip() for k in fields}
            if code == "0401" and not data["Kỳ nghiệp vụ"]:
                data["Kỳ nghiệp vụ"] = str(dot["nam_tuyen_quan"])
            if not all(meta.values()) or (code not in ("0202", "0204") and not data[fields[0]]):
                raise ValueError("Thiếu thông tin nguồn hoặc nội dung chính.")
            if date.fromisoformat(meta["ngay_nhan"]) < date.fromisoformat(meta["ngay_van_ban"]):
                raise ValueError("Ngày nhận trước ngày văn bản.")
            for field in data.keys() & OPTIONS.keys():
                if field not in UI_OPTIONS and data[field] not in OPTIONS[field]:
                    raise ValueError("Giá trị chưa hợp lệ.")
            for field in REQUIRED_FIELDS.get(code,()):
                if not data[field]:
                    raise ValueError("Thiếu " + field)
            if code=="0301" and data["Mẫu đơn"]=="MB05" and not data["Tài liệu kèm theo"] and not request.files.get("tep"):
                raise ValueError("Đơn tạm hoãn thiếu giấy tờ kèm theo.")
            if code=="0303":
                date.fromisoformat(data["Ngày hiệu lực"])
            if code == "0403":
                date.fromisoformat(data["Ngày sự kiện"])
                if data.get("Dự kiến xuất ngũ theo văn bản"):
                    date.fromisoformat(data["Dự kiến xuất ngũ theo văn bản"])
            ids = request.form.getlist("ma_cd")
            roster = request.files.get("ds_csv") if code in BATCH_CODES else None
            file = request.files.get("tep")
            roster_is_original = code == "0401" and file and file.filename.lower().endswith(".csv")
            if roster_is_original and not roster:
                roster = file
            if roster:
                csv_ids = read_roster(roster)
                if ids and set(ids) != set(csv_ids):
                    raise ValueError("Danh sách đã chọn và danh sách trong CSV khác nhau.")
                ids = csv_ids
            order = request.form.get("thu_tu", "").strip()
            if code in ("0101","0401","0105") and order:
                ordered = re.split(r"[\s,;]+",order)
                if set(ordered)!=set(ids):
                    raise ValueError("Thứ tự phải chứa đúng các mã công dân đã chọn.")
                ids = ordered
            if not ids or len(ids) != len(set(ids)) or (code not in ("0101","0401","0105") and len(ids)!=1):
                raise ValueError("Kiểm tra danh sách công dân trên văn bản.")
            if roster_is_original:
                file.seek(0)
            if code == "0401" and not file and roster and request.form.get("csv_goc") == "1":
                file = roster
                file.seek(0)
            if code=="0401" and not file:
                raise ValueError("Cần đính kèm nguyên bản danh sách được phê duyệt.")
            prev = request.form.get("truoc_id") or None
            version = 1
            if prev:
                row = db.execute("SELECT phien_ban,noi_dung FROM CHUNGTU WHERE id=? AND ma_cn=? AND ma_dot=?", (prev,code,dot["ma_dot"])).fetchone()
                if not row:
                    raise ValueError("Sai phiên bản tham chiếu.")
                old_members = {r[0] for r in db.execute("SELECT ma_cd FROM CT_CHUNGTU WHERE id=?", (prev,))}
                if code != "0401" and old_members != set(ids):
                    raise ValueError("Phiên bản phải thuộc cùng hồ sơ.")
                if code == "0301" and json.loads(row["noi_dung"]).get("Mẫu đơn") != data["Mẫu đơn"]:
                    raise ValueError("Chọn phiên bản trước của cùng loại đơn.")
                version = row["phien_ban"] + 1
            if code == "0202":
                initial = nhapnguon.latest_self_reports(db, dot["ma_dot"]).get(ids[0], {})
                for label, value in initial.items():
                    if label in data and not data[label]:
                        data[label] = value
            if code == "0103":
                person = db.execute("SELECT * FROM CONGDAN WHERE ma_cd=?", (ids[0],)).fetchone()
                if not person:
                    raise ValueError("Mã công dân không tồn tại.")
                for field, column in CITIZEN_FIELDS.items():
                    data[field] = data[field] or person[column] or ""
                if data["Giới tính"] == "Nu":
                    data["Giới tính"] = "Nữ"
                bio = db.execute("SELECT * FROM LYLICH WHERE ma_cd=?", (ids[0],)).fetchone()
                if bio:
                    for field, column in BIOGRAPHY_FIELDS.items():
                        data[field] = data[field] or bio[column] or ""
            ident = db.execute("INSERT INTO CHUNGTU(ma_cn,so_van_ban,ngay_van_ban,ngay_nhan,co_quan,chuc_danh,nguoi_ky,ma_dot,phien_ban,truoc_id,khoa_gui,noi_dung,ten_tep,tep,ma_nd,tg_ghi) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (code,*meta.values(),dot["ma_dot"],version,prev,key,json.dumps(data,ensure_ascii=False),file.filename if file else None,file.read() if file else None,g.user["ma_nd"],core.now_str())).lastrowid
            for cid in ids:
                person = db.execute("SELECT c.ma_cd,c.ho_ten,c.ngay_sinh,c.so_cccd,c.que_quan,c.noi_thuong_tru,t.ten_thon,c.trinh_do_vh FROM CONGDAN c JOIN THON t USING(ma_thon) WHERE ma_cd=?", (cid,)).fetchone()
                if not person:
                    raise ValueError("Mã công dân không tồn tại.")
                if code=="0103":
                    for f in ("Số giấy chứng nhận","Nơi đăng ký","Ngày cấp","Cơ quan cấp","Người ký chứng nhận","Dân tộc"):
                        if not data[f]:
                            raise ValueError("Cần nhập " + f)
                    date.fromisoformat(data["Ngày cấp"])
                    if data["Ngày đăng ký"]:
                        date.fromisoformat(data["Ngày đăng ký"])
                    registered = db.execute("SELECT so_gcn FROM GIAYCHUNGNHAN WHERE ma_cd=?",(cid,)).fetchone()
                    if registered and not prev:
                        raise ValueError("Đã có chứng nhận cho công dân này.")
                    if registered and prev:
                        db.execute("UPDATE GIAYCHUNGNHAN SET so_gcn=?,ngay_dang_ky=?,noi_dang_ky=?,ngay_cap=?,nguoi_ky=?,ma_nd=?,ten_nd=? WHERE ma_cd=?",(data["Số giấy chứng nhận"],data["Ngày đăng ký"] or meta["ngay_van_ban"],data["Nơi đăng ký"],data["Ngày cấp"],data["Người ký chứng nhận"],g.user["ma_nd"],g.user["ten_nd"],cid))
                    if not registered:
                        db.execute("INSERT INTO GIAYCHUNGNHAN VALUES (?,?,?,?,?,?,?,?)",(data["Số giấy chứng nhận"],cid,data["Ngày đăng ký"] or meta["ngay_van_ban"],data["Nơi đăng ký"],data["Ngày cấp"],data["Người ký chứng nhận"],g.user["ma_nd"],g.user["ten_nd"]))
                        db.execute("UPDATE CONGDAN SET tinh_trang='DA_DK' WHERE ma_cd=? AND tinh_trang='TRONG_DIEN'",(cid,))
                if code=="0104" and data["Loại biến động"] in ("Bổ sung","Chuyển đi","Chuyển đến","Tạm vắng"):
                    kind={"Bổ sung":"BO_SUNG","Chuyển đi":"CHUYEN_DI","Chuyển đến":"CHUYEN_DEN","Tạm vắng":"TAM_VANG"}[data["Loại biến động"]]
                    db.execute("INSERT INTO BIENDONG(ma_cd,loai_bd,ngay_bd,noi_di_den,noi_dung,ma_nd,ten_nd) VALUES (?,?,?,?,?,?,?)",(cid,kind,meta["ngay_van_ban"],data["Nơi đi hoặc đến"],data["Nội dung thay đổi"],g.user["ma_nd"],g.user["ten_nd"]))
                    if kind in ("BO_SUNG","CHUYEN_DEN") and data["Nơi đi hoặc đến"]:
                        db.execute("UPDATE CONGDAN SET noi_thuong_tru=? WHERE ma_cd=?",(data["Nơi đi hoặc đến"],cid))
                if code=="0303" and data["Nội dung quyết định"] in ("Tạm hoãn","Miễn") and data["Ngày hiệu lực"]<=core.today().isoformat():
                    db.execute("UPDATE CONGDAN SET tinh_trang=? WHERE ma_cd=?",("TAM_HOAN" if data["Nội dung quyết định"]=="Tạm hoãn" else "MIEN",cid))
                if code=="0105" and data["Tình trạng sau rà soát"].startswith("Đưa"):
                    if not data["Quyết định liên quan"]:
                        raise ValueError("Thiếu quyết định đưa khỏi danh sách.")
                    db.execute("UPDATE CONGDAN SET tinh_trang='RA_KHOI_DS' WHERE ma_cd=?",(cid,))
                db.execute("INSERT INTO CT_CHUNGTU VALUES (?,?,?)",(ident,cid,json.dumps(dict(person),ensure_ascii=False)))
            if code=="0204":
                log("Duyệt","PHIEUSUCKHOE",{"ma_dot":dot["ma_dot"],"id":ident})
            log("Thêm","CHUNGTU",{"id":ident,"ma_dot":dot["ma_dot"]})
            db.commit()
            return redirect(url_for("chungtu.detail",ident=ident))
        except (ValueError,sqlite3.IntegrityError) as exc:
            db.rollback()
            flash("Chưa lưu chứng từ. " + str(exc),"loi")
    legacy = []
    if code in ("0102", "0201", "0203"):
        kind = {"0102":"DANG_KY", "0201":"SO_TUYEN", "0203":"KHAM_SK"}[code]
        legacy = [(r[0], r[1], r[2], url_for("printing.mb02", so_giay=r[0])) for r in db.execute(
            "SELECT so_giay,c.ho_ten,ngay_ky FROM GIAYTRIEUTAP JOIN CONGDAN c USING(ma_cd) "
            "WHERE loai_giay=? AND (ma_dot=? OR ma_dot IS NULL) ORDER BY ngay_ky DESC,so_giay",
            (kind, dot["ma_dot"]),
        )]
    elif code in ("0402", "0404"):
        legacy = [(r[0], r[1], r[2], url_for("printing.mb09", so_lenh=r[0])) for r in db.execute(
            "SELECT so_lenh,c.ho_ten,ngay_ky FROM LENHGOI JOIN CONGDAN c USING(ma_cd) "
            "WHERE ma_dot=? ORDER BY ngay_ky DESC,so_lenh", (dot["ma_dot"],),
        )]
    elif code == "0103":
        legacy = [(r[0], r[1], r[2], url_for("printing.mb04", ma_cd=r[3])) for r in db.execute(
            "SELECT g.so_gcn,c.ho_ten,g.ngay_cap,c.ma_cd FROM GIAYCHUNGNHAN g JOIN CONGDAN c USING(ma_cd) "
            "ORDER BY g.ngay_cap DESC,g.so_gcn",
        )]
    elif code == "0301":
        table = {"MB05": "DONTAMHOAN", "MB06": "DONTINHNGUYEN"}[mode]
        for r in db.execute(f"SELECT ma_cd,ma_don,ngay_don,c.ho_ten FROM {table} JOIN CONGDAN c USING(ma_cd) "
                            "WHERE ma_dot=? ORDER BY ngay_don DESC,ma_don", (dot["ma_dot"],)):
            legacy.append((f"{mode} · {r['ma_don']}", r["ho_ten"], r["ngay_don"],
                           url_for("ho_so_chi_tiet", ma_cd=r["ma_cd"])))
    selected_people = request.form.getlist("ma_cd") if request.method == "POST" else [request.args.get("ma_cd")]
    ui_fields = fields
    if mode:
        omitted = {"Mẫu đơn", "Sức khỏe hiện tại", "Hoàn cảnh gia đình"} if mode == "MB05" else {"Mẫu đơn", "Tài liệu kèm theo"}
        ui_fields = [field for field in fields if field not in omitted]
    required = set(REQUIRED_FIELDS.get(code, ()))
    if code not in ("0202", "0204"):
        required.add(fields[0])
    if code == "0401":
        required.discard("Kỳ nghiệp vụ")
        ui_fields = [field for field in ui_fields if field != "Kỳ nghiệp vụ"]
    if code == "0103":
        required.update({"Số giấy chứng nhận","Nơi đăng ký","Ngày cấp","Cơ quan cấp","Người ký chứng nhận","Dân tộc"})
    history_result = HISTORY_RESULT.get(code, "")
    history_sql = (
        "SELECT v.id,v.so_van_ban,v.ngay_nhan,v.phien_ban,v.co_quan,"
        "json_extract(v.noi_dung, ?) AS ket_qua,"
        "(SELECT group_concat(c.ho_ten, ', ') FROM CT_CHUNGTU ct JOIN CONGDAN c USING(ma_cd) "
        "WHERE ct.id=v.id) AS ho_ten "
        "FROM CHUNGTU v WHERE v.ma_cn=? AND v.ma_dot=?"
    )
    history_params = [f'$."{history_result}"', code, dot["ma_dot"]]
    if mode:
        history_sql += " AND json_extract(v.noi_dung, '$.Mẫu đơn')=?"
        history_params.append(mode)
    rows = db.execute(history_sql + " ORDER BY v.id DESC", history_params).fetchall()
    people = [dict(p) for p in db.execute(
        ("SELECT ma_cd,ho_ten,gioi_tinh,que_quan,quoc_tich,trinh_do_vh,nghe_nghiep "
         if code == "0103" else "SELECT ma_cd,ho_ten ") + "FROM CONGDAN ORDER BY ho_ten,ma_cd")]
    prefill_fields = {}
    if code == "0202":
        reports = nhapnguon.latest_self_reports(db, dot["ma_dot"])
        prefill_fields = set(nhapnguon.SELF_REPORT.values()) & set(fields)
        for person in people:
            person["fill"] = reports.get(person["ma_cd"], {})
    if code == "0103":
        prefill_fields = CITIZEN_FIELDS.keys() | BIOGRAPHY_FIELDS.keys()
        biographies = {row["ma_cd"]: row for row in db.execute("SELECT * FROM LYLICH")}
        for person in people:
            person["fill"] = {field: person[column] or "" for field, column in CITIZEN_FIELDS.items()}
            if person["fill"]["Giới tính"] == "Nu":
                person["fill"]["Giới tính"] = "Nữ"
            bio = biographies.get(person["ma_cd"])
            if bio:
                person["fill"].update({field: bio[column] or "" for field, column in BIOGRAPHY_FIELDS.items()})
    source_stats = None
    registered_people = []
    dates = thongke.period() if code in ("0101", "0401") else None
    if code == "0101":
        total_lists = db.execute(
            "SELECT count(*) FROM CHUNGTU v WHERE v.ma_cn='0101' AND v.ma_dot=? "
            "AND NOT EXISTS (SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id)", (dot["ma_dot"],)
        ).fetchone()[0]
        uploaded = db.execute(
            "SELECT count(DISTINCT c.ma_cd) FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) "
            "WHERE v.ma_cn=? AND v.ma_dot=?", (nhapnguon.SOURCE_CODE, dot["ma_dot"])
        ).fetchone()[0]
        registered_people = db.execute(
            "SELECT c.ma_cd,c.ho_ten,c.so_cccd,c.ngay_sinh,c.que_quan,c.noi_thuong_tru,g.ngay_dang_ky "
            "FROM GIAYCHUNGNHAN g JOIN CONGDAN c USING(ma_cd) "
            "WHERE g.ngay_dang_ky BETWEEN ? AND ? ORDER BY g.ngay_dang_ky,c.ho_ten,c.ma_cd",
            (dates["start"], dates["end"]),
        ).fetchall()
        source_stats = [("Đã đăng ký trong năm", len(registered_people)),
                        ("Công dân đã nhập Excel trong đợt", uploaded), ("Danh sách đã lập trong đợt", total_lists)]
    approved_stats = thongke.approvals(db, dates, dot["ma_dot"]) if dates else None
    return page("chungtu.html",thon=db.execute("SELECT * FROM THON ORDER BY ma_thon").fetchall() if code=="0101" else [],title=FORMS[code][0],transfer=TRANSFERS[code],legacy=legacy,meta=META,groups=field_groups(code, ui_fields), options=OPTIONS, code=code,
                batch=code in BATCH_CODES, required=required, mode=mode, file_label=FILE_LABELS[code],
                approved_stats=approved_stats, source_stats=source_stats, registered_people=registered_people, period=dates,
                history_result=history_result,
                autofill=prefill_fields, selected_people=selected_people,
                people=people, rows=rows,
                dots=db.execute("SELECT * FROM DOTTUYENQUAN ORDER BY nam_tuyen_quan DESC").fetchall(),d=dot,key=uuid.uuid4())


@bp.route("/<int:ident>")
@bp.route("/<int:ident>/tep",endpoint="file")
def detail(ident):
    db = get_db()
    row = db.execute("SELECT ma_cn FROM CHUNGTU WHERE id=?",(ident,)).fetchone()
    if not row:
        abort(404)
    code = row[0]
    if code == nhapnguon.SOURCE_CODE:
        abort(404)
    if not has(code[:2]+"."+code[2:]):
        abort(403)
    row = db.execute(
        "SELECT v.*,n.ten_nd AS nguoi_nhap FROM CHUNGTU v JOIN NGUOIDUNG n USING(ma_nd) WHERE v.id=?",
        (ident,),
    ).fetchone()
    if request.endpoint=="chungtu.file":
        if row["tep"] is None:
            abort(404)
        return send_file(io.BytesIO(row["tep"]),as_attachment=True,download_name=row["ten_tep"],mimetype="application/octet-stream")
    people = [json.loads(r[0]) for r in db.execute("SELECT ban_chup FROM CT_CHUNGTU WHERE id=? ORDER BY rowid",(ident,))]
    data = json.loads(row["noi_dung"])
    if code in ("0402","0404","0102","0201","0203"):
        p = people[0]
        src = dict(**p,so_giay=row["so_van_ban"],so_lenh=row["so_van_ban"],so_lenh_thay=data.get("Số lệnh liên quan"),nam_tuyen_quan=get_db().execute("SELECT nam_tuyen_quan FROM DOTTUYENQUAN WHERE ma_dot=?",(row["ma_dot"],)).fetchone()[0],
                   dia_diem=data["Địa điểm"],nguoi_ky=row["nguoi_ky"],noi_lam_viec=data.get("Nơi làm việc"))
        order = code.startswith("04")
        from backend.printing import MUC_DICH, _in

        label = {"0102": "DANG_KY", "0201": "SO_TUYEN", "0203": "KHAM_SK"}.get(code)
        return _in(
            "in/mb09.html" if order else "in/mb02.html", "CHUNGTU",
            {"id": ident, "ma_cd": p["ma_cd"], "mau": "MB09" if order else "MB02"},
            source=row, fields=data, lg=src, gt=src,
            ngay_ky=core.parse_date(row["ngay_van_ban"]),
            tg=core.parse_datetime(data["Thời gian có mặt"]),
            cha=data.get("Họ tên cha"), me=data.get("Họ tên mẹ"),
            giay_to=data.get("Giấy tờ mang theo", "").splitlines(),
            muc_dich=MUC_DICH.get(label),
        )
    return page("chungtu_detail.html", row=row, people=people,
                title={"MB05": "Đơn xin tạm hoãn gọi nhập ngũ",
                       "MB06": "Đơn tình nguyện nhập ngũ"}.get(data.get("Mẫu đơn"), FORMS[code][0]),
                data=data)
