"""Tạo CSDL và dữ liệu giả lập (Bảng 5.1).

6 thôn/tổ dân phố, 138 công dân, 3 đợt tuyển quân 2025 – 2027 (đợt 2027 đang ở bước 3 – 4).
Họ tên, số CCCD sinh ngẫu nhiên (seed cố định để tái lập). Không có dữ liệu thật.
Tạo kèm tệp nguồn dân cư giả lập data/dan_cu_gia_lap.csv cho chức năng 07.01.

Chạy:  python seed.py
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

from backend import core
from backend import rights

RNG_SEED = 2026
MAT_KHAU_THU = "Demo@2026"  # mật khẩu thử công bố trong Bảng 5.1, chỉ dùng cho dữ liệu giả lập
DAN_CU_CSV = core.ROOT / "data" / "demo" / "dan_cu_gia_lap.csv"

THON = [("T01", "Thôn Đông"), ("T02", "Thôn Đoài"), ("T03", "Thôn Trung"),
        ("T04", "Thôn Thượng"), ("T05", "Tổ dân phố 1"), ("T06", "Tổ dân phố 2")]

TRUONGHOP = [
    ("KDK_A", "KHONG_DK", "Điểm a khoản 1 Điều 13", "Đang bị truy cứu trách nhiệm hình sự; đang chấp hành án phạt tù, cải tạo không giam giữ, quản chế"),
    ("KDK_B", "KHONG_DK", "Điểm b khoản 1 Điều 13", "Đang bị áp dụng biện pháp giáo dục tại xã, đưa vào trường giáo dưỡng, cơ sở cai nghiện bắt buộc"),
    ("KDK_C", "KHONG_DK", "Điểm c khoản 1 Điều 13", "Bị tước quyền phục vụ trong lực lượng vũ trang nhân dân"),
    ("MDK_01", "MIEN_DK", "Điều 14", "Người khuyết tật, người mắc bệnh hiểm nghèo, bệnh tâm thần hoặc bệnh mãn tính theo quy định"),
    ("TH_A", "TAM_HOAN", "Điểm a khoản 1 Điều 41", "Chưa đủ sức khỏe phục vụ tại ngũ theo kết luận của Hội đồng khám sức khỏe"),
    ("TH_B", "TAM_HOAN", "Điểm b khoản 1 Điều 41", "Là lao động duy nhất phải trực tiếp nuôi dưỡng thân nhân không còn khả năng lao động"),
    ("TH_C", "TAM_HOAN", "Điểm c khoản 1 Điều 41", "Một con của bệnh binh, người nhiễm chất độc da cam suy giảm khả năng lao động từ 61% đến 80%"),
    ("TH_D", "TAM_HOAN", "Điểm d khoản 1 Điều 41", "Có anh, chị hoặc em ruột là hạ sĩ quan, binh sĩ đang phục vụ tại ngũ"),
    ("TH_G", "TAM_HOAN", "Điểm g khoản 1 Điều 41", "Đang học tại cơ sở giáo dục phổ thông; đang được đào tạo trình độ đại học, cao đẳng hệ chính quy"),
    ("MG_A", "MIEN_GOI", "Điểm a khoản 2 Điều 41", "Con của liệt sĩ, con của thương binh hạng một"),
    ("MG_D", "MIEN_GOI", "Khoản 2 Điều 41", "Mắc bệnh thuộc diện miễn gọi nhập ngũ theo kết luận sơ tuyển, khám sức khỏe"),
]

CHITIEUSK = [("CT01", "Thể lực"), ("CT02", "Mắt"), ("CT03", "Tai mũi họng"), ("CT04", "Răng hàm mặt"),
             ("CT05", "Nội khoa"), ("CT06", "Tâm thần kinh"), ("CT07", "Ngoại khoa"), ("CT08", "Da liễu")]

DOT = [  # ma_dot, nam, chi_tieu, so_qd, khám từ, khám đến, giao quân
    ("DOT2025", 2025, 9, "QĐ-GL/2024", "2024-11-15", "2024-12-20", "2025-02-20"),
    ("DOT2026", 2026, 10, "QĐ-GL/2025", "2025-11-15", "2025-12-20", "2026-02-20"),
    ("DOT2027", 2027, 12, "QĐ-GL/2026", "2026-11-15", "2026-12-20", "2027-02-20"),
]

NGUOIDUNG = [  # ma_nd, ten, tendangnhap, sdt, chucvu, nhom
    ("ND01", "Nguyễn Văn An", "troly", "0900000001", "Trợ lý Quân lực", "N1"),
    ("ND02", "Trần Thị Bình", "hoidong", "0900000002", "Ủy viên Hội đồng NVQS", "N2"),
    ("ND03", "Phạm Thu Hà", "yte", "0900000003", "Y sĩ Trạm y tế", "N3"),
    ("ND04", "Lê Minh Cường", "quantri", "0900000004", "Quản trị hệ thống", "N4"),
]

HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô", "Dương", "Lý"]
DEM = ["Văn", "Hữu", "Đức", "Minh", "Quang", "Thành", "Ngọc", "Tuấn", "Xuân", "Công"]
TEN = ["An", "Bình", "Cường", "Dũng", "Giang", "Hải", "Hùng", "Khánh", "Kiên", "Long", "Nam",
       "Phong", "Phúc", "Quân", "Sơn", "Tài", "Thắng", "Toàn", "Trung", "Vinh", "Đạt", "Hiếu"]
NGHE = ["Lao động tự do", "Làm ruộng", "Công nhân", "Thợ xây", "Lái xe", "Kinh doanh"]
CHU_TICH = "Chủ tịch UBND xã (giả lập)"
TRUONG_CA = "Trưởng Công an xã (giả lập)"
DON_VI = "Trung đoàn 141 (giả lập)"
NOI_DK = "Ban CHQS xã giả lập"


class Seeder:
    def __init__(self, conn):
        self.c = conn
        self.r = random.Random(RNG_SEED)
        self.cccd_used: set[str] = set()
        self.n_cd = 0
        self.n_gtt = 0
        self.n_psk = 0
        self.n_xd = 0
        self.n_lenh = {}

    # ------------------------------------------------------------ tiện ích
    def ex(self, sql, params=()):
        return self.c.execute(sql, params)

    def cccd(self, ns: date) -> str:
        while True:
            the_ky = "2" if ns.year >= 2000 else "0"
            so = f"0{self.r.randint(10, 96):02d}{the_ky}{ns.year % 100:02d}{self.r.randint(0, 999999):06d}"
            if so not in self.cccd_used:
                self.cccd_used.add(so)
                return so

    def ngay(self, nam: int, m1=1, m2=12) -> date:
        m = self.r.randint(m1, m2)
        return date(nam, m, self.r.randint(1, 28))

    def ho_ten(self):
        return f"{self.r.choice(HO)} {self.r.choice(DEM)} {self.r.choice(TEN)}"

    # ------------------------------------------------------------ danh mục
    def danh_muc(self):
        self.c.executemany("INSERT INTO THON VALUES (?,?)", THON)
        self.c.executemany("INSERT INTO TRUONGHOP VALUES (?,?,?,?)", TRUONGHOP)
        self.c.executemany("INSERT INTO CHITIEUSK VALUES (?,?)", CHITIEUSK)
        self.c.executemany("INSERT INTO DOTTUYENQUAN VALUES (?,?,?,?,?,?,?)", DOT)
        self.c.executemany("INSERT INTO NHOMNGUOIDUNG VALUES (?,?,?)", rights.NHOM)
        self.c.executemany("INSERT INTO QUYEN VALUES (?,?,?)", rights.danh_muc_quyen())
        for nhom, ds in rights.PHANQUYEN_MAC_DINH.items():
            self.c.executemany("INSERT INTO PHANQUYEN VALUES (?,?)", [(nhom, q) for q in ds])
        pw = core.hash_pw(MAT_KHAU_THU)
        for ma, ten, tdn, sdt, cv, nhom in NGUOIDUNG:
            self.ex("INSERT INTO NGUOIDUNG VALUES (?,?,?,?,?,?,'Hoạt động',0,NULL,?,?)",
                    (ma, ten, tdn, pw, sdt, cv, "2026-11-01 08:00:00", nhom))

    # ------------------------------------------------------------ công dân
    def cong_dan(self, ns: date, tinh_trang: str, trinh_do="12/12", nghe=None):
        self.n_cd += 1
        ma = f"CD{self.n_cd:04d}"
        thon = self.r.choice(THON)
        self.ex(
            "INSERT INTO CONGDAN VALUES (?,?,?,?,'Nam','Việt Nam',?,?,?,?,?,?,?,?,NULL,NULL)",
            (ma, self.cccd(ns), self.ho_ten(), ns.isoformat(), "Xã giả lập",
             f"{thon[1]}, xã giả lập", (ns + timedelta(days=365 * 14 + 30)).isoformat(),
             "Cục Cảnh sát QLHC về TTXH", nghe or self.r.choice(NGHE), trinh_do, thon[0], tinh_trang))
        return ma

    def dang_ky(self, ma_cd: str, ns: date, kl_chinh_tri: str | None = None, ngay_nhan_xet: str = "2026-11-28"):
        """Bước 1 đã xong: giấy triệu tập đăng ký, lý lịch, thân nhân, giấy chứng nhận."""
        nam = ns.year + core.TUOI_DANG_KY
        ngay_ky, co_mat = date(nam, 3, 20), date(nam, 4, 10)
        self.n_gtt += 1
        self.ex("INSERT INTO GIAYTRIEUTAP VALUES (?, 'DANG_KY', ?, NULL, ?, ?, ?, ?, 1, 'ND01', 'Nguyễn Văn An')",
                (f"GTT-DK-{self.n_gtt:04d}", ma_cd, ngay_ky.isoformat(), CHU_TICH,
                 f"{co_mat} 07:30:00", "Hội trường UBND xã"))
        ma_ll = "LL" + ma_cd[2:]
        nx = (("Bản thân và gia đình chấp hành tốt chủ trương, chính sách, pháp luật; lý lịch rõ ràng."
               if kl_chinh_tri == "DAT" else "Bản thân có tiền án chưa được xóa án tích (giả lập).")
              if kl_chinh_tri else None)
        self.ex(
            "INSERT INTO LYLICH VALUES (?,?,?,'Kinh','Không',?,'Nông dân',NULL,NULL,NULL,NULL,NULL,"
            "'Tại địa phương','Học tập, lao động tại địa phương',?,?,?,?,?,'ND01','Nguyễn Văn An')",
            (ma_ll, ma_cd, co_mat.isoformat(), "Xã giả lập", nx,
             ngay_nhan_xet if kl_chinh_tri else None, kl_chinh_tri,
             TRUONG_CA if kl_chinh_tri else None, "ND02" if kl_chinh_tri else None))
        for stt, qh, lech in ((1, "Cha", 25), (2, "Mẹ", 23)):
            self.ex("INSERT INTO CT_LYLICH VALUES (?,?,?,?,?,?,?)",
                    (ma_ll, stt, self.ho_ten(), qh, ns.year - lech, "Làm ruộng", "Bình thường"))
        self.ex("INSERT INTO GIAYCHUNGNHAN VALUES (?,?,?,?,?,?,'ND01','Nguyễn Văn An')",
                (f"GCN-{nam}-{ma_cd[2:]}", ma_cd, co_mat.isoformat(), NOI_DK, co_mat.isoformat(), CHU_TICH))

    def giay(self, loai, ma_cd, ma_dot, ngay_ky: date, co_mat: date, co_mat_flag=1):
        self.n_gtt += 1
        self.ex("INSERT INTO GIAYTRIEUTAP VALUES (?,?,?,?,?,?,?,?,?,'ND01','Nguyễn Văn An')",
                (f"GTT-{loai[:2]}-{self.n_gtt:04d}", loai, ma_cd, ma_dot, ngay_ky.isoformat(), CHU_TICH,
                 f"{co_mat} 07:30:00", "Trạm y tế xã" if loai == "SO_TUYEN" else "Trung tâm y tế khu vực",
                 co_mat_flag))

    def phieu(self, ma_cd, ma_dot, ngay_khai: date, kl="DAT", ket_luan: date | None = None,
              diem_max=2, chot=True, phuc_tra=None):
        self.n_psk += 1
        ma = f"PSK{self.n_psk:05d}"
        self.ex("INSERT INTO PHIEUSUCKHOE (ma_phieu, ma_cd, ma_dot, ngay_khai, tien_su_gd, tien_su_bt, "
                "kl_so_tuyen, ma_nd, ten_nd) VALUES (?,?,?,?, 'Không', ?, ?, 'ND03', 'Phạm Thu Hà')",
                (ma, ma_cd, ma_dot, ngay_khai.isoformat(),
                 "Mắc bệnh thuộc diện miễn (giả lập)" if kl == "MIEN" else "Không", kl))
        if ket_luan is None:
            return ma
        diem = [self.r.randint(1, diem_max) for _ in CHITIEUSK]
        diem[0] = diem_max  # để phân loại = điểm lớn nhất
        for (ct, _), d in zip(CHITIEUSK, diem):
            self.ex("INSERT INTO CT_PHIEUSUCKHOE VALUES (?,?,?,NULL,'BS. Khám tuyển (giả lập)')", (ma, ct, d))
        self.ex("UPDATE PHIEUSUCKHOE SET chieu_cao=?, can_nang=?, vong_nguc=?, mach=?, huyet_ap=?, "
                "phan_loai_sk=?, ngay_ket_luan=?, nguoi_ket_luan=?, ket_qua_cls='Bình thường', kq_phuc_tra=? "
                "WHERE ma_phieu=?",
                (self.r.randint(160, 180), round(self.r.uniform(52, 72), 1), self.r.randint(80, 92),
                 self.r.randint(68, 84), "120/80", max(diem), ket_luan.isoformat(),
                 "Chủ tịch HĐKSK khu vực (giả lập)", phuc_tra, ma))
        if chot:
            self.ex("UPDATE PHIEUSUCKHOE SET da_chot=1, ma_kiem_tra=? WHERE ma_phieu=?",
                    (core.ma_kiem_tra_psk(self.c, ma), ma))
        return ma

    def xet_duyet(self, ma_cd, ma_dot, **kw):
        self.n_xd += 1
        ma = f"XD{self.n_xd:05d}"
        cho_phep = {"ma_th", "de_nghi_hd", "so_qd_th_mien", "ngay_xet", "du_dieu_kien", "dien_goi",
                    "so_qd_ds_tinh", "tt_tam_hoan", "tt_xet_duyet"}
        if not set(kw) <= cho_phep:
            raise ValueError(f"Cột không hợp lệ: {set(kw) - cho_phep}")
        cols = {"ma_xd": ma, "ma_cd": ma_cd, "ma_dot": ma_dot, "ma_nd": "ND02", "ten_nd": "Trần Thị Bình", **kw}
        self.ex(f"INSERT INTO XETDUYET ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                tuple(cols.values()))
        if kw.get("tt_xet_duyet"):
            self.ex("UPDATE XETDUYET SET ma_kiem_tra=? WHERE ma_xd=?", (core.ma_kiem_tra_xd(self.c, ma), ma))
        return ma

    def lenh(self, ma_cd, ma_dot, nam, ngay_ky: date, co_mat: date, kq="DA_GIAO", thay=None):
        self.n_lenh[nam] = self.n_lenh.get(nam, 0) + 1
        so = f"LG{nam}-{self.n_lenh[nam]:03d}"
        self.ex("INSERT INTO LENHGOI VALUES (?,?,?,?,?,?,?,?,?,?,?,1,'ND01','Nguyễn Văn An')",
                (so, ma_cd, ma_dot, thay, ngay_ky.isoformat(), CHU_TICH, f"{co_mat} 07:00:00",
                 "Sân vận động xã", co_mat.isoformat(), DON_VI, kq))
        return so

    # ------------------------------------------------------------ các đợt đã xong
    def dot_da_xong(self, ma_dot, nam, so_nguoi, so_du_phong, tra_ve: bool):
        """Đợt đã hoàn thành bước 1 – 9. Trả về danh sách (ma_cd) đã nhập ngũ và người còn lại."""
        giao = date(nam, 2, 20)
        ds = []
        for _ in range(so_nguoi + so_du_phong):
            ns = self.ngay(self.r.randint(nam - 23, nam - 19))
            ma = self.cong_dan(ns, "DA_DK")
            self.dang_ky(ma, ns, kl_chinh_tri="DAT", ngay_nhan_xet=f"{nam - 1}-11-28")
            ds.append(ma)
        for i, ma in enumerate(ds):
            self.giay("SO_TUYEN", ma, ma_dot, date(nam - 1, 9, 25), date(nam - 1, 10, 15))
            self.giay("KHAM_SK", ma, ma_dot, date(nam - 1, 10, 25), date(nam - 1, 11, 20))
            ve = tra_ve and i == 0
            self.phieu(ma, ma_dot, date(nam - 1, 10, 15), ket_luan=date(nam - 1, 11, 20),
                       phuc_tra=("TRA_VE" if ve else "DAT") if i < so_nguoi else None)
            self.xet_duyet(ma, ma_dot, ngay_xet=f"{nam - 1}-12-25", du_dieu_kien=1,
                           tt_xet_duyet="TINH_PD", so_qd_ds_tinh=f"DS-{nam}/QĐ",
                           dien_goi="CHINH_THUC" if i < so_nguoi else "DU_PHONG")
        nhap_ngu, con_lai = [], []
        lenh_ve = None
        for i, ma in enumerate(ds[:so_nguoi]):
            ve = tra_ve and i == 0
            so = self.lenh(ma, ma_dot, nam, date(nam, 1, 20), giao, kq="TRA_VE" if ve else "DA_GIAO")
            (con_lai if ve else nhap_ngu).append(ma)
            if ve:
                lenh_ve = so
        du_phong = ds[so_nguoi:]
        if lenh_ve and du_phong:
            bu = du_phong.pop(0)
            self.lenh(bu, ma_dot, nam, date(nam, 3, 1), date(nam, 3, 20), thay=lenh_ve)
            nhap_ngu.append(bu)
        con_lai += du_phong
        for ma in nhap_ngu:
            self.ex("UPDATE CONGDAN SET tinh_trang='DA_NHAP_NGU', nam_nhap_ngu=?, don_vi_nhap_ngu=? "
                    "WHERE ma_cd=?", (nam, DON_VI, ma))
        return con_lai

    # ------------------------------------------------------------ đợt 2027 (bước 3 – 4)
    def dot_2027(self, chuyen_tu_2026: list[str]):
        ma_dot = "DOT2027"
        pipeline = list(chuyen_tu_2026)
        while len(pipeline) < 86:
            ns = self.ngay(self.r.randint(2002, 2008))
            if not core.trong_do_tuoi_goi(ns, "12/12", "2027-02-20"):
                continue
            ma = self.cong_dan(ns, "DA_DK")
            self.dang_ky(ma, ns)
            pipeline.append(ma)
        self.r.shuffle(pipeline)
        so_tuyen_ky, so_tuyen_co_mat = date(2026, 9, 25), date(2026, 10, 15)
        # 2 người vắng sơ tuyển (VANG_TT), 84 có phiếu: 77 đạt, 3 diện miễn, 4 không đạt
        vang, co_phieu = pipeline[:2], pipeline[2:]
        for ma in vang:
            self.giay("SO_TUYEN", ma, ma_dot, so_tuyen_ky, so_tuyen_co_mat, co_mat_flag=0)
        dat = co_phieu[:77]
        for i, ma in enumerate(co_phieu):
            self.giay("SO_TUYEN", ma, ma_dot, so_tuyen_ky, so_tuyen_co_mat)
            kl = "DAT" if i < 77 else ("MIEN" if i < 80 else "KHONG_DAT")
            if kl != "DAT":
                self.phieu(ma, ma_dot, so_tuyen_co_mat, kl=kl)
        # Bước 3: 77 giấy khám; 58 có kết quả (50 đã chốt, 8 chưa chốt)
        for i, ma in enumerate(dat):
            kham = date(2026, 11, 15) + timedelta(days=i % 10)
            self.giay("KHAM_SK", ma, ma_dot, date(2026, 10, 25), kham)
            if i < 58:
                self.phieu(ma, ma_dot, so_tuyen_co_mat, ket_luan=kham + timedelta(days=self.r.randint(0, 8)),
                           diem_max=4 if i % 9 == 8 else self.r.randint(1, 3), chot=i < 50)
            else:
                self.phieu(ma, ma_dot, so_tuyen_co_mat)
        # Bước 4: kết luận chính trị cho 14 người đã chốt khám (12 đạt, 2 không đạt)
        # Kết luận chính trị chỉ có giá trị cho đợt khi xác minh trong năm khám (2026)
        da_co_kl = {r["ma_cd"] for r in self.ex("SELECT ma_cd FROM LYLICH WHERE kl_chinh_tri IS NOT NULL "
                                                "AND ngay_nhan_xet >= '2026-01-01'")}
        can = [m for m in dat[:50] if m not in da_co_kl]
        can_kl = 14 - len(da_co_kl & set(dat[:50]))
        for i, ma in enumerate(can[:max(can_kl, 0)]):
            kl = "KHONG_DAT" if i >= can_kl - 2 else "DAT"
            nx = ("Bản thân và gia đình chấp hành tốt chủ trương, chính sách, pháp luật; lý lịch rõ ràng."
                  if kl == "DAT" else "Bản thân đang bị điều tra về hành vi vi phạm pháp luật (giả lập).")
            self.ex("UPDATE LYLICH SET nhan_xet_xa=?, ngay_nhan_xet='2026-11-28', kl_chinh_tri=?, "
                    "nguoi_nhan_xet=?, ma_nd_xm='ND02' WHERE ma_cd=?", (nx, kl, TRUONG_CA, ma))
        # 1 người đang tạm vắng trong thời gian khám (TAM_VANG)
        self.ex("INSERT INTO BIENDONG (ma_cd, loai_bd, ngay_bd, noi_di_den, noi_dung, ma_nd, ten_nd) "
                "VALUES (?, 'TAM_VANG', '2026-11-20', 'Tỉnh khác (giả lập)', 'Đi làm ăn xa 4 tháng', "
                "'ND01', 'Nguyễn Văn An')", (dat[60],))

    def tam_hoan(self):
        """7 công dân tạm hoãn: 5 theo quyết định đợt 2027, 2 theo quyết định đợt 2026 (HET_TH)."""
        for i in range(7):
            ns = self.ngay(self.r.randint(2005, 2008))
            ma = self.cong_dan(ns, "TAM_HOAN", trinh_do="Đại học (đang học)", nghe="Sinh viên")
            self.dang_ky(ma, ns)
            ma_dot = "DOT2027" if i < 5 else "DOT2026"
            nam = 2026 if i < 5 else 2025
            self.ex("INSERT INTO DONTAMHOAN VALUES (?,?,?,'TH_G',?,'Hội đồng NVQS xã',?,?,'ND01','Nguyễn Văn An')",
                    (f"DTH{i + 1:04d}", ma, ma_dot, f"{nam}-10-05",
                     "Đang học đại học hệ chính quy", "Giấy xác nhận sinh viên (giả lập)"))
            self.xet_duyet(ma, ma_dot, ma_th="TH_G", de_nghi_hd="TAM_HOAN", tt_tam_hoan="TINH_QD",
                           so_qd_th_mien=f"TH-{nam}/QĐ-UBND", ngay_xet=f"{nam}-10-20")

    def ra_khoi_ds(self):
        for i in range(6):
            if i < 4:
                ns = self.ngay(self.r.randint(2004, 2007))
            else:
                ns = self.ngay(2000, 1, 3)  # quá tuổi gọi tại ngày giao quân 2027
            ma = self.cong_dan(ns, "RA_KHOI_DS")
            self.dang_ky(ma, ns)
            if i < 4:
                self.ex("INSERT INTO BIENDONG (ma_cd, loai_bd, ngay_bd, noi_di_den, noi_dung, ma_nd, ten_nd) "
                        "VALUES (?, 'CHUYEN_DI', ?, 'Phường khác (giả lập)', 'Chuyển hộ khẩu', 'ND01', 'Nguyễn Văn An')",
                        (ma, f"2026-0{i + 5}-15"))

    def sinh_2009(self, so_dang_ky: int, so_chua_dk: int):
        """Công dân đủ 17 tuổi năm 2026: đã đăng ký và còn trong diện chưa đăng ký."""
        for _ in range(so_dang_ky):
            ns = self.ngay(2009, 1, 11)
            ma = self.cong_dan(ns, "DA_DK", trinh_do="11/12", nghe="Học sinh")
            self.dang_ky(ma, ns)
        for _ in range(so_chua_dk):  # đã có giấy triệu tập đăng ký (01.02), chưa đến đăng ký (01.03)
            ma = self.cong_dan(self.ngay(2009, 1, 12), "TRONG_DIEN", trinh_do="11/12", nghe="Học sinh")
            self.n_gtt += 1
            self.ex("INSERT INTO GIAYTRIEUTAP VALUES (?, 'DANG_KY', ?, NULL, '2026-03-20', ?, "
                    "'2026-04-10 07:30:00', 'Hội trường UBND xã', NULL, 'ND01', 'Nguyễn Văn An')",
                    (f"GTT-DK-{self.n_gtt:04d}", ma, CHU_TICH))

    # ------------------------------------------------------------ tệp dân cư giả lập
    def tep_dan_cu(self, path: Path):
        rows = self.ex("SELECT so_cccd, ho_ten, ngay_sinh, ma_thon FROM CONGDAN "
                       "WHERE tinh_trang <> 'RA_KHOI_DS' ORDER BY ma_cd").fetchall()
        out = [dict(r) for r in rows[:40]]
        out[3]["ho_ten"] = out[3]["ho_ten"] + " Anh"          # lệch họ tên
        out[7]["ngay_sinh"] = "2004-01-01"                     # lệch ngày sinh
        for _ in range(6):                                     # chưa có trong hồ sơ
            ns = self.ngay(self.r.choice([2009, 2010]))
            out.append({"so_cccd": self.cccd(ns), "ho_ten": self.ho_ten(), "ngay_sinh": ns.isoformat(),
                        "ma_thon": self.r.choice(THON)[0]})
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["so_cccd", "ho_ten", "ngay_sinh", "ma_thon"])
            w.writeheader()
            w.writerows(out)

    def run(self):
        self.danh_muc()
        self.dot_da_xong("DOT2025", 2025, so_nguoi=9, so_du_phong=0, tra_ve=False)
        con_lai = self.dot_da_xong("DOT2026", 2026, so_nguoi=10, so_du_phong=2, tra_ve=True)
        self.dot_2027(con_lai)
        self.tam_hoan()
        self.ra_khoi_ds()
        self.sinh_2009(so_dang_ky=13, so_chua_dk=7)
        self.c.commit()


def seed(path=None, csv_path: Path | None = None):
    if Path(path or core.db_path()).exists():
        raise FileExistsError(path or core.db_path())
    core.master_secret()
    conn = core.init_db(path)
    s = Seeder(conn)
    s.run()
    if csv_path:
        s.tep_dan_cu(csv_path)
    return conn


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Tạo DB giả lập mới, giữ an toàn DB hiện có.")
    parser.add_argument("--db", type=Path, default=core.db_path())
    args = parser.parse_args()
    try:
        conn = seed(args.db)
    except FileExistsError:
        parser.exit(2, f"DB đã tồn tại: {args.db}. Mở lại bằng python app.py.\n")
    tong = conn.execute("SELECT tinh_trang, COUNT(*) n FROM CONGDAN GROUP BY tinh_trang").fetchall()
    print(f"Đã tạo {args.db.resolve()}")
    print(", ".join(f"{r['tinh_trang']}={r['n']}" for r in tong),
          "| tổng", sum(r["n"] for r in tong))


if __name__ == "__main__":
    main()
