"""Nhập thân nhân cùng lý lịch trong một giao dịch."""
from backend import core

RELATIVE_FIELDS = {
    "ho_ten_tn": ("Họ và tên", 60),
    "quan_he": ("Quan hệ", 20),
    "nam_sinh_tn": ("Năm sinh", 4),
    "nghe_nghiep_tn": ("Nghề nghiệp", 60),
    "tinh_hinh_kt_ct": ("Tình hình kinh tế, chính trị qua các thời kỳ", 300),
}


def relatives_for(db, ma_ll):
    return db.execute("SELECT * FROM CT_LYLICH WHERE ma_ll=? ORDER BY stt", (ma_ll,)).fetchall()


def submitted_relatives(form):
    columns = [form.getlist("than_nhan_" + name) for name in ("stt", *RELATIVE_FIELDS)]
    return [dict(zip(("stt", *RELATIVE_FIELDS), row, strict=True)) for row in zip(*columns, strict=True)]


def save_relatives(db, ma_ll, rows):
    existing = {row["stt"]: row for row in relatives_for(db, ma_ll)}
    highest = max(existing, default=0)
    submitted = set()
    for row in rows:
        number = int(row["stt"] or 0)
        if number and (number not in existing or number in submitted):
            raise ValueError("Thân nhân được chọn không thuộc lý lịch này hoặc bị lặp.")
        data = {field: (row.get(field) or "").strip() or None for field in RELATIVE_FIELDS}
        if not number and not any(data.values()):
            continue
        if not data["ho_ten_tn"] or not data["quan_he"]:
            raise ValueError("Cần nhập họ tên và quan hệ của từng thân nhân.")
        for field, (label, limit) in RELATIVE_FIELDS.items():
            if data[field] and len(data[field]) > limit:
                raise ValueError(f"{label} của thân nhân có tối đa {limit} ký tự.")
        year = data["nam_sinh_tn"]
        if year and (not year.isascii() or not year.isdigit() or not 1900 <= int(year) <= core.today().year):
            raise ValueError("Năm sinh thân nhân không hợp lệ.")
        if number:
            submitted.add(number)
            if any(data[key] != (str(existing[number][key]) if existing[number][key] is not None else None)
                   for key in data):
                db.execute("UPDATE CT_LYLICH SET ho_ten_tn=?,quan_he=?,nam_sinh_tn=?,nghe_nghiep_tn=?,tinh_hinh_kt_ct=? "
                           "WHERE ma_ll=? AND stt=?", (*data.values(), ma_ll, number))
        else:
            highest += 1
            db.execute("INSERT INTO CT_LYLICH VALUES (?,?,?,?,?,?,?)", (ma_ll, highest, *data.values()))
