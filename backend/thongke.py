"""Thống kê theo ngày nghiệp vụ hoặc ngày nhật ký, tùy vai trò."""
from collections import Counter
from datetime import date

from flask import request

from backend import core, rights

FIRST_YEAR = 1900
LAST_YEAR = 2100


def period():
    """Lọc cả năm hoặc một khoảng, gồm cả hai ngày biên."""
    today = core.today()
    year_text = request.args.get("nam", str(today.year))
    start_text = request.args.get("tu_ngay", "").strip()
    end_text = request.args.get("den_ngay", "").strip()
    error = ""
    try:
        year = int(year_text)
        if not FIRST_YEAR <= year <= LAST_YEAR:
            raise ValueError()
        start = date.fromisoformat(start_text) if start_text else date(year, 1, 1)
        end = date.fromisoformat(end_text) if end_text else date(year, 12, 31)
        if not FIRST_YEAR <= start.year <= end.year <= LAST_YEAR or start > end:
            raise ValueError()
    except ValueError:
        year = today.year
        start, end = date(year, 1, 1), date(year, 12, 31)
        start_text = end_text = ""
        error = "Khoảng ngày chưa hợp lệ. Đang hiển thị số liệu của năm hiện tại."
    return {
        "year": year, "start": start.isoformat(), "end": end.isoformat(),
        "start_input": start_text, "end_input": end_text, "error": error,
    }


def grouped_dates(values, dates):
    start_year, end_year = dates["start"][:4], dates["end"][:4]
    width = 7 if start_year == end_year else 4
    counts = Counter(value[:width] for value in values)
    if width == 7:
        time_keys = [f"{start_year}-{month:02d}" for month in range(int(dates["start"][5:7]), int(dates["end"][5:7])+1)]
    else:
        time_keys = [str(year) for year in range(int(start_year), int(end_year)+1)]
    return {key: counts[key] for key in time_keys}


def registration_dates(db, dates):
    return [row[0] for row in db.execute(
        "SELECT ngay_dang_ky FROM GIAYCHUNGNHAN WHERE ngay_dang_ky BETWEEN ? AND ?",
        (dates["start"], dates["end"]),
    )]


def approvals(db, dates, dot=None):
    """Dùng danh sách phê duyệt còn hiệu lực tại cuối kỳ, tính mỗi mã công dân một lần."""
    params = [dates["end"], dates["start"], dates["end"]]
    dot_clause = ""
    if dot:
        dot_clause = " AND v.ma_dot=?"
        params.append(dot)
    documents = db.execute(
        "SELECT v.id,c.ma_cd,v.ngay_van_ban FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) "
        "WHERE v.ma_cn='0401' AND NOT EXISTS (SELECT 1 FROM CHUNGTU n "
        "WHERE n.truoc_id=v.id AND n.ngay_van_ban<=?) AND v.ngay_van_ban BETWEEN ? AND ?" + dot_clause +
        " ORDER BY v.ngay_van_ban,v.id",
        params,
    ).fetchall()
    members = {}
    for row in documents:
        members.setdefault(row["ma_cd"], row["ngay_van_ban"])
    return {
        "documents": len({row["id"] for row in documents}),
        "citizens": len(members),
        "dates": list(members.values()),
    }


def chart(dates, *series):
    """Bảng số và các thanh trình bày cùng dùng một bộ số liệu."""
    groups = [(label, grouped_dates(values, dates)) for label, values in series]
    bins = list(groups[0][1]) if groups else []
    peak = max((value for _, data in groups for value in data.values()), default=0)
    return {
        "labels": [label for label, _ in groups],
        "rows": [{"label": f"Tháng {int(key[5:])}" if len(key) == 7 else key,
                  "values": [{"count": data[key], "width": round(100 * data[key] / peak) if peak else 0}
                             for _, data in groups]} for key in bins],
    }


def ring_chart(title, unit, categories):
    offset = 0
    segments = []
    for label, count in categories:
        segments.append({"label": label, "count": count, "offset": -offset})
        offset += count
    return {"title": title, "unit": unit, "total": offset, "segments": segments}


