-- schema.sql – sinh tự động bởi gen_schema.py, không sửa tay.
-- Lược đồ B01 – B23 (25 bảng gồm B07.1, B12.1) theo docs/BTL_NVQS.md.
PRAGMA foreign_keys = ON;

-- B01. THON – Thôn, tổ dân phố
CREATE TABLE THON (
  ma_thon CHAR(10) NOT NULL PRIMARY KEY,
  ten_thon NVARCHAR(100) NOT NULL UNIQUE
);

-- B02. DOTTUYENQUAN – Đợt tuyển quân
CREATE TABLE DOTTUYENQUAN (
  ma_dot CHAR(10) NOT NULL PRIMARY KEY,
  nam_tuyen_quan SMALLINT NOT NULL UNIQUE,
  chi_tieu SMALLINT NOT NULL CHECK (chi_tieu > 0),
  so_qd_chi_tieu CHAR(20) NULL,
  ngay_kham_tu DATE NULL,
  ngay_kham_den DATE NULL,
  ngay_giao_quan DATE NULL,
  CHECK (ngay_kham_den IS NULL OR ngay_kham_tu IS NULL OR ngay_kham_den >= ngay_kham_tu)
);

-- B03. TRUONGHOP – Trường hợp miễn, tạm hoãn
CREATE TABLE TRUONGHOP (
  ma_th CHAR(10) NOT NULL PRIMARY KEY,
  loai_th CHAR(10) NOT NULL CHECK (loai_th IN ('KHONG_DK','MIEN_DK','TAM_HOAN','MIEN_GOI')),
  can_cu NVARCHAR(60) NOT NULL,
  noi_dung NVARCHAR(300) NOT NULL
);

-- B04. CHITIEUSK – Chỉ tiêu sức khỏe
CREATE TABLE CHITIEUSK (
  ma_ctsk CHAR(5) NOT NULL PRIMARY KEY,
  ten_ctsk NVARCHAR(60) NOT NULL UNIQUE
);

-- B05. CONGDAN – Công dân
CREATE TABLE CONGDAN (
  ma_cd CHAR(12) NOT NULL PRIMARY KEY,
  so_cccd CHAR(12) NOT NULL UNIQUE CHECK (length(so_cccd) = 12 AND so_cccd NOT GLOB '*[^0-9]*'),
  ho_ten NVARCHAR(60) NOT NULL,
  ngay_sinh DATE NOT NULL,
  gioi_tinh CHAR(3) NOT NULL CHECK (gioi_tinh IN ('Nam','Nu')),
  quoc_tich NVARCHAR(30) NOT NULL,
  que_quan NVARCHAR(150) NULL,
  noi_thuong_tru NVARCHAR(150) NOT NULL,
  ngay_cap DATE NULL,
  noi_cap NVARCHAR(100) NULL,
  nghe_nghiep NVARCHAR(60) NULL,
  trinh_do_vh NVARCHAR(30) NULL,
  ma_thon CHAR(10) NOT NULL REFERENCES THON(ma_thon),
  tinh_trang CHAR(12) NOT NULL CHECK (tinh_trang IN ('TRONG_DIEN','DA_DK','TAM_HOAN','MIEN','DU_DK','DA_NHAP_NGU','RA_KHOI_DS')),
  nam_nhap_ngu SMALLINT NULL,
  don_vi_nhap_ngu NVARCHAR(100) NULL
);

-- B06. GIAYTRIEUTAP – Giấy triệu tập
CREATE TABLE GIAYTRIEUTAP (
  so_giay CHAR(20) NOT NULL PRIMARY KEY,
  loai_giay CHAR(10) NOT NULL CHECK (loai_giay IN ('DANG_KY','SO_TUYEN','KHAM_SK')),
  ma_cd CHAR(12) NOT NULL REFERENCES CONGDAN(ma_cd),
  ma_dot CHAR(10) NULL REFERENCES DOTTUYENQUAN(ma_dot),
  ngay_ky DATE NOT NULL,
  nguoi_ky NVARCHAR(60) NOT NULL,
  thoi_gian_co_mat DATETIME NOT NULL,
  dia_diem NVARCHAR(150) NOT NULL,
  co_mat BIT NULL CHECK (co_mat IN (0,1)),
  ma_nd CHAR(10) NOT NULL,
  ten_nd NVARCHAR(50) NOT NULL,
  UNIQUE (ma_cd, ma_dot, loai_giay),
  CHECK (COALESCE(julianday(date(thoi_gian_co_mat)) - julianday(ngay_ky), -1) >= 15)
);

