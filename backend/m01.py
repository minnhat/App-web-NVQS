"""M01 – Quản lý hồ sơ công dân (bước 1, tiếp nhận đơn): 01.01.01 – 01.01.05; 01.03.01. KS03, KS04, KS09, KS11."""
from __future__ import annotations
import io
import json
import sqlite3
from datetime import date

from flask import Blueprint, abort, flash, redirect, request, send_file, url_for
from backend.bieumau import BAN_THAN_DETAILS, BAN_THAN_GUIDE
from backend.chungtu import edit_url, receive
import core
from backend import hoso, lylich, nhapnguon
from backend.kiemsoat import chon_dot, form_str, get_db, has, log, need, page, thay_doi
bp = Blueprint("m01", __name__, url_prefix="/nguon")


@bp.route("/don-tinh-nguyen", methods=["GET", "POST"])
@need("01.03.01")
def don_tinh_nguyen():
    """01.03.01 Lưu đơn tình nguyện (MB06): lưu riêng trong hồ sơ công dân, không thay thủ tục đăng ký (Bảng 2.7)."""
    return receive("0301", mau="MB06")


@bp.route("/0101", methods=["GET", "POST"])
@need("01.01.01")
def f0101():
    if request.method == "POST" and "so_cccd" in request.form:
        _them_cong_dan(get_db())
        return redirect(url_for("m01.f0101"))
    return receive("0101")


def _them_cong_dan(db):
    db.execute("BEGIN IMMEDIATE")
    data = {k: form_str(k) for k in ("ho_ten", "ngay_sinh", "so_cccd", "ma_thon", "noi_thuong_tru",
                                     "trinh_do_vh", "nghe_nghiep", "que_quan", "ma_th")}
    loi = core.check_cd(db, data)
    if not loi and not db.execute("SELECT 1 FROM THON WHERE ma_thon=?", (data["ma_thon"],)).fetchone():
        loi.append("KS03: Thôn không có trong danh mục.")
    th = None
    if data["ma_th"]:
        th = db.execute("SELECT * FROM TRUONGHOP WHERE ma_th=? AND loai_th IN ('KHONG_DK','MIEN_DK')",
                        (data["ma_th"],)).fetchone()
        if th is None:
            loi.append("Trường hợp không được đăng ký/miễn đăng ký không hợp lệ.")
    if form_str("gioi_tinh","Nam") not in ("Nam","Nữ"):
        loi.append("Giới tính không hợp lệ.")
    if loi:
        db.rollback()
        for e in loi:
            flash(e, "loi")
        return
    tinh_trang = form_str("tinh_trang", "TRONG_DIEN")
    if tinh_trang not in ("TRONG_DIEN","DA_DK","MIEN","RA_KHOI_DS"):
        db.rollback()
        flash("Tình trạng hồ sơ không hợp lệ.", "loi")
        return
    ma = core.next_id(db, "CONGDAN", "ma_cd", "CD", 4)
    db.execute("INSERT INTO CONGDAN (ma_cd, so_cccd, ho_ten, ngay_sinh, gioi_tinh, quoc_tich, que_quan, "
               "noi_thuong_tru, nghe_nghiep, trinh_do_vh, ma_thon, tinh_trang) "
               "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
               (ma, data["so_cccd"], data["ho_ten"], data["ngay_sinh"], ("Nu" if form_str("gioi_tinh", "Nam") == "Nữ" else "Nam"), form_str("quoc_tich","Việt Nam"),data["que_quan"] or None,
                data["noi_thuong_tru"], data["nghe_nghiep"] or None, data["trinh_do_vh"] or None,
                data["ma_thon"], tinh_trang))
    log("Thêm", "CONGDAN", {"ma_cd": ma, "sau": {"ho_ten": data["ho_ten"], "tinh_trang": tinh_trang,
                                                "ma_th": data["ma_th"] or None,
                                                "can_cu": th["can_cu"] if th else None}})
    db.commit()
    flash(f"Đã lưu hồ sơ công dân {ma}.", "ok")


