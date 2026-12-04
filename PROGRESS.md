# PROGRESS – HTTT quản lý công dân thực hiện NVQS cấp xã

Kế hoạch lập theo /ecc:plan (04/12/2026). Đặc tả duy nhất: `docs/BTL_NVQS.md`.
Mỗi giai đoạn: pytest đạt hết → /code-review, sửa lỗi → tích [x] → git commit (tiếng Việt).

## Yêu cầu tóm tắt
- Flask + Flask-WTF (CSRF) + Jinja2 + SQLite; 25 bảng (B01–B23 gồm B07.1, B12.1) đúng từ điển dữ liệu.
- 21 chức năng nghiệp vụ (Bảng 2.2) + 7 quản trị (00.01–00.07) + 4 ISR (07.01–07.04) = 32.
- Phân quyền A/nA theo Bảng 4.8 (PHANQUYEN), kiểm tra phía server; menu chỉ hiện chức năng có quyền.
- Điều kiện Bảng 4.6 kiểm tra phía server; KS01–KS13 (Bảng 4.5).
- Dữ liệu giả lập: 6 thôn, 138 công dân, 3 đợt 2025–2027 (2027 đang ở bước 3–4), ngày hệ thống 04/12/2026.

## Quyết định kỹ thuật
- Máy chạy macOS (không phải Windows như CLAUDE.md): dùng `.venv/bin/python`; Python 3.12 (Homebrew) vì Python hệ thống là 3.9.
- Để giữ mỗi tệp < 800 dòng: `app.py` (khởi tạo, đăng nhập, M06) + các tệp phân hệ `m01.py`…`m07.py`, `printing.py` đăng ký Blueprint; `views.py` chứa tiện ích giao diện/menu, báo cáo MB08, MB10.
- Ngày "hôm nay" của nghiệp vụ lấy từ cấu hình `NVQS_TODAY` (mặc định ngày thật) để dữ liệu giả lập và test ổn định.
- Quyền Q0703 (07.03) chỉ cấp N1 theo Hình 5.19 (mục 6.3 không ghi rõ).

## Rủi ro
- Phạm vi lớn (32 chức năng) → làm theo phân hệ, test từng phân hệ.
- Trigger SQL Server (KS08, KS10) → hiện thực bằng trigger SQLite + kiểm tra ở tầng ứng dụng.

## Các giai đoạn
- [x] 1. Khởi tạo: git init, .gitignore, .venv, requirements.txt, cài thư viện, khung thư mục (Bảng 5.2)
- [x] 2. CSDL: gen_schema.py → schema.sql (25 bảng), core.py, seed.py (Bảng 5.1)
- [x] 3. M06 Quản trị + lớp kiểm soát (00.01–00.07), đăng nhập/khóa/đổi MK, rights.py, nhật ký, menu theo quyền
- [x] 4. M01 Quản lý nguồn nhập ngũ (01.01–01.05)
- [x] 5. M02 Quản lý tuyển chọn sức khỏe (02.01–02.05)
- [x] 6. M03 Xét duyệt tiêu chuẩn nhập ngũ (03.01–03.05)
- [x] 7. M04 Gọi nhập ngũ, giao nhận quân (04.01–04.04)
- [x] 8. M05 Báo cáo MB08, MB10 (05.01, 05.02)
- [x] 9. M07 ISR (07.01–07.04) + tệp nguồn dân cư giả lập
- [ ] 10. Trang in MB02, MB04, MB09 (Hình 1.2, 1.7, 1.13)
- [ ] 11. Kiểm thử tổng: tests/test_smoke.py (4 nhóm × mọi route), tests/test_flow.py (10 bước + KS01–KS13)
- [ ] 12. Rà soát cuối: /security-scan, sửa lỗi cao/trung bình; xóa CSDL, seed lại, đăng nhập 4 tài khoản không lỗi 500
- [ ] 13. Bàn giao: README.md, BAO_CAO_HOAN_THANH.md, commit "Hoàn thành chương trình"

