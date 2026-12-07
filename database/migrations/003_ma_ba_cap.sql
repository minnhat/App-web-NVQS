-- Mã chức năng ba cấp theo Bảng 2.2 (21 chức năng): đổi mã quyền trong QUYEN, PHANQUYEN tại chỗ,
-- giữ nguyên quyền đã cấp. Tách 03.01 thành 01.03.01 (đơn tình nguyện) và 03.03.01 (đơn xin tạm hoãn);
-- gộp lệnh bổ sung (04.04) vào 04.04.02; báo cáo 05.01 → 03.05.01, 05.02 → 04.05.02.
-- CSDL mới (QUYEN còn trống khi chạy migration) không bị ảnh hưởng: seed ghi thẳng mã mới.
CREATE TEMP TABLE _doi_quyen (cu TEXT NOT NULL, moi TEXT NOT NULL, ten TEXT NOT NULL, mota TEXT NOT NULL);

INSERT INTO _doi_quyen (cu, moi, ten, mota) VALUES
('Q0101', 'Q010101', '01.01.01. Lập danh sách đăng ký NVQS', 'Quyền thực hiện tiến trình 01.01.01'),
('Q0102', 'Q010102', '01.01.02. Lập giấy triệu tập đăng ký NVQS', 'Quyền thực hiện tiến trình 01.01.02'),
('Q0103', 'Q010103', '01.01.03. Đăng ký NVQS lần đầu', 'Quyền thực hiện tiến trình 01.01.03'),
('Q0104', 'Q010104', '01.01.04. Cập nhật hồ sơ công dân', 'Quyền thực hiện tiến trình 01.01.04'),
('Q0105', 'Q010105', '01.01.05. Rà soát hồ sơ công dân', 'Quyền thực hiện tiến trình 01.01.05'),
('Q0201', 'Q020201', '02.02.01. Lập giấy triệu tập sơ tuyển sức khỏe', 'Quyền thực hiện tiến trình 02.02.01'),
('Q0202', 'Q020202', '02.02.02. Cập nhật kết quả sơ tuyển sức khỏe', 'Quyền thực hiện tiến trình 02.02.02'),
('Q0203', 'Q020203', '02.02.03. Lập giấy triệu tập khám sức khỏe', 'Quyền thực hiện tiến trình 02.02.03'),
('Q0204', 'Q020204', '02.02.04. Cập nhật kết quả khám sức khỏe', 'Quyền thực hiện tiến trình 02.02.04'),
('Q0205', 'Q020205', '02.02.05. Cập nhật kết quả phúc tra sức khỏe', 'Quyền thực hiện tiến trình 02.02.05'),
('Q0302', 'Q030302', '03.03.02. Ghi nhận đề nghị tạm hoãn, miễn gọi nhập ngũ', 'Quyền thực hiện tiến trình 03.03.02'),
('Q0303', 'Q030303', '03.03.03. Cập nhật quyết định tạm hoãn, miễn gọi nhập ngũ', 'Quyền thực hiện tiến trình 03.03.03'),
('Q0304', 'Q030304', '03.03.04. Ghi nhận kết quả xác minh', 'Quyền thực hiện tiến trình 03.03.04'),
('Q0305', 'Q030305', '03.03.05. Ghi nhận kết quả xét duyệt', 'Quyền thực hiện tiến trình 03.03.05'),
('Q0401', 'Q040401', '04.04.01. Lưu danh sách đã được phê duyệt', 'Quyền thực hiện tiến trình 04.04.01'),
('Q0402', 'Q040402', '04.04.02. Quản lý lệnh gọi nhập ngũ', 'Quyền thực hiện tiến trình 04.04.02'),
('Q0403', 'Q040403', '04.04.03. Cập nhật kết quả giao nhận quân', 'Quyền thực hiện tiến trình 04.04.03'),
('Q0404', 'Q040402', '04.04.02. Quản lý lệnh gọi nhập ngũ', 'Quyền thực hiện tiến trình 04.04.02'),
('Q0501', 'Q030501', '03.05.01. Lập báo cáo xét duyệt', 'Quyền thực hiện tiến trình 03.05.01'),
('Q0502', 'Q040502', '04.05.02. Lập báo cáo công dân đang phục vụ tại ngũ', 'Quyền thực hiện tiến trình 04.05.02'),
('Q0301', 'Q010301', '01.03.01. Lưu đơn tình nguyện', 'Quyền thực hiện tiến trình 01.03.01'),
('Q0301', 'Q030301', '03.03.01. Lưu đơn xin tạm hoãn', 'Quyền thực hiện tiến trình 03.03.01');

INSERT OR IGNORE INTO QUYEN (ma_quyen, ten_quyen, mota)
SELECT DISTINCT d.moi, d.ten, d.mota FROM _doi_quyen d WHERE EXISTS (SELECT 1 FROM QUYEN q WHERE q.ma_quyen = d.cu);

INSERT OR IGNORE INTO PHANQUYEN (ma_nhom, ma_quyen)
SELECT p.ma_nhom, d.moi FROM PHANQUYEN p JOIN _doi_quyen d ON d.cu = p.ma_quyen;

DELETE FROM PHANQUYEN WHERE ma_quyen IN (SELECT cu FROM _doi_quyen);

DELETE FROM QUYEN WHERE ma_quyen IN (SELECT cu FROM _doi_quyen);

DROP TABLE _doi_quyen;

UPDATE CANHBAO SET noi_dung = replace(noi_dung, 'chưa bù đổi (04.04)', 'chưa bù đổi (04.04.02)')
WHERE noi_dung LIKE '%chưa bù đổi (04.04)%';
