-- Bảng 2.7: hồ sơ nguồn bất biến, một phiên bản gồm một hoặc nhiều công dân.
CREATE TABLE CHUNGTU (
    id INTEGER PRIMARY KEY,
    ma_cn TEXT NOT NULL,
    so_van_ban TEXT NOT NULL,
    ngay_van_ban DATE NOT NULL,
    ngay_nhan DATE NOT NULL,
    co_quan TEXT NOT NULL,
    chuc_danh TEXT NOT NULL,
    nguoi_ky TEXT NOT NULL,
    ma_dot TEXT REFERENCES DOTTUYENQUAN(ma_dot),
    phien_ban INTEGER NOT NULL CHECK (phien_ban > 0),
    truoc_id INTEGER UNIQUE REFERENCES CHUNGTU(id),
    khoa_gui TEXT NOT NULL UNIQUE,
    noi_dung TEXT NOT NULL,
    ten_tep TEXT,
    tep BLOB,
    ma_nd TEXT NOT NULL REFERENCES NGUOIDUNG(ma_nd),
    tg_ghi TEXT NOT NULL
);
CREATE TABLE CT_CHUNGTU (
    id INTEGER NOT NULL REFERENCES CHUNGTU(id),
    ma_cd TEXT NOT NULL REFERENCES CONGDAN(ma_cd),
    ban_chup TEXT NOT NULL,
    PRIMARY KEY (id, ma_cd)
);
CREATE INDEX ix_chungtu_nghiepvu ON CHUNGTU(ma_cn, ma_dot, ngay_van_ban);
CREATE INDEX ix_chungtu_congdan ON CT_CHUNGTU(ma_cd, id);
CREATE TRIGGER chungtu_giu_lich_su BEFORE UPDATE ON CHUNGTU
BEGIN SELECT RAISE(ABORT,'Văn bản đã lưu. Lập phiên bản mới.'); END;
CREATE TRIGGER chungtu_giu_ban_goc BEFORE DELETE ON CHUNGTU
BEGIN SELECT RAISE(ABORT,'Không xóa văn bản nguồn.'); END;
CREATE TRIGGER ct_chungtu_giu_lich_su BEFORE UPDATE ON CT_CHUNGTU
BEGIN SELECT RAISE(ABORT,'Không sửa danh sách đã tiếp nhận.'); END;
CREATE TRIGGER ct_chungtu_giu_ban_goc BEFORE DELETE ON CT_CHUNGTU
BEGIN SELECT RAISE(ABORT,'Không xóa danh sách đã tiếp nhận.'); END;

