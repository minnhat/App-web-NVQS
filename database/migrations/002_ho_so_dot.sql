-- Theo dõi hồ sơ nhập từng người được đưa vào đợt trước khi có chứng từ.
CREATE TABLE HOSO_DOT (
    ma_dot TEXT NOT NULL REFERENCES DOTTUYENQUAN(ma_dot),
    ma_cd TEXT NOT NULL REFERENCES CONGDAN(ma_cd),
    PRIMARY KEY (ma_dot, ma_cd)
);
