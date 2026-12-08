"""Danh mục chức năng (BFD), quyền (QUYEN) và phân quyền mặc định (PHANQUYEN) cho N1 – N4.

Nguồn: Bảng 2.2 (21 chức năng, mã ba cấp nhóm.quy trình.thứ tự), Bảng 4.8 (mục 4.2.6), mục 6.2.4, 6.4.4.
Quản trị (00.xx) và ISR (07.xx) giữ mã hai cấp như báo cáo.
Mã quyền = "Q" + mã chức năng bỏ dấu chấm (vd 01.01.03 → Q010103); QHS là quyền tra cứu hồ sơ.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ChucNang:
    ma: str          # mã BFD, vd "01.01.03"
    ten: str
    nhom_cn: str     # mã nhóm chức năng mức 1 (01..04, 07, 00)
    buoc: str        # bước trong 10 bước ("" nếu không thuộc 10 bước)
    endpoint: str    # tên endpoint Flask

    @property
    def ma_quyen(self) -> str:
        return "Q" + self.ma.replace(".", "")


NHOM_CHUC_NANG = {
    "01": "01. Quản lý hồ sơ công dân",
    "02": "02. Quản lý hồ sơ sức khỏe",
    "03": "03. Quản lý hồ sơ xét duyệt",
    "04": "04. Quản lý hồ sơ nhập ngũ",
    "07": "07. ISR",
    "00": "00. Quản trị hệ thống",
}

CHUC_NANG: list[ChucNang] = [
    ChucNang("01.01.01", "Lập danh sách đăng ký NVQS", "01", "1", "m01.f0101"),
    ChucNang("01.01.02", "Lập giấy triệu tập đăng ký NVQS", "01", "1", "m01.f0102"),
    ChucNang("01.01.03", "Đăng ký NVQS lần đầu", "01", "1", "m01.f0103"),
    ChucNang("01.01.04", "Cập nhật hồ sơ công dân", "01", "1", "m01.f0104"),
    ChucNang("01.01.05", "Rà soát hồ sơ công dân", "01", "1", "m01.f0105"),
    ChucNang("01.03.01", "Lưu đơn tình nguyện", "01", "5", "m01.don_tinh_nguyen"),
    ChucNang("02.02.01", "Lập giấy triệu tập sơ tuyển sức khỏe", "02", "2", "m02.f0201"),
    ChucNang("02.02.02", "Cập nhật kết quả sơ tuyển sức khỏe", "02", "2", "m02.f0202"),
    ChucNang("02.02.03", "Lập giấy triệu tập khám sức khỏe", "02", "3", "m02.f0203"),
    ChucNang("02.02.04", "Cập nhật kết quả khám sức khỏe", "02", "3", "m02.f0204"),
    ChucNang("02.02.05", "Cập nhật kết quả phúc tra sức khỏe", "02", "9", "m02.f0205"),
    ChucNang("03.03.01", "Lưu đơn xin tạm hoãn", "03", "5", "m03.f0301"),
    ChucNang("03.03.02", "Ghi nhận đề nghị tạm hoãn, miễn gọi nhập ngũ", "03", "5", "m03.f0302"),
    ChucNang("03.03.03", "Cập nhật quyết định tạm hoãn, miễn gọi nhập ngũ", "03", "5", "m03.f0303"),
    ChucNang("03.03.04", "Ghi nhận kết quả xác minh", "03", "4", "m03.f0304"),
    ChucNang("03.03.05", "Ghi nhận kết quả xét duyệt", "03", "5", "m03.f0305"),
    ChucNang("03.05.01", "Lập báo cáo xét duyệt", "03", "10", "m05.f0501"),
    ChucNang("04.04.01", "Lưu danh sách đã được phê duyệt", "04", "6", "m04.f0401"),
    ChucNang("04.04.02", "Quản lý lệnh gọi nhập ngũ", "04", "7", "m04.f0402"),
    ChucNang("04.04.03", "Cập nhật kết quả giao nhận quân", "04", "8", "m04.f0403"),
    ChucNang("04.05.02", "Lập báo cáo công dân đang phục vụ tại ngũ", "04", "10", "m05.f0502"),
    ChucNang("07.01", "Đối chiếu nguồn dân cư", "07", "1", "m07.f0701"),
    ChucNang("07.02", "Phân tích nguồn theo thôn", "07", "2", "m07.f0702"),
    ChucNang("07.03", "Giám sát, cảnh báo", "07", "", "m07.f0703"),
    ChucNang("07.04", "Xác minh tại địa bàn", "07", "", "m07.f0704"),
    ChucNang("00.01", "Quản lý tài khoản người dùng", "00", "", "m06.f0001"),
    ChucNang("00.02", "Phân quyền cho nhóm", "00", "", "m06.f0002"),
    ChucNang("00.03", "Theo dõi nhật ký đăng nhập", "00", "", "m06.f0003"),
    ChucNang("00.04", "Theo dõi nhật ký hoạt động", "00", "", "m06.f0004"),
    ChucNang("00.05", "Quản lý danh mục", "00", "", "m06.f0005"),
    ChucNang("00.06", "Sao lưu dữ liệu", "00", "", "m06.f0006"),
    ChucNang("00.07", "Kiểm tra toàn vẹn dữ liệu", "00", "", "m06.f0007"),
]

BY_MA = {c.ma: c for c in CHUC_NANG}
QHS = "QHS"  # Tra cứu hồ sơ công dân (Bảng 4.8 dòng 29)

# Loại chứng từ lưu trong CHUNGTU.ma_cn (khóa kỹ thuật) → chức năng Bảng 2.2 được lập, xem chứng từ đó.
# Đơn (0301) tách theo mẫu: MB06 đơn tình nguyện (01.03.01), MB05 đơn xin tạm hoãn (03.03.01).
# Lệnh bổ sung (0404) thuộc 04.04.02 Quản lý lệnh gọi nhập ngũ.
CN_CHUNG_TU = {
    "0101": "01.01.01", "0102": "01.01.02", "0103": "01.01.03", "0104": "01.01.04", "0105": "01.01.05",
    "0201": "02.02.01", "0202": "02.02.02", "0203": "02.02.03", "0204": "02.02.04", "0205": "02.02.05",
    "0302": "03.03.02", "0303": "03.03.03", "0304": "03.03.04", "0305": "03.03.05",
    "0401": "04.04.01", "0402": "04.04.02", "0403": "04.04.03", "0404": "04.04.02",
}
CN_DON = {"MB06": "01.03.01", "MB05": "03.03.01"}


def cn_chung_tu(ma_cn: str, mau: str | None = None) -> str:
    """Mã chức năng Bảng 2.2 của một loại chứng từ (đơn 0301 cần biết mẫu MB05/MB06)."""
    if ma_cn == "0301":
        return CN_DON.get(mau or "MB05", CN_DON["MB05"])
    return CN_CHUNG_TU[ma_cn]


NHOM = [
    ("N1", "Trợ lý Quân lực", "Bộ phận Trợ lý Quân lực"),
    ("N2", "Hội đồng NVQS cấp xã", "Hội đồng nghĩa vụ quân sự cấp xã"),
    ("N3", "Bộ phận y tế", "Tổ sơ tuyển sức khỏe"),
    ("N4", "Quản trị", "Quản trị hệ thống"),
]

# Bảng 4.8 (A) + mục 6.2.4, 6.4.4 cho ISR
_A = {
    "N1": ["01.01.01", "01.01.02", "01.01.03", "01.01.04", "01.01.05", "01.03.01", "02.02.01", "02.02.03",
           "03.03.01", "03.03.03", "04.04.01", "04.04.02", "04.04.03", "04.05.02",
           "07.01", "07.02", "07.03", "07.04"],
    "N2": ["03.03.02", "03.03.04", "03.03.05", "03.05.01", "07.02"],
    "N3": ["02.02.02", "02.02.04", "02.02.05"],
    "N4": ["00.01", "00.02", "00.03", "00.04", "00.05", "00.06", "00.07"],
}
PHANQUYEN_MAC_DINH: dict[str, list[str]] = {
    nhom: [BY_MA[m].ma_quyen for m in ds] + ([QHS] if nhom != "N4" else [])
    for nhom, ds in _A.items()
}


def danh_muc_quyen() -> list[tuple[str, str, str]]:
    """Các dòng cho bảng QUYEN: (ma_quyen, ten_quyen, mota)."""
    rows = [(c.ma_quyen, f"{c.ma}. {c.ten}", f"Quyền thực hiện tiến trình {c.ma}") for c in CHUC_NANG]
    rows.append((QHS, "Tra cứu hồ sơ công dân", "Quyền xem hồ sơ công dân"))
    return rows


def ma_quyen(ma_cn: str) -> str:
    return BY_MA[ma_cn].ma_quyen