@bp.route("/0102", methods=["GET", "POST"])
@need("01.01.02")
def f0102():
    return receive("0102")


@bp.route("/0103", methods=["GET", "POST"])
@need("01.01.03")
def f0103():
    return receive("0103")


BIOGRAPHY_LENGTHS = {
    "ngay_khai": 10, "dan_toc": 30, "ton_giao": 30, "noi_o_hien_tai": 150, "thanh_phan_gd": 50,
    "nganh_dao_tao": 100, "ngay_vao_dang": 10, "ngay_vao_doan": 10, "khen_thuong": 200,
    "ky_luat": 200, "noi_lam_viec": 150, "qua_trinh_ban_than": 1000,
}


@bp.route("/ly-lich/<ma_cd>", methods=["GET", "POST"])
@need("01.01.03")
def sua_ly_lich(ma_cd):
    db = get_db()
    person = db.execute("SELECT ma_cd,ho_ten FROM CONGDAN WHERE ma_cd=?", (ma_cd,)).fetchone()
    if not person:
        abort(404)
    if request.method == "POST":
        db.execute("BEGIN IMMEDIATE")
    bio = db.execute("SELECT * FROM LYLICH WHERE ma_cd=?", (ma_cd,)).fetchone()
    registration = db.execute(
        "SELECT v.id,v.ma_dot FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) WHERE v.ma_cn='0103' AND c.ma_cd=? "
        "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) ORDER BY v.id DESC LIMIT 1",
        (ma_cd,),
    ).fetchone()
    number = request.values.get("than_nhan", type=int)
    add_relative = request.values.get("them_than_nhan") == "1"
    if registration and number is None and not add_relative:
        if request.method == "POST":
            db.rollback()
        return redirect(edit_url("0103", registration["id"], registration["ma_dot"]))

    fields = {name: (hoso.BIOGRAPHY[name], size) for name, size in BIOGRAPHY_LENGTHS.items()}
    data = dict(bio) if bio else {}
    relatives = lylich.relatives_for(db, bio["ma_ll"]) if bio else []
    relative = next((row for row in relatives if row["stt"] == number), None) if number is not None else None
    if (number is not None and relative is None) or (add_relative and (not bio or relative)):
        abort(404)
    relative_mode = relative is not None or add_relative
    if relative_mode:
        fields = lylich.RELATIVE_FIELDS
        data = dict(relative) if relative is not None else {}
    new = not bio or add_relative
    if request.method == "POST":
        data = {name: form_str(name) or None for name in fields}
        try:
            for name, (label, limit) in fields.items():
                if data[name] and len(data[name]) > limit:
                    raise ValueError(f"{label} có tối đa {limit} ký tự.")
                if name.startswith("ngay_") and data[name]:
                    day = date.fromisoformat(data[name])
                    if day > core.today():
                        raise ValueError(f"{label} phải từ hôm nay trở về trước.")
                    data[name] = day.isoformat()
            if relative_mode:
                lylich.save_relatives(db, bio["ma_ll"], [{**data, "stt": number}])
            else:
                if not data["dan_toc"] or not data["ngay_khai"]:
                    raise ValueError("Cần nhập dân tộc và ngày khai lý lịch.")
                if bio:
                    assignments = ",".join(f"{name}=?" for name in fields)
                    db.execute(f"UPDATE LYLICH SET {assignments} WHERE ma_cd=?", (*data.values(), ma_cd))
                else:
                    nhapnguon.add_biography(db, ma_cd, {**data, **{
                        f"{prefix}_{column}": None for prefix, _ in nhapnguon.FAMILY for column in nhapnguon.RELATIVES
                    }})
                if request.form.get("than_nhan_batch"):
                    relatives = lylich.submitted_relatives(request.form)
                    ma_ll = db.execute("SELECT ma_ll FROM LYLICH WHERE ma_cd=?", (ma_cd,)).fetchone()[0]
                    lylich.save_relatives(db, ma_ll, relatives)
                    if relatives:
                        log("Sửa", "CT_LYLICH", {"ma_cd": ma_cd})
            truoc = (dict(relative) if relative is not None else None) if relative_mode else (dict(bio) if bio else None)
            log("Thêm" if new else "Sửa", "CT_LYLICH" if relative_mode else "LYLICH",
                {"ma_cd": ma_cd, "thay_doi": thay_doi(truoc, data)})
            db.commit()
            flash("Đã lưu thông tin lý lịch.", "ok")
            return redirect(url_for("ho_so_chi_tiet", ma_cd=ma_cd, _anchor="ly-lich"))
        except (ValueError, sqlite3.IntegrityError) as exc:
            db.rollback()
            flash(str(exc), "loi")
    return page("m01/sua_ly_lich.html", person=person, data=data, fields=fields, number=number, new=new,
                relative_mode=relative_mode, add_relative=add_relative, relative_rows=relatives,
                relative_fields=lylich.RELATIVE_FIELDS, personal_guide=BAN_THAN_GUIDE,
                personal_details=BAN_THAN_DETAILS)


