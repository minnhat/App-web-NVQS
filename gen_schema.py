"""Sinh lược đồ schema.sql (B01 – B23) từ thiết kế CSDL lần 2 và ISR.

Nguồn: từ điển dữ liệu mục 3.3 (B01 – B14), Bảng 4.10 (trường kiểm soát),
mục 4.3.5 (B15 – B20), chương 6 (B21 – B23, trường co_mat).
Kiểu dữ liệu giữ như thiết kế (SQL Server); SQLite chấp nhận các tên kiểu này.

Chạy:  python gen_schema.py   → ghi đè schema.sql
"""
from pathlib import Path

# Ràng buộc dùng lại
CCCD_12 = "CHECK (length({c}) = 12 AND {c} NOT GLOB '*[^0-9]*')"


def col(name, typ, constraint=""):
    return (name, typ, constraint)


# (mã bảng, tên bảng, ý nghĩa, [cột], [ràng buộc mức bảng])
TABLES = [
    ("B01", "THON", "Thôn, tổ dân phố", [
        col("ma_thon", "CHAR(10)", "NOT NULL PRIMARY KEY"),
        col("ten_thon", "NVARCHAR(100)", "NOT NULL UNIQUE"),
    ], []),
    ("B02", "DOTTUYENQUAN", "Đợt tuyển quân", [
        col("ma_dot", "CHAR(10)", "NOT NULL PRIMARY KEY"),
        col("nam_tuyen_quan", "SMALLINT", "NOT NULL UNIQUE"),
        col("chi_tieu", "SMALLINT", "NOT NULL CHECK (chi_tieu > 0)"),
        col("so_qd_chi_tieu", "CHAR(20)", "NULL"),
        col("ngay_kham_tu", "DATE", "NULL"),
        col("ngay_kham_den", "DATE", "NULL"),
        col("ngay_giao_quan", "DATE", "NULL"),
    ], ["CHECK (ngay_kham_den IS NULL OR ngay_kham_tu IS NULL OR ngay_kham_den >= ngay_kham_tu)"]),
    ("B03", "TRUONGHOP", "Trường hợp miễn, tạm hoãn", [
        col("ma_th", "CHAR(10)", "NOT NULL PRIMARY KEY"),
        col("loai_th", "CHAR(10)", "NOT NULL CHECK (loai_th IN ('KHONG_DK','MIEN_DK','TAM_HOAN','MIEN_GOI'))"),
        col("can_cu", "NVARCHAR(60)", "NOT NULL"),
        col("noi_dung", "NVARCHAR(300)", "NOT NULL"),
    ], []),
    ("B04", "CHITIEUSK", "Chỉ tiêu sức khỏe", [
        col("ma_ctsk", "CHAR(5)", "NOT NULL PRIMARY KEY"),
        col("ten_ctsk", "NVARCHAR(60)", "NOT NULL UNIQUE"),
    ], []),
    ("B05", "CONGDAN", "Công dân", [
        col("ma_cd", "CHAR(12)", "NOT NULL PRIMARY KEY"),
        col("so_cccd", "CHAR(12)", "NOT NULL UNIQUE " + CCCD_12.format(c="so_cccd")),
        col("ho_ten", "NVARCHAR(60)", "NOT NULL"),
        col("ngay_sinh", "DATE", "NOT NULL"),
        col("gioi_tinh", "CHAR(3)", "NOT NULL CHECK (gioi_tinh IN ('Nam','Nu'))"),
        col("quoc_tich", "NVARCHAR(30)", "NOT NULL"),
        col("que_quan", "NVARCHAR(150)", "NULL"),
        col("noi_thuong_tru", "NVARCHAR(150)", "NOT NULL"),
        col("ngay_cap", "DATE", "NULL"),
        col("noi_cap", "NVARCHAR(100)", "NULL"),
        col("nghe_nghiep", "NVARCHAR(60)", "NULL"),
        col("trinh_do_vh", "NVARCHAR(30)", "NULL"),
        col("ma_thon", "CHAR(10)", "NOT NULL REFERENCES THON(ma_thon)"),
        col("tinh_trang", "CHAR(12)", "NOT NULL CHECK (tinh_trang IN "
            "('TRONG_DIEN','DA_DK','TAM_HOAN','MIEN','DU_DK','DA_NHAP_NGU','RA_KHOI_DS'))"),
        col("nam_nhap_ngu", "SMALLINT", "NULL"),
        col("don_vi_nhap_ngu", "NVARCHAR(100)", "NULL"),
    ], []),
    ("B06", "GIAYTRIEUTAP", "Giấy triệu tập", [
        col("so_giay", "CHAR(20)", "NOT NULL PRIMARY KEY"),
        col("loai_giay", "CHAR(10)", "NOT NULL CHECK (loai_giay IN ('DANG_KY','SO_TUYEN','KHAM_SK'))"),
        col("ma_cd", "CHAR(12)", "NOT NULL REFERENCES CONGDAN(ma_cd)"),
        col("ma_dot", "CHAR(10)", "NULL REFERENCES DOTTUYENQUAN(ma_dot)"),
        col("ngay_ky", "DATE", "NOT NULL"),
        col("nguoi_ky", "NVARCHAR(60)", "NOT NULL"),
        col("thoi_gian_co_mat", "DATETIME", "NOT NULL"),
        col("dia_diem", "NVARCHAR(150)", "NOT NULL"),
        col("co_mat", "BIT", "NULL CHECK (co_mat IN (0,1))"),
        col("ma_nd", "CHAR(10)", "NOT NULL"),
        col("ten_nd", "NVARCHAR(50)", "NOT NULL"),
    ], [
        "UNIQUE (ma_cd, ma_dot, loai_giay)",
        # KS09: giao trước ít nhất 15 ngày (khoản 3 Điều 40)
        "CHECK (COALESCE(julianday(date(thoi_gian_co_mat)) - julianday(ngay_ky), -1) >= 15)",
    ]),
    ("B07", "LYLICH", "Lý lịch nghĩa vụ quân sự", [
        col("ma_ll", "CHAR(12)", "NOT NULL PRIMARY KEY"),
        col("ma_cd", "CHAR(12)", "NOT NULL UNIQUE REFERENCES CONGDAN(ma_cd)"),
        col("ngay_khai", "DATE", "NOT NULL"),
        col("dan_toc", "NVARCHAR(30)", "NOT NULL"),
        col("ton_giao", "NVARCHAR(30)", "NULL"),
        col("noi_o_hien_tai", "NVARCHAR(150)", "NULL"),
        col("thanh_phan_gd", "NVARCHAR(50)", "NULL"),
        col("nganh_dao_tao", "NVARCHAR(100)", "NULL"),
        col("ngay_vao_dang", "DATE", "NULL"),
        col("ngay_vao_doan", "DATE", "NULL"),
        col("khen_thuong", "NVARCHAR(200)", "NULL"),
        col("ky_luat", "NVARCHAR(200)", "NULL"),
        col("noi_lam_viec", "NVARCHAR(150)", "NULL"),
        col("qua_trinh_ban_than", "NVARCHAR(1000)", "NULL"),
        col("nhan_xet_xa", "NVARCHAR(500)", "NULL"),
        col("ngay_nhan_xet", "DATE", "NULL"),
        col("kl_chinh_tri", "CHAR(8)", "NULL CHECK (kl_chinh_tri IN ('DAT','KHONG_DAT'))"),
        col("nguoi_nhan_xet", "NVARCHAR(50)", "NULL"),
        col("ma_nd_xm", "CHAR(10)", "NULL"),
        col("ma_nd", "CHAR(10)", "NOT NULL"),
        col("ten_nd", "NVARCHAR(50)", "NOT NULL"),
    ], [
        # KS07: có kết luận chính trị thì bắt buộc nhận xét mục IV và người ký
        "CHECK (kl_chinh_tri IS NULL OR (nhan_xet_xa IS NOT NULL AND nhan_xet_xa <> '' "
        "AND nguoi_nhan_xet IS NOT NULL AND nguoi_nhan_xet <> '' AND ma_nd_xm IS NOT NULL))",
    ]),
    ("B07.1", "CT_LYLICH", "Chi tiết lý lịch (thân nhân)", [
        col("ma_ll", "CHAR(12)", "NOT NULL REFERENCES LYLICH(ma_ll)"),
        col("stt", "TINYINT", "NOT NULL"),
        col("ho_ten_tn", "NVARCHAR(60)", "NOT NULL"),
        col("quan_he", "NVARCHAR(20)", "NOT NULL"),
        col("nam_sinh_tn", "SMALLINT", "NULL"),
        col("nghe_nghiep_tn", "NVARCHAR(60)", "NULL"),
        col("tinh_hinh_kt_ct", "NVARCHAR(300)", "NULL"),
    ], ["PRIMARY KEY (ma_ll, stt)"]),
    ("B08", "GIAYCHUNGNHAN", "Giấy chứng nhận đăng ký NVQS", [
        col("so_gcn", "CHAR(20)", "NOT NULL PRIMARY KEY"),
        col("ma_cd", "CHAR(12)", "NOT NULL UNIQUE REFERENCES CONGDAN(ma_cd)"),
        col("ngay_dang_ky", "DATE", "NOT NULL"),
        col("noi_dang_ky", "NVARCHAR(100)", "NOT NULL"),
        col("ngay_cap", "DATE", "NOT NULL"),
        col("nguoi_ky", "NVARCHAR(60)", "NOT NULL"),
        col("ma_nd", "CHAR(10)", "NOT NULL"),
        col("ten_nd", "NVARCHAR(50)", "NOT NULL"),
    ], []),
    ("B09", "BIENDONG", "Biến động đăng ký NVQS", [
        col("ma_bd", "INTEGER", "NOT NULL PRIMARY KEY AUTOINCREMENT"),
        col("ma_cd", "CHAR(12)", "NOT NULL REFERENCES CONGDAN(ma_cd)"),
        col("loai_bd", "CHAR(10)", "NOT NULL CHECK (loai_bd IN ('BO_SUNG','CHUYEN_DI','CHUYEN_DEN','TAM_VANG'))"),
        col("ngay_bd", "DATE", "NOT NULL"),
        col("noi_di_den", "NVARCHAR(150)", "NULL"),
        col("noi_dung", "NVARCHAR(300)", "NULL"),
        col("ma_nd", "CHAR(10)", "NOT NULL"),
        col("ten_nd", "NVARCHAR(50)", "NOT NULL"),
    ], []),
    ("B10", "DONTAMHOAN", "Đơn xin tạm hoãn", [
        col("ma_don", "CHAR(12)", "NOT NULL PRIMARY KEY"),
        col("ma_cd", "CHAR(12)", "NOT NULL REFERENCES CONGDAN(ma_cd)"),
        col("ma_dot", "CHAR(10)", "NOT NULL REFERENCES DOTTUYENQUAN(ma_dot)"),
        col("ma_th", "CHAR(10)", "NOT NULL REFERENCES TRUONGHOP(ma_th)"),
        col("ngay_don", "DATE", "NOT NULL"),
        col("kinh_gui", "NVARCHAR(100)", "NOT NULL"),
        col("ly_do", "NVARCHAR(500)", "NOT NULL"),
        # KS05: đơn tạm hoãn bắt buộc có giấy tờ chứng minh
        col("giay_to_kem", "NVARCHAR(300)", "NULL CHECK (giay_to_kem IS NULL OR giay_to_kem <> '')"),
        col("ma_nd", "CHAR(10)", "NOT NULL"),
        col("ten_nd", "NVARCHAR(50)", "NOT NULL"),
    ], []),
    ("B11", "DONTINHNGUYEN", "Đơn tình nguyện", [
        col("ma_don", "CHAR(12)", "NOT NULL PRIMARY KEY"),
        col("ma_cd", "CHAR(12)", "NOT NULL REFERENCES CONGDAN(ma_cd)"),
        col("ma_dot", "CHAR(10)", "NOT NULL REFERENCES DOTTUYENQUAN(ma_dot)"),
        col("ngay_don", "DATE", "NOT NULL"),
        col("kinh_gui", "NVARCHAR(100)", "NOT NULL"),
        col("tinh_trang_sk", "NVARCHAR(100)", "NULL"),
        col("hoan_canh", "NVARCHAR(500)", "NULL"),
        col("ma_nd", "CHAR(10)", "NOT NULL"),
        col("ten_nd", "NVARCHAR(50)", "NOT NULL"),
    ], []),
    ("B12", "PHIEUSUCKHOE", "Phiếu sức khỏe NVQS", [
        col("ma_phieu", "CHAR(12)", "NOT NULL PRIMARY KEY"),
        col("ma_cd", "CHAR(12)", "NOT NULL REFERENCES CONGDAN(ma_cd)"),
        col("ma_dot", "CHAR(10)", "NOT NULL REFERENCES DOTTUYENQUAN(ma_dot)"),
        col("ngay_khai", "DATE", "NOT NULL"),
        col("tien_su_gd", "NVARCHAR(300)", "NULL"),
        col("tien_su_bt", "NVARCHAR(300)", "NULL"),
        col("kl_so_tuyen", "CHAR(10)", "NULL CHECK (kl_so_tuyen IN ('DAT','KHONG_DAT','MIEN'))"),
        col("ket_qua_cls", "NVARCHAR(1000)", "NULL"),
        col("chieu_cao", "SMALLINT", "NULL CHECK (chieu_cao BETWEEN 100 AND 250)"),
        col("can_nang", "DECIMAL(4,1)", "NULL CHECK (can_nang > 0)"),
        col("vong_nguc", "SMALLINT", "NULL"),
        col("mach", "SMALLINT", "NULL"),
        col("huyet_ap", "CHAR(7)", "NULL"),
        col("phan_loai_sk", "TINYINT", "NULL CHECK (phan_loai_sk BETWEEN 1 AND 6)"),
        col("ngay_ket_luan", "DATE", "NULL"),
        col("nguoi_ket_luan", "NVARCHAR(60)", "NULL"),
        col("kq_phuc_tra", "CHAR(8)", "NULL CHECK (kq_phuc_tra IN ('DAT','TRA_VE'))"),
        col("da_chot", "BIT", "NOT NULL DEFAULT 0 CHECK (da_chot IN (0,1))"),
        col("ma_kiem_tra", "CHAR(64)", "NULL"),
        col("ma_nd", "CHAR(10)", "NOT NULL"),
        col("ten_nd", "NVARCHAR(50)", "NOT NULL"),
    ], ["UNIQUE (ma_cd, ma_dot)"]),
    ("B12.1", "CT_PHIEUSUCKHOE", "Chi tiết phiếu sức khỏe", [
        col("ma_phieu", "CHAR(12)", "NOT NULL REFERENCES PHIEUSUCKHOE(ma_phieu)"),
        col("ma_ctsk", "CHAR(5)", "NOT NULL REFERENCES CHITIEUSK(ma_ctsk)"),
        col("diem", "TINYINT", "NOT NULL CHECK (diem BETWEEN 1 AND 6)"),
        col("ly_do", "NVARCHAR(200)", "NULL"),
        col("nguoi_kham", "NVARCHAR(60)", "NOT NULL"),
    ], ["PRIMARY KEY (ma_phieu, ma_ctsk)"]),
    ("B13", "XETDUYET", "Kết quả xét duyệt nhập ngũ", [
        col("ma_xd", "CHAR(12)", "NOT NULL PRIMARY KEY"),
        col("ma_cd", "CHAR(12)", "NOT NULL REFERENCES CONGDAN(ma_cd)"),
        col("ma_dot", "CHAR(10)", "NOT NULL REFERENCES DOTTUYENQUAN(ma_dot)"),
        col("ma_th", "CHAR(10)", "NULL REFERENCES TRUONGHOP(ma_th)"),
        col("de_nghi_hd", "CHAR(8)", "NULL CHECK (de_nghi_hd IN ('TAM_HOAN','MIEN'))"),
        col("so_qd_th_mien", "CHAR(20)", "NULL"),
        col("ngay_xet", "DATE", "NULL"),
        col("du_dieu_kien", "BIT", "NULL CHECK (du_dieu_kien IN (0,1))"),
        col("ly_do_khong_du", "NVARCHAR(300)", "NULL"),
        col("dien_goi", "CHAR(9)", "NULL CHECK (dien_goi IN ('CHINH_THUC','DU_PHONG'))"),
        col("so_qd_ds_tinh", "CHAR(20)", "NULL"),
        col("tt_tam_hoan", "CHAR(10)", "NULL CHECK (tt_tam_hoan IN ('HD_DE_NGHI','TINH_QD'))"),
        col("tt_xet_duyet", "CHAR(12)", "NULL CHECK (tt_xet_duyet IN ('DU_THAO','HD_THONG_QUA','TINH_PD'))"),
        col("ma_kiem_tra", "CHAR(64)", "NULL"),
        col("ma_nd", "CHAR(10)", "NOT NULL"),
        col("ten_nd", "NVARCHAR(50)", "NOT NULL"),
    ], [
        "UNIQUE (ma_cd, ma_dot)",
        # KS05: quyết định cấp tỉnh phải có đề nghị và số quyết định
        "CHECK (tt_tam_hoan IS NULL OR tt_tam_hoan = 'HD_DE_NGHI' OR "
        "(de_nghi_hd IS NOT NULL AND so_qd_th_mien IS NOT NULL AND so_qd_th_mien <> ''))",
        "CHECK (dien_goi IS NULL OR du_dieu_kien = 1)",
    ]),
    ("B14", "LENHGOI", "Lệnh gọi nhập ngũ", [
        col("so_lenh", "CHAR(20)", "NOT NULL PRIMARY KEY"),
        col("ma_cd", "CHAR(12)", "NOT NULL REFERENCES CONGDAN(ma_cd)"),
        col("ma_dot", "CHAR(10)", "NOT NULL REFERENCES DOTTUYENQUAN(ma_dot)"),
        col("so_lenh_thay", "CHAR(20)", "NULL UNIQUE REFERENCES LENHGOI(so_lenh)"),
        col("ngay_ky", "DATE", "NOT NULL"),
        col("nguoi_ky", "NVARCHAR(60)", "NOT NULL"),
        col("thoi_gian_co_mat", "DATETIME", "NOT NULL"),
        col("dia_diem", "NVARCHAR(150)", "NOT NULL"),
        col("ngay_giao_nhan", "DATE", "NULL"),
        col("don_vi_nhan", "NVARCHAR(100)", "NULL"),
        col("kq_giao_nhan", "CHAR(8)", "NULL CHECK (kq_giao_nhan IN ('DA_GIAO','VANG','TRA_VE'))"),
        col("co_mat", "BIT", "NULL CHECK (co_mat IN (0,1))"),
        col("ma_nd", "CHAR(10)", "NOT NULL"),
        col("ten_nd", "NVARCHAR(50)", "NOT NULL"),
    ], [
        "UNIQUE (ma_cd, ma_dot, so_lenh_thay)",
        # KS09: lệnh gọi giao trước ít nhất 15 ngày (khoản 6 Điều 34)
        "CHECK (COALESCE(julianday(date(thoi_gian_co_mat)) - julianday(ngay_ky), -1) >= 15)",
    ]),
    ("B15", "NHOMNGUOIDUNG", "Nhóm người dùng", [
        col("ma_nhom", "CHAR(10)", "NOT NULL PRIMARY KEY"),
        col("ten_nhom", "NVARCHAR(50)", "NOT NULL UNIQUE"),
        col("mota", "NVARCHAR(200)", "NULL"),
    ], []),
    ("B16", "NGUOIDUNG", "Người dùng", [
        col("ma_nd", "CHAR(10)", "NOT NULL PRIMARY KEY"),
        col("ten_nd", "NVARCHAR(50)", "NOT NULL"),
        col("tendangnhap", "VARCHAR(30)", "NOT NULL UNIQUE"),
        # Thiết kế ghi CHAR(64); băm PBKDF2 có muối dài hơn 64 ký tự (xem BAO_CAO_HOAN_THANH)
        col("matkhau", "VARCHAR(200)", "NOT NULL"),
        col("sdt", "VARCHAR(15)", "NOT NULL"),
        col("chucvu", "NVARCHAR(50)", "NOT NULL"),
        col("tinhtrang", "NVARCHAR(20)", "NOT NULL CHECK (tinhtrang IN ('Hoạt động','Khóa'))"),
        col("solansai", "TINYINT", "NOT NULL DEFAULT 0 CHECK (solansai BETWEEN 0 AND 5)"),
        col("tg_khoa", "DATETIME", "NULL"),
        col("ngaydoimk", "DATETIME", "NULL"),
        col("ma_nhom", "CHAR(10)", "NOT NULL REFERENCES NHOMNGUOIDUNG(ma_nhom)"),
    ], []),
    ("B17", "QUYEN", "Quyền", [
        col("ma_quyen", "CHAR(10)", "NOT NULL PRIMARY KEY"),
        col("ten_quyen", "NVARCHAR(100)", "NOT NULL"),
        col("mota", "NVARCHAR(200)", "NULL"),
    ], []),
    ("B18", "PHANQUYEN", "Phân quyền", [
        col("ma_nhom", "CHAR(10)", "NOT NULL REFERENCES NHOMNGUOIDUNG(ma_nhom)"),
        col("ma_quyen", "CHAR(10)", "NOT NULL REFERENCES QUYEN(ma_quyen)"),
    ], ["PRIMARY KEY (ma_nhom, ma_quyen)"]),
    ("B19", "NHATKY_DANGNHAP", "Nhật ký đăng nhập", [
        col("ma_dangnhap", "CHAR(15)", "NOT NULL PRIMARY KEY"),
        col("ma_nd", "CHAR(10)", "NOT NULL REFERENCES NGUOIDUNG(ma_nd)"),
        col("tg_dangnhap", "DATETIME", "NOT NULL"),
        col("tg_dangxuat", "DATETIME", "NULL"),
        col("ketqua", "NVARCHAR(20)", "NOT NULL CHECK (ketqua IN ('Thành công','Thất bại'))"),
        col("diachi_ip", "VARCHAR(45)", "NOT NULL"),
    ], []),
    ("B20", "NHATKY_HOATDONG", "Nhật ký hoạt động", [
        col("ma_hoatdong", "CHAR(15)", "NOT NULL PRIMARY KEY"),
        col("ma_nd", "CHAR(10)", "NOT NULL REFERENCES NGUOIDUNG(ma_nd)"),
        col("tg_thuchien", "DATETIME", "NOT NULL"),
        col("hanhdong", "NVARCHAR(20)", "NOT NULL"),
        col("bang_tacdong", "VARCHAR(50)", "NOT NULL"),
        col("noidung", "NVARCHAR(500)", "NOT NULL"),
    ], []),
    ("B21", "DOICHIEU", "Đối chiếu nguồn", [
        col("ma_dc", "INTEGER", "NOT NULL PRIMARY KEY AUTOINCREMENT"),
        col("dot_nhap", "CHAR(14)", "NOT NULL"),
        col("so_cccd", "CHAR(12)", "NOT NULL"),
        col("ho_ten", "NVARCHAR(60)", "NOT NULL"),
        col("ngay_sinh", "DATE", "NOT NULL"),
        col("ma_thon", "CHAR(10)", "NULL REFERENCES THON(ma_thon)"),
        col("ma_cd", "CHAR(12)", "NULL REFERENCES CONGDAN(ma_cd)"),
        col("ket_qua", "CHAR(6)", "NOT NULL CHECK (ket_qua IN ('KHOP','MOI','LECH'))"),
        col("ma_nd", "CHAR(10)", "NOT NULL"),
    ], []),
    ("B22", "CANHBAO", "Cảnh báo", [
        col("ma_cb", "INTEGER", "NOT NULL PRIMARY KEY AUTOINCREMENT"),
        col("ma_cd", "CHAR(12)", "NULL REFERENCES CONGDAN(ma_cd)"),
        col("loai_cb", "CHAR(10)", "NOT NULL CHECK (loai_cb IN "
            "('CHUA_DK','HET_TH','TAM_VANG','VANG_TT','CHUA_CT','CHI_TIEU','TRA_VE'))"),
        col("noi_dung", "NVARCHAR(300)", "NOT NULL"),
        col("ngay_phat_sinh", "DATE", "NOT NULL"),
        col("trang_thai", "CHAR(5)", "NOT NULL CHECK (trang_thai IN ('MO','DA_XL'))"),
        col("ma_nd_xl", "CHAR(10)", "NULL"),
        col("ngay_xl", "DATE", "NULL"),
    ], []),
    ("B23", "XACMINH", "Xác minh", [
        col("ma_xm", "INTEGER", "NOT NULL PRIMARY KEY AUTOINCREMENT"),
        col("ma_cd", "CHAR(12)", "NOT NULL REFERENCES CONGDAN(ma_cd)"),
        col("ma_cb", "INTEGER", "NULL REFERENCES CANHBAO(ma_cb)"),
        col("noi_dung_xm", "NVARCHAR(300)", "NOT NULL"),
        col("nguoi_thuc_hien", "NVARCHAR(60)", "NOT NULL"),
        col("han_xm", "DATE", "NOT NULL"),
        col("ket_qua_xm", "NVARCHAR(300)", "NULL"),
        col("ngay_bc", "DATE", "NULL"),
        col("trang_thai", "CHAR(5)", "NOT NULL CHECK (trang_thai IN ('GIAO','DA_BC'))"),
        col("ma_nd", "CHAR(10)", "NOT NULL"),
    ], []),
]