-- B07. LYLICH – Lý lịch nghĩa vụ quân sự
CREATE TABLE LYLICH (
  ma_ll CHAR(12) NOT NULL PRIMARY KEY,
  ma_cd CHAR(12) NOT NULL UNIQUE REFERENCES CONGDAN(ma_cd),
  ngay_khai DATE NOT NULL,
  dan_toc NVARCHAR(30) NOT NULL,
  ton_giao NVARCHAR(30) NULL,
  noi_o_hien_tai NVARCHAR(150) NULL,
  thanh_phan_gd NVARCHAR(50) NULL,
  nganh_dao_tao NVARCHAR(100) NULL,
  ngay_vao_dang DATE NULL,
  ngay_vao_doan DATE NULL,
  khen_thuong NVARCHAR(200) NULL,
  ky_luat NVARCHAR(200) NULL,
  noi_lam_viec NVARCHAR(150) NULL,
  qua_trinh_ban_than NVARCHAR(1000) NULL,
  nhan_xet_xa NVARCHAR(500) NULL,
  ngay_nhan_xet DATE NULL,
  kl_chinh_tri CHAR(8) NULL CHECK (kl_chinh_tri IN ('DAT','KHONG_DAT')),
  nguoi_nhan_xet NVARCHAR(50) NULL,
  ma_nd_xm CHAR(10) NULL,
  ma_nd CHAR(10) NOT NULL,
  ten_nd NVARCHAR(50) NOT NULL,
  CHECK (kl_chinh_tri IS NULL OR (nhan_xet_xa IS NOT NULL AND nhan_xet_xa <> '' AND nguoi_nhan_xet IS NOT NULL AND nguoi_nhan_xet <> '' AND ma_nd_xm IS NOT NULL))
);

-- B07.1. CT_LYLICH – Chi tiết lý lịch (thân nhân)
CREATE TABLE CT_LYLICH (
  ma_ll CHAR(12) NOT NULL REFERENCES LYLICH(ma_ll),
  stt TINYINT NOT NULL,
  ho_ten_tn NVARCHAR(60) NOT NULL,
  quan_he NVARCHAR(20) NOT NULL,
  nam_sinh_tn SMALLINT NULL,
  nghe_nghiep_tn NVARCHAR(60) NULL,
  tinh_hinh_kt_ct NVARCHAR(300) NULL,
  PRIMARY KEY (ma_ll, stt)
);

-- B08. GIAYCHUNGNHAN – Giấy chứng nhận đăng ký NVQS
CREATE TABLE GIAYCHUNGNHAN (
  so_gcn CHAR(20) NOT NULL PRIMARY KEY,
  ma_cd CHAR(12) NOT NULL UNIQUE REFERENCES CONGDAN(ma_cd),
  ngay_dang_ky DATE NOT NULL,
  noi_dang_ky NVARCHAR(100) NOT NULL,
  ngay_cap DATE NOT NULL,
  nguoi_ky NVARCHAR(60) NOT NULL,
  ma_nd CHAR(10) NOT NULL,
  ten_nd NVARCHAR(50) NOT NULL
);

-- B09. BIENDONG – Biến động đăng ký NVQS
CREATE TABLE BIENDONG (
  ma_bd INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  ma_cd CHAR(12) NOT NULL REFERENCES CONGDAN(ma_cd),
  loai_bd CHAR(10) NOT NULL CHECK (loai_bd IN ('BO_SUNG','CHUYEN_DI','CHUYEN_DEN','TAM_VANG')),
  ngay_bd DATE NOT NULL,
  noi_di_den NVARCHAR(150) NULL,
  noi_dung NVARCHAR(300) NULL,
  ma_nd CHAR(10) NOT NULL,
  ten_nd NVARCHAR(50) NOT NULL
);