@bp.route("/cong-dan/them", defaults={"ma_cd": None}, methods=["GET", "POST"])
@bp.route("/cong-dan/<ma_cd>/sua", methods=["GET", "POST"])
@need("01.01.01")
def sua_cong_dan(ma_cd):
    db = get_db()
    origin = request.values.get("ve", "")
    from_registration = origin == "dang_ky" and has("01.01.03")
    dot = chon_dot(db) if request.values.get("dot") and request.values.get("dot") != "all" else None
    if from_registration and not dot:
        dot = core.dot_hien_tai(db)
    dot_code = dot["ma_dot"] if dot else None
    person = db.execute("SELECT * FROM CONGDAN WHERE ma_cd=?", (ma_cd,)).fetchone() if ma_cd else None
    if ma_cd and person is None:
        abort(404)
    fields = {"ho_ten": ("Họ và tên", 60), "ngay_sinh": ("Ngày sinh", 10),
              "so_cccd": ("Số CCCD", 12), "quoc_tich": ("Quốc tịch", 30),
              "que_quan": ("Quê quán", 150), "noi_thuong_tru": ("Nơi thường trú", 150),
              "ngay_cap": ("Ngày cấp căn cước", 10), "noi_cap": ("Nơi cấp căn cước", 100),
              "trinh_do_vh": ("Trình độ văn hóa", 30), "nghe_nghiep": ("Nghề nghiệp", 60)}
    required = ("ho_ten", "ngay_sinh", "so_cccd", "noi_thuong_tru", "quoc_tich")
    villages = db.execute("SELECT * FROM THON ORDER BY ten_thon").fetchall()
    data = dict(person) if person else {"quoc_tich": "Việt Nam", "gioi_tinh": "Nam"}
    if request.method == "POST":
        db.execute("BEGIN IMMEDIATE")
        data = {name: form_str(name) or None for name in (*fields, "ma_thon", "gioi_tinh")}
        errors = core.check_cd(db, data, ma_cd)
        if not data["quoc_tich"] or data["gioi_tinh"] not in ("Nam", "Nu"):
            errors.append("Cần nhập quốc tịch và chọn giới tính theo hồ sơ.")
        if not db.execute("SELECT 1 FROM THON WHERE ma_thon=?", (data["ma_thon"],)).fetchone():
            errors.append("Thôn, tổ dân phố không có trong danh mục.")
        if data["ngay_cap"]:
            issue_date = core.parse_date(data["ngay_cap"])
            if issue_date is None or issue_date > core.today():
                errors.append("Ngày cấp căn cước không hợp lệ.")
            else:
                data["ngay_cap"] = issue_date.isoformat()
        errors.extend(f"{label} có tối đa {limit} ký tự." for name, (label, limit) in fields.items()
                      if data[name] and len(data[name]) > limit)
        if errors:
            db.rollback()
            for error in errors:
                flash(error, "loi")
        else:
            data["ngay_sinh"] = core.parse_date(data["ngay_sinh"]).isoformat()
            if person:
                assignments = ",".join(f"{name}=?" for name in data)
                db.execute(f"UPDATE CONGDAN SET {assignments} WHERE ma_cd=?", (*data.values(), ma_cd))
            else:
                ma_cd = nhapnguon.add_citizen(db, data)
                if dot_code:
                    db.execute("INSERT INTO HOSO_DOT(ma_dot,ma_cd) VALUES(?,?)", (dot_code, ma_cd))
            log("Sửa" if person else "Thêm", "CONGDAN",
                {"ma_cd": ma_cd, "ma_dot": dot_code,
                 "thay_doi": thay_doi(dict(person) if person else None, data)})
            db.commit()
            flash("Đã cập nhật thông tin công dân." if person else "Đã thêm hồ sơ công dân.", "ok")
            if from_registration:
                return redirect(url_for("m01.f0103", dot=dot_code, ma_cd=ma_cd))
            if origin == "danh_sach":
                return redirect(url_for("ho_so", dot=dot_code or "all", chon=ma_cd if person else None))
            return redirect(url_for("ho_so_chi_tiet", ma_cd=ma_cd, dot=dot_code))
    if from_registration:
        back = url_for("m01.f0103", dot=dot_code)
    elif origin == "danh_sach":
        back = url_for("ho_so", dot=dot_code or "all")
    elif person:
        back = url_for("ho_so_chi_tiet", ma_cd=ma_cd, dot=dot_code)
    else:
        back = url_for("m01.f0101", dot=dot_code)
    return page("m01/sua_cong_dan.html", person=person, data=data, fields=fields, required=required, villages=villages,
                origin=origin, d=dot, from_registration=from_registration, back=back)


