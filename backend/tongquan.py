"""Trang tổng quan: tiến độ 10 bước tuyển quân của một đợt (Bảng 1.3) và việc cần làm theo quyền.

Chỉ đọc số liệu, không ghi gì. Trạng thái bước suy ra từ dữ liệu: bước đang thực hiện là bước muộn nhất
(2 – 9) đã có kết quả trong đợt; các bước trước đó coi là đã xong.
"""
from __future__ import annotations

from typing import Callable

from backend import core
from backend import rights, screening

SO_VIEC_TOI_DA = 5

# (số bước, tên, phần việc người – máy theo Bảng 1.3, mã chức năng, câu đếm kết quả theo đợt, đơn vị)
_BUOC = [
    (1, "Chuẩn bị nguồn nhập ngũ", "Đăng ký, cập nhật biến động, phúc tra nguồn",
     ("01.01.01", "01.01.02", "01.01.03", "01.01.04", "01.01.05", "07.01"), None, "đã đăng ký, trong nguồn"),
    (2, "Sơ tuyển sức khỏe", "Lập giấy triệu tập sơ tuyển; y tế ghi tự khai, kết luận sơ tuyển", ("02.02.01", "02.02.02", "07.02"),
     None, "đạt sơ tuyển"),
    (3, "Khám sức khỏe", "Lập giấy triệu tập, ghi kết quả phân loại sức khỏe", ("02.02.03", "02.02.04"),
     "SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_dot=? AND phan_loai_sk IS NOT NULL", "có kết quả khám"),
    (4, "Xác minh tiêu chuẩn chính trị", "Ghi nhận xét của Công an cấp xã trên lý lịch", ("03.03.04",),
     None, "đã có kết luận"),
    (5, "Xét duyệt công dân nhập ngũ", "Xét tạm hoãn, miễn; xét đủ điều kiện", ("01.03.01", "03.03.01", "03.03.02", "03.03.03", "03.03.05"),
     "SELECT COUNT(*) FROM XETDUYET WHERE ma_dot=? AND du_dieu_kien=1", "đủ điều kiện"),
    (6, "Chốt quân số", "Chốt quân số chính thức, dự phòng", ("04.04.01",),
     "SELECT COUNT(*) FROM XETDUYET WHERE ma_dot=? AND dien_goi='CHINH_THUC'", "chính thức"),
    (7, "Giao lệnh gọi nhập ngũ", "Lập lệnh gọi nhập ngũ", ("04.04.02",),
     "SELECT COUNT(*) FROM LENHGOI WHERE ma_dot=?", "lệnh gọi"),
    (8, "Giao, nhận quân", "Ghi kết quả giao nhận quân", ("04.04.03",),
     "SELECT COUNT(*) FROM LENHGOI WHERE ma_dot=? AND kq_giao_nhan='DA_GIAO'", "đã giao quân"),
    (9, "Phúc tra sức khỏe, bù đổi", "Ghi kết quả phúc tra, bù đổi quân số", ("02.02.05", "04.04.02"),
     "SELECT COUNT(*) FROM PHIEUSUCKHOE WHERE ma_dot=? AND kq_phuc_tra IS NOT NULL", "đã phúc tra"),
    (10, "Tổng kết, báo cáo", "Lập báo cáo danh sách đủ điều kiện nhập ngũ và quân nhân đang tại ngũ cho hội nghị tổng kết", ("03.05.01", "04.05.02"), None, ""),
]
_CN = {c.ma: c for c in rights.CHUC_NANG}


def _dem(db, so: int, sql: str | None, d) -> int | None:
    if so == 1:   # nguồn sẵn sàng (đã đăng ký) là số liệu chung của xã, không theo đợt
        return db.execute("SELECT COUNT(*) FROM CONGDAN WHERE tinh_trang = 'DA_DK'").fetchone()[0]
    if so == 2:
        return sum(row["result"] == "DAT" for row in screening.screening_status(db, d["ma_dot"]).values())
    if so == 4:   # kết luận chính trị chỉ có giá trị trong năm thực hiện của đợt (Bảng 4.6 bước 4)
        return db.execute("SELECT COUNT(*) FROM PHIEUSUCKHOE p JOIN LYLICH l ON l.ma_cd=p.ma_cd "
                          f"WHERE p.ma_dot=? AND p.phan_loai_sk IS NOT NULL AND {core.SQL_KL_DOT}",
                          (d["ma_dot"], core.dau_dot(d).isoformat())).fetchone()[0]
    if sql is None:
        return None
    return db.execute(sql, (d["ma_dot"],)).fetchone()[0]


def tien_do(db, d, duoc_cap: Callable[[str], bool]) -> list[dict]:
    """10 bước của đợt d: số liệu, trạng thái (done/current/upcoming), chức năng người dùng được cấp."""
    so_lieu = {so: _dem(db, so, sql, d) for so, _, _, _, sql, _ in _BUOC}
    da_lam = [so for so in range(2, 10) if so_lieu[so]]
    hien_tai = max(da_lam) if da_lam else 1
    return [{
        "so": so, "ten": ten, "mo_ta": mo_ta, "so_lieu": so_lieu[so], "don_vi": don_vi,
        "trang_thai": "done" if so < hien_tai else "current" if so == hien_tai else "upcoming",
        "chuc_nang": [_CN[m] for m in ma_cn if m in _CN and duoc_cap(m)],
    } for so, ten, mo_ta, ma_cn, _, don_vi in _BUOC]


def viec_can_lam(buoc: list[dict]) -> list:
    """Chức năng được cấp ở bước đang thực hiện, rồi bước kế tiếp – lối tắt cho trang tổng quan."""
    i = next((k for k, b in enumerate(buoc) if b["trang_thai"] == "current"), 0)
    viec = []
    for b in buoc[i:i + 2]:
        viec.extend(cn for cn in b["chuc_nang"] if cn not in viec)
    if not viec:   # nhóm không có việc ở bước hiện tại: gợi ý chức năng của các bước gần nhất đã qua
        for b in reversed(buoc[:i]):
            viec.extend(cn for cn in b["chuc_nang"] if cn not in viec)
    return viec[:SO_VIEC_TOI_DA]