# Ràng buộc bổ sung không biểu diễn được bằng CHECK cột (mục 4.3.2)
EXTRA = """
-- KS09: SQLite coi NULL là khác nhau trong UNIQUE; bổ sung chỉ mục cho trường hợp NULL
CREATE UNIQUE INDEX ux_gtt_dangky ON GIAYTRIEUTAP(ma_cd, loai_giay) WHERE ma_dot IS NULL;
CREATE UNIQUE INDEX ux_lenh_chinhthuc ON LENHGOI(ma_cd, ma_dot) WHERE so_lenh_thay IS NULL;

-- KS10: so_lenh_thay chỉ trỏ tới lệnh có kq_giao_nhan = TRA_VE (thêm và sửa)
CREATE TRIGGER trg_lenhgoi_bu_doi BEFORE INSERT ON LENHGOI
WHEN NEW.so_lenh_thay IS NOT NULL
 AND COALESCE((SELECT kq_giao_nhan FROM LENHGOI WHERE so_lenh = NEW.so_lenh_thay), '') <> 'TRA_VE'
BEGIN
  SELECT RAISE(ABORT, 'KS10: chỉ bù đổi cho lệnh có kết quả TRA_VE');
END;
CREATE TRIGGER trg_lenhgoi_bu_doi_upd BEFORE UPDATE OF so_lenh_thay ON LENHGOI
WHEN NEW.so_lenh_thay IS NOT NULL
 AND COALESCE((SELECT kq_giao_nhan FROM LENHGOI WHERE so_lenh = NEW.so_lenh_thay), '') <> 'TRA_VE'
BEGIN
  SELECT RAISE(ABORT, 'KS10: chỉ bù đổi cho lệnh có kết quả TRA_VE');
END;

-- KS08: du_dieu_kien = 1 chỉ khi kết luận chính trị DAT và kết quả khám đã chốt
CREATE TRIGGER trg_xetduyet_ins BEFORE INSERT ON XETDUYET
WHEN NEW.du_dieu_kien = 1 AND (
  COALESCE((SELECT kl_chinh_tri FROM LYLICH WHERE ma_cd = NEW.ma_cd), '') <> 'DAT'
  OR COALESCE((SELECT da_chot FROM PHIEUSUCKHOE WHERE ma_cd = NEW.ma_cd AND ma_dot = NEW.ma_dot), 0) <> 1)
BEGIN
  SELECT RAISE(ABORT, 'KS08: chưa đủ kết luận chính trị DAT và kết quả khám đã chốt');
END;
CREATE TRIGGER trg_xetduyet_upd BEFORE UPDATE OF du_dieu_kien, ma_cd, ma_dot ON XETDUYET
WHEN NEW.du_dieu_kien = 1 AND (
  COALESCE((SELECT kl_chinh_tri FROM LYLICH WHERE ma_cd = NEW.ma_cd), '') <> 'DAT'
  OR COALESCE((SELECT da_chot FROM PHIEUSUCKHOE WHERE ma_cd = NEW.ma_cd AND ma_dot = NEW.ma_dot), 0) <> 1)
BEGIN
  SELECT RAISE(ABORT, 'KS08: chưa đủ kết luận chính trị DAT và kết quả khám đã chốt');
END;

-- KS06: kết quả khám đã chốt thì không sửa, không bỏ chốt, không xóa chi tiết
CREATE TRIGGER trg_phieusk_chot BEFORE UPDATE OF
  ma_cd, ma_dot, kl_so_tuyen, phan_loai_sk, chieu_cao, can_nang, vong_nguc, mach, huyet_ap,
  ngay_ket_luan, nguoi_ket_luan, ket_qua_cls, da_chot
ON PHIEUSUCKHOE WHEN OLD.da_chot = 1
BEGIN
  SELECT RAISE(ABORT, 'KS06: kết quả khám đã chốt, không được sửa');
END;
CREATE TRIGGER trg_phieusk_xoa BEFORE DELETE ON PHIEUSUCKHOE WHEN OLD.da_chot = 1
BEGIN
  SELECT RAISE(ABORT, 'KS06: kết quả khám đã chốt, không được xóa');
END;
CREATE TRIGGER trg_ctpsk_chot_upd BEFORE UPDATE ON CT_PHIEUSUCKHOE
WHEN (SELECT da_chot FROM PHIEUSUCKHOE WHERE ma_phieu = OLD.ma_phieu) = 1
  OR (SELECT da_chot FROM PHIEUSUCKHOE WHERE ma_phieu = NEW.ma_phieu) = 1
BEGIN
  SELECT RAISE(ABORT, 'KS06: kết quả khám đã chốt, không được sửa');
END;
CREATE TRIGGER trg_ctpsk_chot_ins BEFORE INSERT ON CT_PHIEUSUCKHOE
WHEN (SELECT da_chot FROM PHIEUSUCKHOE WHERE ma_phieu = NEW.ma_phieu) = 1
BEGIN
  SELECT RAISE(ABORT, 'KS06: kết quả khám đã chốt, không được sửa');
END;
CREATE TRIGGER trg_ctpsk_chot_del BEFORE DELETE ON CT_PHIEUSUCKHOE
WHEN (SELECT da_chot FROM PHIEUSUCKHOE WHERE ma_phieu = OLD.ma_phieu) = 1
BEGIN
  SELECT RAISE(ABORT, 'KS06: kết quả khám đã chốt, không được xóa');
END;

-- Chỉ mục phục vụ tra cứu
CREATE INDEX ix_congdan_thon ON CONGDAN(ma_thon);
CREATE INDEX ix_congdan_tt ON CONGDAN(tinh_trang);
CREATE INDEX ix_gtt_dot ON GIAYTRIEUTAP(ma_dot, loai_giay);
CREATE INDEX ix_psk_dot ON PHIEUSUCKHOE(ma_dot);
CREATE INDEX ix_xd_dot ON XETDUYET(ma_dot);
CREATE INDEX ix_lenh_dot ON LENHGOI(ma_dot);
CREATE INDEX ix_hd_tg ON NHATKY_HOATDONG(tg_thuchien);
CREATE INDEX ix_cb_tt ON CANHBAO(trang_thai, loai_cb);
-- S: không sinh trùng cảnh báo cùng loại, cùng công dân khi cảnh báo cũ còn mở (mục 6.3.1)
CREATE UNIQUE INDEX ux_cb_mo ON CANHBAO(loai_cb, COALESCE(ma_cd, '')) WHERE trang_thai = 'MO';
"""


def render() -> str:
    out = ["-- schema.sql – sinh tự động bởi gen_schema.py, không sửa tay.",
           "-- Lược đồ B01 – B23 (25 bảng gồm B07.1, B12.1) theo docs/BTL_NVQS.md.",
           "PRAGMA foreign_keys = ON;", ""]
    for code, name, meaning, cols, table_cons in TABLES:
        out.append(f"-- {code}. {name} – {meaning}")
        lines = [f"  {c} {t} {k}".rstrip() for c, t, k in cols]
        lines += [f"  {tc}" for tc in table_cons]
        out.append(f"CREATE TABLE {name} (\n" + ",\n".join(lines) + "\n);\n")
    out.append(EXTRA.strip())
    return "\n".join(out) + "\n"


def main():
    target = Path(__file__).with_name("schema.sql")
    target.write_text(render(), encoding="utf-8")
    print(f"Đã sinh {target.name}: {len(TABLES)} bảng")


if __name__ == "__main__":
    main()