@bp.post("/cong-dan/<ma_cd>/go-khoi-dot")
@need("01.01.01")
def go_khoi_dot(ma_cd):
    db = get_db()
    if not request.form.get("dot"):
        abort(400)
    dot = chon_dot(db)
    key = dot["ma_dot"]
    db.execute("BEGIN IMMEDIATE")
    if ma_cd in hoso.period_evidence(db, key, include_history=True):
        db.rollback()
        flash("Hồ sơ đã có nghiệp vụ trong đợt này. Có thể cập nhật hồ sơ hoặc đính chính chứng từ.", "loi")
    else:
        deleted = db.execute("DELETE FROM HOSO_DOT WHERE ma_dot=? AND ma_cd=?", (key, ma_cd)).rowcount
        if deleted:
            log("Sửa", "HOSO_DOT", {"ma_cd": ma_cd, "ma_dot": key})
            flash("Đã gỡ khỏi danh sách đợt. Hồ sơ công dân vẫn có trong danh sách tất cả đợt.", "ok")
        db.commit()
    return redirect(url_for("ho_so", dot=key))


@bp.route("/0104", methods=["GET", "POST"])
@need("01.01.04")
def f0104():
    return receive("0104")


@bp.route("/0105", methods=["GET", "POST"])
@need("01.01.05")
def f0105():
    return receive("0105")

@bp.route("/bo-ho-so", methods=["GET", "POST"])
@need("01.01.01")
def nhap_bo_ho_so():
    return nhapnguon.screen()


@bp.get("/bo-ho-so/<int:ident>")
@bp.get("/bo-ho-so/<int:ident>/tep", endpoint="tep_bo_ho_so")
@need("01.01.01")
def xem_bo_ho_so(ident):
    db = get_db()
    source = db.execute("SELECT * FROM CHUNGTU WHERE id=? AND ma_cn=?", (ident, nhapnguon.SOURCE_CODE)).fetchone()
    if source is None:
        abort(404)
    if request.endpoint == "m01.tep_bo_ho_so":
        return send_file(io.BytesIO(source["tep"]), mimetype=nhapnguon.XLSX_TYPE, as_attachment=True,
                         download_name=source["ten_tep"])
    members = [(row["ma_cd"], json.loads(row["ban_chup"])) for row in db.execute(
        "SELECT ma_cd,ban_chup FROM CT_CHUNGTU WHERE id=? ORDER BY rowid", (ident,))]
    return page("m01/bo_ho_so.html", source=source, members=members, code="0101")