## Nhật ký
- 04/12/2026 – GĐ1: git, .venv (Python 3.12), Flask 3.1.3, Flask-WTF 1.3.0, pytest 8.4.2; 3/3 test đạt. Chưa có mã nghiệp vụ nên không chạy /code-review.
- 04/12/2026 – GĐ2: schema.sql 25 bảng (CHECK, FK, UNIQUE, trigger KS06/KS08/KS10), core.py, rights.py, seed.py (138 công dân: TRONG_DIEN 7, DA_DK 99, TAM_HOAN 7, DA_NHAP_NGU 19, RA_KHOI_DS 6). /code-review: 10 phát hiện (trigger KS06 bỏ chốt/xóa CT, CHECK 15 ngày với ngày sai định dạng, CCCD chữ số Unicode, KS08/KS10 qua UPDATE, tuổi đầu vào sai, NFC, khóa bí mật tạo nguyên tử, payload HMAC JSON, whitelist next_id) – đã sửa hết, thêm test hồi quy. 28/28 test đạt.
- 04/12/2026 – GĐ3: app.py (đăng nhập KS01 khóa 5 lần/15 phút, bắt đổi MK, trang chủ, tra cứu QHS), kiemsoat.py (need/log/stamp), views.py (menu theo quyền), m06.py 00.01–00.07, giao diện theo Hình 5.1, 5.13–5.23. /code-review: 8 phát hiện (phục hồi làm mất nhật ký → tự sao lưu an toàn + giữ nhật ký + tệp phuc_hoi.log; lỗi sqlite khi sao lưu/phục hồi; mật khẩu tạm qua cookie flash → hiển thị trực tiếp; tên tệp sao lưu theo giờ thật; 00.07 chạy bằng POST; trang chủ ẩn số liệu/cảnh báo khi không có quyền; đăng xuất POST + CSRF; Q0703 bỏ khỏi N2 cần chạy lại seed.py) – đã sửa hết. 51/51 test đạt.
- 04/12/2026 – GĐ4: m01.py (url /nguon/0101–0105) + templates/m01: 01.01 lọc diện 17 tuổi, thêm công dân (KS03), danh sách riêng Điều 13/14; 01.02 giấy triệu tập ĐK (KS09, hàm lap_giay dùng chung cho 02.01/02.03); 01.03 đăng ký lần đầu (bắt buộc giấy triệu tập, lý lịch MB03 + thân nhân, cấp GCN MB04, ghi có mặt); 01.04 biến động (Điều 17); 01.05 phúc tra tuổi tại ngày giao quân, đưa ra khỏi DS (Điều 19), chỉ cho đợt hiện tại. seed: TRONG_DIEN có giấy triệu tập ĐK. /code-review: 10 phát hiện (chuyển đi ghi đè DA_NHAP_NGU/DU_DK; chuyển đến khôi phục người quá tuổi; đợt thiếu ngày giao quân gây 500; 01.03 sửa ngày sinh không kiểm tuổi; ngày biến động lùi; thôn sai bị bỏ qua; nhật ký thiếu trường; LIMIT 60; thông báo trùng giấy; năm sinh thân nhân sai) – đã sửa hết, thêm test hồi quy. 84/84 test đạt.
- 04/12/2026 – GĐ5: m02.py (url /suc-khoe/0201–0205) + templates/m02, _chon_dot.html; app.js nạp trong base.html. 02.01 ghi chỉ tiêu, thời gian khám 01/11–31/12, lọc nguồn sơ tuyển, giấy GTT-SO (KS09); 02.02 phần I MB07, có mặt/vắng, MIEN → 03.02; 02.03 giấy GTT-KH cho người đạt, trong thời gian khám; 02.04 điểm 8 chỉ tiêu, phân loại = điểm lớn nhất, chốt + HMAC (KS06), ghi vắng khám; 02.05 phúc tra đợt vừa giao quân, TRA_VE → lệnh TRA_VE, công dân về DA_DK, danh sách chờ bù đổi. /code-review: 8 phát hiện (sửa chỉ tiêu/thời gian sau khi đã dùng; đợt thiếu thời gian khám; chưa có đợt → 500; danh mục chỉ tiêu rỗng → 500; 02.05 sửa đợt cũ; vòng ngực, chuẩn hóa ngày; thông báo thừa; độ dài tiền sử) – đã sửa hết, thêm test hồi quy. 122/122 test đạt.
- 04/12/2026 – GĐ6: m03.py (url /xet-duyet/0301–0305) + templates/m03. 03.01 đơn tạm hoãn (KS05: trường hợp trong danh mục, bắt buộc giấy tờ), đơn tình nguyện; 03.02 Hội đồng đề nghị TAM_HOAN/MIEN từ đơn hoặc sơ tuyển diện miễn, người tình nguyện giữ trong diện; 03.03 quyết định cấp tỉnh bắt buộc số QĐ, cập nhật tình trạng; 03.04 KS07 nhận xét mục IV + người ký, ghi nhật ký trước/sau; 03.05 xét 6 điều kiện, lý do từng điều kiện, dự thảo → Hội đồng thông qua, mã kiểm tra HMAC (KS08). core.kl_chinh_tri_dot: kết luận chính trị chỉ có giá trị trong năm thực hiện của đợt; seed ghi ngày nhận xét theo đợt. /code-review: 8 phát hiện (khóa cả người không đủ sau khi thông qua; quyết định cấp tỉnh không hủy kết quả xét cũ; ngày đơn không chuẩn hóa; đơn tình nguyện khi đang đề nghị tạm hoãn; kết luận chính trị đợt trước; độ dài trường; nhật ký xét từng dòng; đếm chưa chốt) – đã sửa hết, thêm test hồi quy. 152/152 test đạt.
- 04/12/2026 – GĐ7: m04.py (url /goi-nhap-ngu/0401–0404) + templates/m04; core.dot_buoc_9 dùng chung cho 02.05, 04.03, 04.04. 04.01 chốt chính thức/dự phòng từ kết quả Hội đồng thông qua, bắt buộc số QĐ tỉnh, không vượt chỉ tiêu (KS09), kiểm tra mã (KS08) → TINH_PD; 04.02 lệnh LG{năm}-### cho diện chính thức, 15 ngày, có mặt không sau ngày giao quân; 04.03 giao nhận (DA_GIAO/VANG) khi đã đến ngày giao quân → DA_NHAP_NGU; 04.04 lệnh bổ sung bằng dự phòng thay lệnh TRA_VE (KS10). /code-review: 7 phát hiện (ký lại mã dòng bị sửa khi chốt lại; lập lệnh không kiểm mã; giao quân ghi đè tình trạng; 04.03 không giới hạn đợt; thông báo chưa chọn; quy tắc VANG; PROGRESS) – đã sửa hết, thêm test hồi quy. 175/175 test đạt.
- 04/12/2026 – GĐ8: m05.py (url /bao-cao/0501–0502) + templates/m05, macro _mau.html (quốc hiệu, nút In). 05.01 MB08 chỉ gồm kết quả Hội đồng đã thông qua, đúng mã kiểm tra cả XETDUYET lẫn PHIEUSUCKHOE (KS08, KS12), dòng sai mã báo riêng; 05.02 MB10 theo quý/năm, tại ngũ = ngày giao nhận ≤ cuối kỳ < +24 tháng (Điều 21), tính theo lệnh đã giao nhận; xuất báo cáo ghi nhật ký (KS04). kiemsoat.chon_dot báo 404 khi mã đợt không tồn tại thay vì lặng lẽ dùng đợt hiện tại (ảnh hưởng m02–m05). /code-review: 9 phát hiện (MB08 không kiểm mã phiếu khám; MB10 ghi nhật ký khi kỳ sai; đợt không tồn tại chuyển sang đợt hiện tại; lệnh thiếu ngày giao bị bỏ qua lặng lẽ; MB10 phụ thuộc tình trạng hiện tại; tên xã cứng trong macro; N+1 truy vấn – chấp nhận với dữ liệu minh họa; PROGRESS; bố cục mXX.py khác Bảng 5.2 – ghi vào báo cáo hoàn thành) – đã sửa, thêm test hồi quy. 191/191 test đạt.
- 04/12/2026 – GĐ9: m07.py (url /isr/0701–0704) + templates/m07 theo Hình 6.1–6.4. 07.01 I đối chiếu tệp CSV (tải lên hoặc data/dan_cu_gia_lap.csv) theo số CCCD → KHOP/MOI/LECH (B21), kiểm tra từng dòng (CCCD 12 chữ số, trùng trong tệp, ngày sinh, mã thôn), dòng lỗi báo số dòng; 07.02 I phân tích nguồn theo thôn (nguồn trong tuổi, tạm hoãn, tỷ lệ đạt các đợt trước, dự kiến đạt, đủ 17 tuổi 3 năm tới, so chỉ tiêu); 07.03 S quét 7 quy tắc Bảng 6.3 cho đợt đang thực hiện (TRA_VE theo đợt bước 9), tự quét khi N1 đăng nhập lần đầu trong ngày, không sinh trùng khi cảnh báo còn mở (chỉ mục ux_cb_mo + BEGIN IMMEDIATE), đóng cảnh báo; 07.04 R giao xác minh từ cảnh báo mở hoặc dòng LECH, ghi kết quả → đóng cảnh báo gốc. /code-review: 10 phát hiện (cảnh báo đợt cũ chặn đợt hiện tại → chỉ quét đợt hiện tại; lỗi quét làm hỏng đăng nhập → try/except; kiểm tra "đã quét hôm nay"; hai lần quét đồng thời sinh trùng; chữ số Unicode gây 500; LECH giao lại sau khi đã xác minh; cảnh báo đã đóng sinh lại – đúng mục 6.3.1, ghi chú trên giao diện; dự báo đếm cả nữ → lọc nam theo chữ số thứ 4 CCCD; bộ chọn đợt 07.03; PROGRESS) – đã sửa, thêm test hồi quy. 232/232 test đạt.