-- B10. DONTAMHOAN – Đơn xin tạm hoãn
CREATE TABLE DONTAMHOAN (
  ma_don CHAR(12) NOT NULL PRIMARY KEY,
  ma_cd CHAR(12) NOT NULL REFERENCES CONGDAN(ma_cd),
  ma_dot CHAR(10) NOT NULL REFERENCES DOTTUYENQUAN(ma_dot),
  ma_th CHAR(10) NOT NULL REFERENCES TRUONGHOP(ma_th),
  ngay_don DATE NOT NULL,
  kinh_gui NVARCHAR(100) NOT NULL,
  ly_do NVARCHAR(500) NOT NULL,
  giay_to_kem NVARCHAR(300) NULL CHECK (giay_to_kem IS NULL OR giay_to_kem <> ''),
  ma_nd CHAR(10) NOT NULL,
  ten_nd NVARCHAR(50) NOT NULL
);

-- B11. DONTINHNGUYEN – Đơn tình nguyện
CREATE TABLE DONTINHNGUYEN (
  ma_don CHAR(12) NOT NULL PRIMARY KEY,
  ma_cd CHAR(12) NOT NULL REFERENCES CONGDAN(ma_cd),
  ma_dot CHAR(10) NOT NULL REFERENCES DOTTUYENQUAN(ma_dot),
  ngay_don DATE NOT NULL,
  kinh_gui NVARCHAR(100) NOT NULL,
  tinh_trang_sk NVARCHAR(100) NULL,
  hoan_canh NVARCHAR(500) NULL,
  ma_nd CHAR(10) NOT NULL,
  ten_nd NVARCHAR(50) NOT NULL
);

-- B12. PHIEUSUCKHOE – Phiếu sức khỏe NVQS
CREATE TABLE PHIEUSUCKHOE (
  ma_phieu CHAR(12) NOT NULL PRIMARY KEY,
  ma_cd CHAR(12) NOT NULL REFERENCES CONGDAN(ma_cd),
  ma_dot CHAR(10) NOT NULL REFERENCES DOTTUYENQUAN(ma_dot),
  ngay_khai DATE NOT NULL,
  tien_su_gd NVARCHAR(300) NULL,
  tien_su_bt NVARCHAR(300) NULL,
  kl_so_tuyen CHAR(10) NULL CHECK (kl_so_tuyen IN ('DAT','KHONG_DAT','MIEN')),
  ket_qua_cls NVARCHAR(1000) NULL,
  chieu_cao SMALLINT NULL CHECK (chieu_cao BETWEEN 100 AND 250),
  can_nang DECIMAL(4,1) NULL CHECK (can_nang > 0),
  vong_nguc SMALLINT NULL,
  mach SMALLINT NULL,
  huyet_ap CHAR(7) NULL,
  phan_loai_sk TINYINT NULL CHECK (phan_loai_sk BETWEEN 1 AND 6),
  ngay_ket_luan DATE NULL,
  nguoi_ket_luan NVARCHAR(60) NULL,
  kq_phuc_tra CHAR(8) NULL CHECK (kq_phuc_tra IN ('DAT','TRA_VE')),
  da_chot BIT NOT NULL DEFAULT 0 CHECK (da_chot IN (0,1)),
  ma_kiem_tra CHAR(64) NULL,
  ma_nd CHAR(10) NOT NULL,
  ten_nd NVARCHAR(50) NOT NULL,
  UNIQUE (ma_cd, ma_dot)
);

-- B12.1. CT_PHIEUSUCKHOE – Chi tiết phiếu sức khỏe
CREATE TABLE CT_PHIEUSUCKHOE (
  ma_phieu CHAR(12) NOT NULL REFERENCES PHIEUSUCKHOE(ma_phieu),
  ma_ctsk CHAR(5) NOT NULL REFERENCES CHITIEUSK(ma_ctsk),
  diem TINYINT NOT NULL CHECK (diem BETWEEN 1 AND 6),
  ly_do NVARCHAR(200) NULL,
  nguoi_kham NVARCHAR(60) NOT NULL,
  PRIMARY KEY (ma_phieu, ma_ctsk)
);