def quarterly_chart(title, values):
    counts = Counter((int(day[5:7]) - 1) // 3 + 1 for day in values)
    return ring_chart(title, "công dân", [(f"Quý {q}", counts[q]) for q in range(1, 5)])


def department(db, dates, has):
    series = []
    cards = []
    rings = []
    if has("QHS"):
        registrations = registration_dates(db, dates)
        cards.append(("Công dân đã đăng ký", len(registrations)))
        series.append(("Đăng ký", registrations))
        rings.append(quarterly_chart("Đăng ký theo quý", registrations))
    if has("04.04.01"):
        approved = approvals(db, dates)
        cards += [("Công dân trong danh sách phê duyệt", approved["citizens"]),
                  ("Danh sách phê duyệt", approved["documents"])]
        series.append(("Phê duyệt", approved["dates"]))
        rings.append(quarterly_chart("Phê duyệt theo quý", approved["dates"]))
    return {
        "title": "Thống kê đăng ký và phê duyệt",
        "cards": cards,
        "rings": rings,
        "by_quarter": True,
        "chart": chart(dates, *series),
        "note": "Đăng ký tính theo ngày đăng ký trên giấy chứng nhận. Phê duyệt tính theo ngày văn bản đã tiếp nhận, trên tất cả các đợt.",
    }


# (loại chứng từ CHUNGTU.ma_cn, nhãn, nhãn ngắn); quyền xem theo chức năng Bảng 2.2 của loại chứng từ
REVIEW_RECEIPTS = (
    ("0304", "Kết quả xác minh", "Xác minh"),
    ("0302", "Văn bản đề nghị tạm hoãn, miễn", "Đề nghị"),
    ("0305", "Biên bản xét duyệt", "Xét duyệt"),
)
HEALTH_RECEIPTS = (
    ("0202", "Phiếu kết luận sơ tuyển", "Sơ tuyển"),
    ("0204", "Phiếu kết luận khám", "Khám sức khỏe"),
    ("0205", "Phiếu kết luận phúc tra", "Phúc tra"),
)


def receipt_dashboard(db, dates, has, title, operations):
    series = []
    cards = []
    for code, label, short in operations:
        if not has(rights.cn_chung_tu(code)):
            continue
        values = [row[0] for row in db.execute(
            "SELECT v.ngay_van_ban FROM CHUNGTU v "
            "WHERE v.ma_cn=? AND v.ngay_van_ban BETWEEN ? AND ? "
            "AND NOT EXISTS (SELECT 1 FROM CHUNGTU n WHERE n.truoc_id=v.id AND n.ngay_van_ban<=?)",
            (code, dates["start"], dates["end"], dates["end"]),
        )]
        cards.append((label, len(values)))
        series.append((short, values))
    return {
        "title": title, "cards": cards, "chart": chart(dates, *series),
        "rings": [ring_chart("Chứng từ theo loại", "chứng từ", [(label, len(values)) for label, values in series])],
        "note": "Tính các chứng từ đã lưu theo ngày văn bản, trên tất cả các đợt. Bản thay thế trước hoặc vào cuối kỳ được tính thay bản cũ.",
    }


def administration(db, dates, has):
    series = []
    cards = []
    rings = []
    params = (dates["start"], dates["end"] + " 23:59:59")
    if has("00.03"):
        logins = {"Thành công": [], "Thất bại": []}
        for row in db.execute("SELECT tg_dangnhap,ketqua FROM NHATKY_DANGNHAP WHERE tg_dangnhap BETWEEN ? AND ?", params):
            logins[row["ketqua"]].append(row["tg_dangnhap"])
        for key, label in (("Thành công", "Đăng nhập thành công"), ("Thất bại", "Đăng nhập thất bại")):
            cards.append((label, len(logins[key])))
            series.append((label, logins[key]))
        rings.append(ring_chart("Kết quả đăng nhập", "lượt", [(key, len(values)) for key, values in logins.items()]))
    if has("00.04"):
        activity = [r[0] for r in db.execute("SELECT tg_thuchien FROM NHATKY_HOATDONG WHERE tg_thuchien BETWEEN ? AND ?", params)]
        cards.append(("Hoạt động được ghi", len(activity)))
        series.append(("Hoạt động", activity))
    accounts = []
    if has("00.01"):
        accounts = [dict(row) for row in db.execute(
            "SELECT h.ma_nhom,h.ten_nhom,SUM(CASE WHEN u.tinhtrang='Hoạt động' THEN 1 ELSE 0 END) AS active,"
            "SUM(CASE WHEN u.tinhtrang='Khóa' THEN 1 ELSE 0 END) AS locked "
            "FROM NHOMNGUOIDUNG h LEFT JOIN NGUOIDUNG u USING(ma_nhom) GROUP BY h.ma_nhom ORDER BY h.ma_nhom"
        )]
        active = sum(row["active"] for row in accounts)
        locked = sum(row["locked"] for row in accounts)
        cards.append(("Tài khoản hoạt động hiện tại", active))
        rings.append(ring_chart("Trạng thái tài khoản hiện tại", "tài khoản", [("Hoạt động", active), ("Đã khóa", locked)]))
    return {
        "title": "Thống kê quản trị",
        "cards": cards,
        "rings": rings,
        "chart": chart(dates, *series),
        "accounts": accounts,
        "note": "Lượt đăng nhập và hoạt động lấy theo thời điểm nhật ký. Tài khoản theo nhóm phản ánh trạng thái hiện tại.",
    }

