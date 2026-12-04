Bạn là trưởng nhóm phát triển. Hãy dựng TRỌN VẸN web app theo CLAUDE.md và docs/BTL_NVQS.md, tự chạy từ đầu đến khi xong, không dừng lại hỏi tôi trừ khi gặp lỗi không tự sửa được sau 3 lần thử.

Quy trình bắt buộc:
- Trước tiên đọc CLAUDE.md, docs/DANH_MUC_HINH.md, rồi đọc báo cáo theo các mục được chỉ dẫn (không đọc hết một lần).
- Nếu PROGRESS.md đã tồn tại: đọc nó và làm tiếp từ giai đoạn chưa xong, KHÔNG làm lại từ đầu.
- Nếu chưa có: dùng /ecc:plan lập kế hoạch chi tiết theo các giai đoạn dưới đây, lưu vào PROGRESS.md dạng checklist (- [ ] / - [x]), rồi bắt đầu luôn, không chờ duyệt.
- Mỗi chức năng bám đúng Bảng 2.2 (đầu vào/xử lý/đầu ra), điều kiện Bảng 4.6, quyền mục 4.2.5–4.2.6, KS theo Bảng 5.3. Xem ảnh màn hình chương 5–6 để làm giao diện giống.
- Hết mỗi giai đoạn: chạy pytest (phải đạt hết), dùng /code-review và sửa các lỗi nó tìm ra, tích [x] trong PROGRESS.md, git commit.
- Nếu build hoặc test lỗi: dùng /build-fix.

Các giai đoạn:
1. Khởi tạo: git init, .gitignore (Python, .venv, *.db, .env), python -m venv .venv, requirements.txt (Flask, Flask-WTF, pytest), cài thư viện, khung thư mục theo Bảng 5.2.
2. CSDL: gen_schema.py → schema.sql đủ 23 bảng B01–B23 đúng từ điển dữ liệu (mục 3.3, 4.3.5, chương 6), đối chiếu với Hình 3.2, 4.2, 4.3, 6.5. core.py. seed.py với dữ liệu giả lập đúng Bảng 5.1.
3. M06 Quản trị + lớp kiểm soát: đăng nhập, khóa sau 5 lần sai, bắt đổi mật khẩu, phân quyền A/nA N1–N4 (rights.py), nhật ký đăng nhập, nhật ký hoạt động (trước/sau), quản lý danh mục, sao lưu, kiểm tra toàn vẹn SHA-256 (00.01–00.07). Menu chỉ hiện chức năng có quyền.
4. M01 Quản lý nguồn nhập ngũ (01.01–01.05).
5. M02 Quản lý tuyển chọn sức khỏe (02.01–02.05).
6. M03 Xét duyệt tiêu chuẩn nhập ngũ (03.01–03.05).
7. M04 Gọi nhập ngũ, giao nhận quân (04.01–04.04).
8. M05 Báo cáo MB08, MB10 (05.01, 05.02).
9. M07 ISR (07.01–07.04), gồm tệp nguồn dân cư giả lập.
10. Trang in khuôn mẫu MB02, MB04, MB09 (xem Hình 1.2, 1.7, 1.13), in được bằng trình duyệt.
11. Kiểm thử tổng: tests/test_smoke.py kiểm tra quyền cả 4 nhóm trên mọi route; tests/test_flow.py chạy trọn 10 bước trên dữ liệu giả lập và kiểm chứng từng KS01–KS13 (mỗi KS ít nhất 1 test cho trường hợp bị chặn).
12. Rà soát cuối: /security-scan và sửa hết lỗi mức cao/trung bình; xóa CSDL, chạy lại seed.py, chạy app, đăng nhập thử bằng cả 4 tài khoản qua test client và xác nhận không có lỗi 500.
13. Bàn giao: README.md (cài đặt, chạy, tài khoản thử, cấu trúc tệp); tạo BAO_CAO_HOAN_THANH.md gồm bảng đối chiếu 32 chức năng (21 nghiệp vụ + 7 quản trị + 4 ISR) với mức hoàn thành thật (Đầy đủ / Một phần / Chưa làm, kèm lý do) theo đúng mẫu Bảng 5.4, số test đạt/tổng số, danh sách điểm khác với báo cáo Chương 5 để nhóm sửa báo cáo. Commit cuối "Hoàn thành chương trình".

Khi xong toàn bộ, báo tôi: lệnh chạy app, kết quả test, và nội dung BAO_CAO_HOAN_THANH.md.
