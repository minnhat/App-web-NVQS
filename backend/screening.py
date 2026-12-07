"""Luồng tự khai, sơ tuyển và điều kiện gọi khám theo đợt."""
import json

from backend import nhapnguon
from backend.bieumau import EXAM_PLACE, EXAM_TIME, SCREENING_RESULT

RESULT_LABELS = {"DAT": "Đạt", "KHONG_DAT": "Không đạt", "MIEN": "Miễn sơ tuyển"}
RESULT_CODES = {**{key.casefold(): key for key in RESULT_LABELS},
                **{label.casefold(): key for key, label in RESULT_LABELS.items()}, "miễn": "MIEN"}
BLOCKED_STATES = {"TAM_HOAN", "MIEN", "RA_KHOI_DS", "DA_NHAP_NGU"}


def result_code(value):
    return RESULT_CODES.get(str(value or "").strip().casefold())


def screening_status(db, dot, reports=None):
    if reports is None:
        reports = nhapnguon.self_report_records(db, dot)
    statuses = {
        row["ma_cd"]: {"result": row["kl_so_tuyen"], "entered_by": row["ten_nd"]}
        for row in db.execute(
            "SELECT ma_cd,kl_so_tuyen,ten_nd FROM PHIEUSUCKHOE WHERE ma_dot=? AND kl_so_tuyen IS NOT NULL",
            (dot,),
        )
        if row["ma_cd"] not in reports
    }
    for row in db.execute(
        "SELECT v.id,c.ma_cd,v.noi_dung,n.ten_nd,v.nguoi_ky FROM CHUNGTU v JOIN CT_CHUNGTU c USING(id) "
        "JOIN NGUOIDUNG n USING(ma_nd) WHERE v.ma_dot=? AND v.ma_cn='0202' "
        "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) ORDER BY v.id",
        (dot,),
    ):
        cid = row["ma_cd"]
        data = json.loads(row["noi_dung"])
        report = reports.get(cid)
        if report:
            reference = data.get("_tu_khai_id")
            if row["id"] < report["id"] or (reference is not None and reference != report["id"]):
                continue
        statuses[cid] = {"result": result_code(data.get(SCREENING_RESULT) or data.get("Kết luận sơ tuyển")),
                         "receipt_id": row["id"], "entered_by": row["ten_nd"], "signer": row["nguoi_ky"],
                         "exam_time": data.get(EXAM_TIME), "exam_place": data.get(EXAM_PLACE)}
    return statuses


def eligible_for_exam(db, dot):
    confirmed = screening_status(db, dot)
    return {
        row["ma_cd"]: {**dict(row), **confirmed[row["ma_cd"]]}
        for row in db.execute(
            "SELECT c.ma_cd,c.ho_ten,c.tinh_trang,t.ten_thon FROM CONGDAN c JOIN THON t USING(ma_thon) "
            "ORDER BY c.ho_ten,c.ma_cd"
        )
        if row["tinh_trang"] not in BLOCKED_STATES and confirmed.get(row["ma_cd"], {}).get("result") == "DAT"
    }


def called_for_exam(db, dot):
    return {row[0] for row in db.execute(
        "SELECT c.ma_cd FROM CT_CHUNGTU c JOIN CHUNGTU v USING(id) WHERE v.ma_dot=? AND v.ma_cn='0203' "
        "AND NOT EXISTS(SELECT 1 FROM CHUNGTU newer WHERE newer.truoc_id=v.id) "
        "UNION SELECT ma_cd FROM GIAYTRIEUTAP WHERE ma_dot=? AND loai_giay='KHAM_SK'",
        (dot, dot),
    )}
