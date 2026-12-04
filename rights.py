"""Danh mục chức năng (BFD), quyền (QUYEN) và phân quyền mặc định (PHANQUYEN) cho N1 – N4.

Nguồn: Bảng 2.2, Bảng 4.3, Bảng 4.8 (mục 4.2.6), mục 6.2.4, 6.4.4.
Mã quyền = "Q" + mã chức năng bỏ dấu chấm (vd 01.03 → Q0103); QHS là quyền tra cứu hồ sơ.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ChucNang:
    ma: str          # mã BFD, vd "01.03"
    ten: str
    nhom_cn: str     # mã nhóm chức năng mức 1 (01..07, 00)
    buoc: str        # bước trong 10 bước ("" nếu không thuộc 10 bước)
    endpoint: str    # tên endpoint Flask

    @property
    def ma_quyen(self) -> str:
        return "Q" + self.ma.replace(".", "")


NHOM_CHUC_NANG = {
    "01": "01. Quản lý nguồn nhập ngũ",
    "02": "02. Quản lý tuyển chọn sức khỏe",
    "03": "03. Xét duyệt tiêu chuẩn nhập ngũ",
    "04": "04. Gọi nhập ngũ, giao nhận quân",
    "05": "05. Báo cáo",
    "07": "07. ISR",
    "00": "00. Quản trị hệ thống",
}

CHUC_NANG: list[ChucNang] = [
    ChucNang("01.01", "Lập danh sách công dân trong diện đăng ký NVQS", "01", "1", "m01.f0101"),
    ChucNang("01.02", "Lập giấy triệu tập đăng ký NVQS", "01", "1", "m01.f0102"),
    ChucNang("01.03", "Đăng ký NVQS lần đầu, cấp giấy chứng nhận", "01", "1", "m01.f0103"),
    ChucNang("01.04", "Cập nhật đăng ký NVQS bổ sung, biến động", "01", "1", "m01.f0104"),
    ChucNang("01.05", "Phúc tra nguồn công dân sẵn sàng nhập ngũ", "01", "1", "m01.f0105"),
    ChucNang("02.01", "Lập giấy triệu tập sơ tuyển sức khỏe", "02", "2", "m02.f0201"),
    ChucNang("02.02", "Cập nhật kết quả sơ tuyển sức khỏe", "02", "2", "m02.f0202"),
    ChucNang("02.03", "Lập giấy triệu tập khám sức khỏe", "02", "3", "m02.f0203"),
    ChucNang("02.04", "Cập nhật kết quả khám, phân loại sức khỏe", "02", "3", "m02.f0204"),
    ChucNang("02.05", "Cập nhật kết quả phúc tra sức khỏe", "02", "9", "m02.f0205"),
    ChucNang("03.01", "Tiếp nhận đơn xin tạm hoãn, đơn tình nguyện", "03", "5", "m03.f0301"),
    ChucNang("03.02", "Xét đề nghị tạm hoãn, miễn gọi nhập ngũ", "03", "5", "m03.f0302"),
    ChucNang("03.03", "Cập nhật quyết định tạm hoãn, miễn gọi nhập ngũ", "03", "5", "m03.f0303"),
    ChucNang("03.04", "Cập nhật kết quả xác minh tiêu chuẩn chính trị", "03", "4", "m03.f0304"),
    ChucNang("03.05", "Xét duyệt công dân đủ điều kiện nhập ngũ", "03", "5", "m03.f0305"),
    ChucNang("04.01", "Chốt quân số gọi nhập ngũ", "04", "6", "m04.f0401"),
    ChucNang("04.02", "Lập lệnh gọi nhập ngũ", "04", "7", "m04.f0402"),
    ChucNang("04.03", "Cập nhật kết quả giao nhận quân", "04", "8", "m04.f0403"),
    ChucNang("04.04", "Bù đổi quân số", "04", "9", "m04.f0404"),
    ChucNang("05.01", "Lập báo cáo công dân đủ điều kiện nhập ngũ (MB08)", "05", "10", "m05.f0501"),
    ChucNang("05.02", "Lập báo cáo công dân đang phục vụ tại ngũ (MB10)", "05", "10", "m05.f0502"),
    ChucNang("07.01", "I – Đối chiếu nguồn dân cư", "07", "1", "m07.f0701"),
    ChucNang("07.02", "I – Phân tích nguồn theo thôn", "07", "2", "m07.f0702"),
    ChucNang("07.03", "S – Giám sát, cảnh báo", "07", "", "m07.f0703"),
    ChucNang("07.04", "R – Xác minh tại địa bàn", "07", "", "m07.f0704"),
    ChucNang("00.01", "Quản lý tài khoản người dùng", "00", "", "qt.f0001"),
    ChucNang("00.02", "Phân quyền cho nhóm", "00", "", "qt.f0002"),
    ChucNang("00.03", "Theo dõi nhật ký đăng nhập", "00", "", "qt.f0003"),
    ChucNang("00.04", "Theo dõi nhật ký hoạt động", "00", "", "qt.f0004"),
    ChucNang("00.05", "Quản lý danh mục", "00", "", "qt.f0005"),
    ChucNang("00.06", "Sao lưu dữ liệu", "00", "", "qt.f0006"),
    ChucNang("00.07", "Kiểm tra toàn vẹn dữ liệu", "00", "", "qt.f0007"),
]

BY_MA = {c.ma: c for c in CHUC_NANG}
QHS = "QHS"  # Tra cứu hồ sơ công dân (Bảng 4.8 dòng 29)

NHOM = [
    ("N1", "Trợ lý Quân lực", "Bộ phận Trợ lý Quân lực (BP1)"),
    ("N2", "Hội đồng NVQS cấp xã", "Hội đồng nghĩa vụ quân sự cấp xã (BP2)"),
    ("N3", "Bộ phận y tế", "Bộ phận y tế (BP3) – tổ sơ tuyển sức khỏe"),
    ("N4", "Quản trị", "Quản trị hệ thống"),
]

# Bảng 4.8 (A) + mục 6.2.4, 6.4.4 cho ISR
_A = {
    "N1": ["01.01", "01.02", "01.03", "01.04", "01.05", "02.01", "02.03", "03.01", "03.03",
           "04.01", "04.02", "04.03", "04.04", "05.02", "07.01", "07.02", "07.03", "07.04"],
    "N2": ["03.02", "03.04", "03.05", "05.01", "07.02", "07.03"],
    "N3": ["02.02", "02.04", "02.05"],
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