-- B13. XETDUYET – Kết quả xét duyệt nhập ngũ
CREATE TABLE XETDUYET (
  ma_xd CHAR(12) NOT NULL PRIMARY KEY,
  ma_cd CHAR(12) NOT NULL REFERENCES CONGDAN(ma_cd),
  ma_dot CHAR(10) NOT NULL REFERENCES DOTTUYENQUAN(ma_dot),
  ma_th CHAR(10) NULL REFERENCES TRUONGHOP(ma_th),
  de_nghi_hd CHAR(8) NULL CHECK (de_nghi_hd IN ('TAM_HOAN','MIEN')),
  so_qd_th_mien CHAR(20) NULL,
  ngay_xet DATE NULL,
  du_dieu_kien BIT NULL CHECK (du_dieu_kien IN (0,1)),
  ly_do_khong_du NVARCHAR(300) NULL,
  dien_goi CHAR(9) NULL CHECK (dien_goi IN ('CHINH_THUC','DU_PHONG')),
  so_qd_ds_tinh CHAR(20) NULL,
  tt_tam_hoan CHAR(10) NULL CHECK (tt_tam_hoan IN ('HD_DE_NGHI','TINH_QD')),
  tt_xet_duyet CHAR(12) NULL CHECK (tt_xet_duyet IN ('DU_THAO','HD_THONG_QUA','TINH_PD')),
  ma_kiem_tra CHAR(64) NULL,
  ma_nd CHAR(10) NOT NULL,
  ten_nd NVARCHAR(50) NOT NULL,
  UNIQUE (ma_cd, ma_dot),
  CHECK (tt_tam_hoan IS NULL OR tt_tam_hoan = 'HD_DE_NGHI' OR (de_nghi_hd IS NOT NULL AND so_qd_th_mien IS NOT NULL AND so_qd_th_mien <> '')),
  CHECK (dien_goi IS NULL OR du_dieu_kien = 1)
);

-- B14. LENHGOI – Lệnh gọi nhập ngũ
CREATE TABLE LENHGOI (
  so_lenh CHAR(20) NOT NULL PRIMARY KEY,
  ma_cd CHAR(12) NOT NULL REFERENCES CONGDAN(ma_cd),
  ma_dot CHAR(10) NOT NULL REFERENCES DOTTUYENQUAN(ma_dot),
  so_lenh_thay CHAR(20) NULL UNIQUE REFERENCES LENHGOI(so_lenh),
  ngay_ky DATE NOT NULL,
  nguoi_ky NVARCHAR(60) NOT NULL,
  thoi_gian_co_mat DATETIME NOT NULL,
  dia_diem NVARCHAR(150) NOT NULL,
  ngay_giao_nhan DATE NULL,
  don_vi_nhan NVARCHAR(100) NULL,
  kq_giao_nhan CHAR(8) NULL CHECK (kq_giao_nhan IN ('DA_GIAO','VANG','TRA_VE')),
  co_mat BIT NULL CHECK (co_mat IN (0,1)),
  ma_nd CHAR(10) NOT NULL,
  ten_nd NVARCHAR(50) NOT NULL,
  UNIQUE (ma_cd, ma_dot, so_lenh_thay),
  CHECK (COALESCE(julianday(date(thoi_gian_co_mat)) - julianday(ngay_ky), -1) >= 15)
);

-- B15. NHOMNGUOIDUNG – Nhóm người dùng
CREATE TABLE NHOMNGUOIDUNG (
  ma_nhom CHAR(10) NOT NULL PRIMARY KEY,
  ten_nhom NVARCHAR(50) NOT NULL UNIQUE,
  mota NVARCHAR(200) NULL
);

-- B16. NGUOIDUNG – Người dùng
CREATE TABLE NGUOIDUNG (
  ma_nd CHAR(10) NOT NULL PRIMARY KEY,
  ten_nd NVARCHAR(50) NOT NULL,
  tendangnhap VARCHAR(30) NOT NULL UNIQUE,
  matkhau VARCHAR(200) NOT NULL,
  sdt VARCHAR(15) NOT NULL,
  chucvu NVARCHAR(50) NOT NULL,
  tinhtrang NVARCHAR(20) NOT NULL CHECK (tinhtrang IN ('Hoạt động','Khóa')),
  solansai TINYINT NOT NULL DEFAULT 0 CHECK (solansai BETWEEN 0 AND 5),
  tg_khoa DATETIME NULL,
  ngaydoimk DATETIME NULL,
  ma_nhom CHAR(10) NOT NULL REFERENCES NHOMNGUOIDUNG(ma_nhom)
);

-- B17. QUYEN – Quyền
CREATE TABLE QUYEN (
  ma_quyen CHAR(10) NOT NULL PRIMARY KEY,
  ten_quyen NVARCHAR(100) NOT NULL,
  mota NVARCHAR(200) NULL
);

-- B18. PHANQUYEN – Phân quyền
CREATE TABLE PHANQUYEN (
  ma_nhom CHAR(10) NOT NULL REFERENCES NHOMNGUOIDUNG(ma_nhom),
  ma_quyen CHAR(10) NOT NULL REFERENCES QUYEN(ma_quyen),
  PRIMARY KEY (ma_nhom, ma_quyen)
);

-- B19. NHATKY_DANGNHAP – Nhật ký đăng nhập
CREATE TABLE NHATKY_DANGNHAP (
  ma_dangnhap CHAR(15) NOT NULL PRIMARY KEY,
  ma_nd CHAR(10) NOT NULL REFERENCES NGUOIDUNG(ma_nd),
  tg_dangnhap DATETIME NOT NULL,
  tg_dangxuat DATETIME NULL,
  ketqua NVARCHAR(20) NOT NULL CHECK (ketqua IN ('Thành công','Thất bại')),
  diachi_ip VARCHAR(45) NOT NULL
);

-- B20. NHATKY_HOATDONG – Nhật ký hoạt động
CREATE TABLE NHATKY_HOATDONG (
  ma_hoatdong CHAR(15) NOT NULL PRIMARY KEY,
  ma_nd CHAR(10) NOT NULL REFERENCES NGUOIDUNG(ma_nd),
  tg_thuchien DATETIME NOT NULL,
  hanhdong NVARCHAR(20) NOT NULL,
  bang_tacdong VARCHAR(50) NOT NULL,
  noidung NVARCHAR(500) NOT NULL
);

-- B21. DOICHIEU – Đối chiếu nguồn
CREATE TABLE DOICHIEU (
  ma_dc INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  dot_nhap CHAR(14) NOT NULL,
  so_cccd CHAR(12) NOT NULL,
  ho_ten NVARCHAR(60) NOT NULL,
  ngay_sinh DATE NOT NULL,
  ma_thon CHAR(10) NULL REFERENCES THON(ma_thon),
  ma_cd CHAR(12) NULL REFERENCES CONGDAN(ma_cd),
  ket_qua CHAR(6) NOT NULL CHECK (ket_qua IN ('KHOP','MOI','LECH')),
  ma_nd CHAR(10) NOT NULL
);

-- B22. CANHBAO – Cảnh báo
CREATE TABLE CANHBAO (
  ma_cb INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  ma_cd CHAR(12) NULL REFERENCES CONGDAN(ma_cd),
  loai_cb CHAR(10) NOT NULL CHECK (loai_cb IN ('CHUA_DK','HET_TH','TAM_VANG','VANG_TT','CHUA_CT','CHI_TIEU','TRA_VE')),
  noi_dung NVARCHAR(300) NOT NULL,
  ngay_phat_sinh DATE NOT NULL,
  trang_thai CHAR(5) NOT NULL CHECK (trang_thai IN ('MO','DA_XL')),
  ma_nd_xl CHAR(10) NULL,
  ngay_xl DATE NULL
);

-- B23. XACMINH – Xác minh
CREATE TABLE XACMINH (
  ma_xm INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  ma_cd CHAR(12) NOT NULL REFERENCES CONGDAN(ma_cd),
  ma_cb INTEGER NULL REFERENCES CANHBAO(ma_cb),
  noi_dung_xm NVARCHAR(300) NOT NULL,
  nguoi_thuc_hien NVARCHAR(60) NOT NULL,
  han_xm DATE NOT NULL,
  ket_qua_xm NVARCHAR(300) NULL,
  ngay_bc DATE NULL,
  trang_thai CHAR(5) NOT NULL CHECK (trang_thai IN ('GIAO','DA_BC')),
  ma_nd CHAR(10) NOT NULL
);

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
