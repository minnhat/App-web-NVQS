# Báo cáo hoàn thành chương trình

HTTT quản lý, điều hành công dân thực hiện NVQS cấp xã/phường, bản minh họa web theo `docs/BTL_NVQS.md`.

Ngày hoàn thành: 05/12/2026. Kiểm thử: **326/326 test đạt** (`.venv/bin/pytest -q`).

## 1. Đối chiếu chức năng – mô đun – trạng thái (theo khuôn Bảng 5.4)

Mức hoàn thành dùng cùng thang với Bảng 5.4:
- **Đầy đủ:** làm hết nội dung xử lý đã đặc tả ở mục 2.3 (Bảng 2.2) và mục 6.2 – 6.4.
- **Một phần:** làm được phần chính; phần còn lại ghi rõ lý do.
- **Chưa làm:** chưa có trong chương trình.

Mọi chức năng đều được đánh giá trên chương trình đã chạy với dữ liệu giả lập và có test tự động chứng minh.

| **Mã** | **Chức năng** | **Mô đun** | **Mức hoàn thành** | **Đã làm / lý do chưa làm** |
|---|---|---|---|---|
| 01.01 | Lập danh sách công dân trong diện đăng ký NVQS | M01 | Đầy đủ | Lọc công dân nam đủ 17 tuổi trong năm và công dân trong độ tuổi chưa đăng ký (Điều 12, khoản 1 Điều 16). Bổ sung công dân mới (KS03: CCCD 12 chữ số, không trùng). Người thuộc diện không được đăng ký hoặc miễn đăng ký (Điều 13, 14) đưa vào danh sách riêng; căn cứ ghi trong nhật ký |
| 01.02 | Lập giấy triệu tập đăng ký NVQS | M01 | Đầy đủ | Lập giấy triệu tập đăng ký, kiểm tra giao trước 15 ngày và không lập trùng (KS09); người lập lấy từ phiên (KS11). In theo khuôn mẫu MB02 (Hình 1.2) |
| 01.03 | Đăng ký NVQS lần đầu, cấp giấy chứng nhận | M01 | Đầy đủ | Bắt buộc có giấy triệu tập và kiểm tra lại tuổi. Lưu lý lịch (MB03) và thân nhân, cấp số GCN, ghi có mặt. In GCN theo khuôn mẫu MB04 (Hình 1.7, thẻ 11 × 8 cm hai mặt) |
| 01.04 | Cập nhật đăng ký NVQS bổ sung, biến động | M01 | Đầy đủ | Ghi bổ sung, chuyển đi, chuyển đến, tạm vắng. Kiểm tra tình trạng được phép chuyển, ngày không lùi so với lần trước, thôn hợp lệ; ghi nhật ký trước/sau |
| 01.05 | Phúc tra nguồn công dân sẵn sàng nhập ngũ | M01 | Đầy đủ | Tính tuổi tại ngày giao quân (Điều 30), đưa ra khỏi danh sách (Điều 19); chỉ thực hiện cho đợt đang làm |
| 02.01 | Lập giấy triệu tập sơ tuyển sức khỏe | M02 | Đầy đủ | Ghi chỉ tiêu và thời gian khám 01/11 – 31/12; khóa các thông tin này khi bước sau đã dùng. Lọc nguồn sơ tuyển, lập giấy triệu tập, kiểm tra 15 ngày (KS09) |
| 02.02 | Cập nhật kết quả sơ tuyển sức khỏe | M02 | Đầy đủ | Ghi tiền sử tự khai và kết luận sơ tuyển (phần I MB07), có mặt hoặc vắng. Người diện miễn được chuyển Hội đồng (03.02) |
| 02.03 | Lập giấy triệu tập khám sức khỏe | M02 | Đầy đủ | Lập cho người đạt sơ tuyển, trong thời gian khám, kiểm tra 15 ngày; in MB02 |
| 02.04 | Cập nhật kết quả khám, phân loại sức khỏe | M02 | Đầy đủ | Ghi điểm 8 chỉ tiêu, các chỉ số trong miền giá trị (KS03); phân loại bằng điểm lớn nhất; chốt kết quả và tính mã kiểm tra HMAC (KS06); ghi vắng khám. Danh sách công khai kết quả trong 20 ngày (khoản 6 Điều 40, `/suc-khoe/0204/cong-khai`): chỉ kết quả đã chốt và đúng mã kiểm tra, phiếu sai mã báo riêng; chỉ họ tên, năm sinh, thôn, phân loại (không CCCD, không chỉ số khám); thời hạn niêm yết tính từ lần chốt đầu tiên, đủ 20 ngày; bản in theo khuôn văn bản hành chính, ghi nhật ký khi xuất (KS04) |
| 02.05 | Cập nhật kết quả phúc tra sức khỏe | M02 | Đầy đủ | Ghi kết quả phúc tra cho đợt vừa giao quân. Khi trả về: lệnh chuyển sang TRA_VE, công dân về diện đã đăng ký và vào danh sách chờ bù đổi |
| 03.01 | Tiếp nhận đơn xin tạm hoãn, đơn tình nguyện | M03 | Đầy đủ | Đơn tạm hoãn phải thuộc một trường hợp trong danh mục và bắt buộc có giấy tờ chứng minh (KS05). Có đơn tình nguyện; chặn mâu thuẫn giữa hai loại đơn |
| 03.02 | Xét đề nghị tạm hoãn, miễn gọi nhập ngũ | M03 | Đầy đủ | Hội đồng (N2) đề nghị dựa trên đơn hoặc kết quả sơ tuyển diện miễn; loại trường hợp phải khớp loại đề nghị |
| 03.03 | Cập nhật quyết định tạm hoãn, miễn gọi nhập ngũ | M03 | Đầy đủ | Chỉ nhận khi đã có đề nghị (HD_DE_NGHI → TINH_QD); bắt buộc số quyết định (KS05); cập nhật tình trạng và hủy kết quả xét cũ |
| 03.04 | Cập nhật kết quả xác minh tiêu chuẩn chính trị | M03 | Đầy đủ | Bắt buộc nhận xét mục IV và người ký (Trưởng Công an cấp xã) (KS07); ghi nhật ký giá trị trước/sau. Hệ thống không tự đánh giá chính trị |
| 03.05 | Xét duyệt công dân đủ điều kiện nhập ngũ | M03 | Đầy đủ | Xét 6 điều kiện, ghi lý do từng điều kiện không đủ; trạng thái DU_THAO → HD_THONG_QUA; mã kiểm tra (KS08) |
| 04.01 | Chốt quân số gọi nhập ngũ | M04 | Đầy đủ | Chọn chính thức, dự phòng trong số đã thông qua. Bắt buộc số quyết định tỉnh; không vượt chỉ tiêu (KS09); kiểm tra mã (KS08) → TINH_PD |
| 04.02 | Lập lệnh gọi nhập ngũ | M04 | Đầy đủ | Lập lệnh cho diện chính thức: giao trước 15 ngày, có mặt không sau ngày giao quân, kiểm tra mã. In theo khuôn mẫu MB09 (Hình 1.13) |
| 04.03 | Cập nhật kết quả giao nhận quân | M04 | Đầy đủ | Ghi đã giao hoặc vắng khi đã đến ngày giao quân. Đã giao → đã nhập ngũ, ghi năm nhập ngũ và đơn vị |
| 04.04 | Bù đổi quân số | M04 | Đầy đủ | Lập lệnh bổ sung bằng công dân dự phòng chưa có lệnh, thay lệnh bị trả về chưa được bù (KS10, so_lenh_thay) |
| 05.01 | Lập báo cáo công dân đủ điều kiện nhập ngũ (MB08) | M05 | Đầy đủ | MB08 chỉ gồm kết quả đã thông qua và đúng mã kiểm tra, cả XETDUYET lẫn PHIEUSUCKHOE. Báo riêng các bản ghi sai mã (KS08, KS12); ghi nhật ký khi xuất; in |
| 05.02 | Lập báo cáo công dân đang phục vụ tại ngũ (MB10) | M05 | Đầy đủ | Báo cáo theo quý hoặc năm. Tại ngũ khi ngày nhập ngũ ≤ cuối kỳ < ngày nhập ngũ + 24 tháng (Điều 21); tổng hợp theo năm nhập ngũ; ghi nhật ký khi xuất; in |
| 00.01 | Quản lý tài khoản người dùng | M06 | Đầy đủ | Thêm, khóa, mở tài khoản; đặt lại mật khẩu tạm (bắt đổi ở lần đăng nhập sau) |
| 00.02 | Phân quyền cho nhóm | M06 | Đầy đủ | Cấp hoặc thu hồi quyền A/nA theo nhóm (PHANQUYEN) |
| 00.03 | Theo dõi nhật ký đăng nhập | M06 | Đầy đủ | Xem nhật ký đăng nhập, gồm cả lần thất bại và lần bị khóa |
| 00.04 | Theo dõi nhật ký hoạt động | M06 | Đầy đủ | Xem và lọc nhật ký hoạt động (giá trị trước/sau) |
| 00.05 | Quản lý danh mục | M06 | Đầy đủ | Thêm thôn, chỉ tiêu sức khỏe, trường hợp miễn hoặc tạm hoãn (kiểm tra mã, căn cứ) |
| 00.06 | Sao lưu dữ liệu | M06 | Đầy đủ | Sao lưu trực tuyến bằng SQLite backup API (KS13). Phục hồi từ bản sao lưu; trước khi phục hồi tự sao lưu dữ liệu hiện tại và giữ lại nhật ký phát sinh sau bản sao lưu |
| 00.07 | Kiểm tra toàn vẹn dữ liệu | M06 | Đầy đủ | Tính lại mã HMAC của B12, B13; liệt kê các bản ghi bị sửa ngoài chương trình |
| 07.01 | I – Đối chiếu nguồn dân cư | M07 | Đầy đủ | Tải tệp CSV (hoặc dùng tệp giả lập mặc định), đối chiếu theo số CCCD → KHOP/MOI/LECH (B21). Kiểm tra từng dòng, báo số dòng lỗi; ghi nhật ký |
| 07.02 | I – Phân tích nguồn theo thôn | M07 | Đầy đủ | Theo từng thôn: nguồn trong tuổi, tạm hoãn, tỷ lệ đạt các đợt trước, dự kiến đạt, số đủ 17 tuổi trong 3 năm tới (lấy cả từ tệp dân cư); so với chỉ tiêu |
| 07.03 | S – Giám sát, cảnh báo | M07 | Đầy đủ | 7 quy tắc của Bảng 6.3, quét khi bấm và tự quét lần đăng nhập đầu trong ngày (Bảng 6.1). Không sinh trùng khi cảnh báo còn mở (có chỉ mục duy nhất); đóng cảnh báo; trang chủ hiện số cảnh báo mở |
| 07.04 | R – Xác minh tại địa bàn | M07 | Đầy đủ | Giao nhiệm vụ từ cảnh báo mở hoặc dòng LECH ở 07.01, có nội dung, người thực hiện, hạn; báo quá hạn. Ghi kết quả thì cảnh báo gốc tự đóng; ghi nhật ký |
| – | | – | Chưa làm | Đăng ký NVQS trực tuyến qua Cổng dịch vụ công: cần kết nối hệ thống của Nhà nước, ngoài phạm vi bài |
| – | | – | Chưa làm | Ký số văn bản, gửi báo cáo điện tử lên cấp trên: cần chứng thư số, hạ tầng truyền nhận chính thức |

**Tổng hợp:** 32 chức năng làm đầy đủ, 0 một phần, 2 nội dung chưa làm. Chương 5 ghi 23 đầy đủ và 9 một phần; 9 chức năng nay đã đầy đủ:
- 01.01: có danh sách riêng theo Điều 13, 14.
- 01.02, 01.03, 04.02: in đúng khuôn mẫu MB02, MB04, MB09.
- 00.05: danh mục trường hợp sửa được.
- 00.06: phục hồi ngay trong chương trình.
- 07.01: theo đúng cách làm ở mục 6.2.1 (nhập tệp CSV). Việc kết nối CSDL quốc gia về dân cư nằm ngoài đặc tả.
- 07.03: tự quét khi đăng nhập.
- 02.04: có danh sách công khai kết quả phân loại sức khỏe trong 20 ngày (khoản 6 Điều 40).

## 2. Kết quả kiểm thử

Lệnh chạy: `.venv/bin/pytest -q`. Kết quả: **326 passed**.

| Tệp | Số test | Nội dung |
|---|---|---|
| tests/test_smoke.py | 27 | 4 nhóm × 32 chức năng: GET đúng quyền (200 và trang ghi mã BFD, hoặc 403). POST không có quyền thì bị chặn và nội dung CSDL không đổi. POST có quyền không gây lỗi 500. Menu chỉ hiện chức năng được cấp; tra cứu hồ sơ (QHS); chưa đăng nhập → trang đăng nhập; thiếu CSRF → 400 |
| tests/test_flow.py | 16 | Luồng 10 bước đợt 2027 qua giao diện: đăng ký → khám, chốt → chính trị → tạm hoãn, xét, thông qua → chốt quân số → lệnh gọi → giao quân → phúc tra trả về, bù đổi → MB08, MB10. KS01 – KS13 mỗi giải pháp có ít nhất một trường hợp bị chặn, kiểm tra đúng thông báo kiểm soát |
| tests/test_m01.py … test_m07.py | 219 | Kiểm thử từng phân hệ, gồm các test hồi quy cho mọi lỗi tìm ra khi code review |
| tests/test_in.py | 15 | Trang in MB02, MB04, MB09: quyền, nội dung, nhật ký, 404, lệnh đã trả về không in lại |
| tests/test_csdl.py, test_khoitao.py | 28 | Lược đồ, trigger, ràng buộc, dữ liệu giả lập, khởi tạo |
| tests/test_tongquan.py | 21 | Trang chủ: tiến độ 10 bước theo dữ liệu, việc cần làm và liên kết theo quyền, cảnh báo ghi bằng lời, ngày dd/mm/yyyy; trang không có quyền; nút chốt quân số khi danh sách rỗng; giao diện không hiển thị mã chức năng (menu, đầu trang, trang chủ, thông báo), mã đổi thành tên chức năng có liên kết theo quyền; thông báo không lộ mã KS, mã công dân, mã trạng thái; nhật ký hoạt động hiện bằng lời |

Minh chứng giải pháp kiểm soát, bổ sung cho Bảng 5.5:

| KS | Trường hợp bị chặn (tests/test_flow.py) | Vị trí trong chương trình |
|---|---|---|
| KS01 | Sai 5 lần → khóa tạm; mật khẩu lưu băm PBKDF2 | `app.xu_ly_dang_nhap`, `core.hash_pw` |
| KS02 | Y tế (N3) gọi 03.05 → 403; ma trận 4 nhóm × 32 chức năng | `kiemsoat.need`, PHANQUYEN |
| KS03 | Trùng CCCD → "KS03: Số CCCD … đã có" | `core.check_cd`, 02.04 kiểm miền giá trị |
| KS04 | Chuyển đi công dân đã nhập ngũ bị chặn, không ghi nhật ký; mọi thao tác hợp lệ đều có nhật ký | `kiemsoat.log` |
| KS05 | Đơn tạm hoãn thiếu giấy tờ | `m03._kiem_don` |
| KS06 | Sửa kết quả khám đã chốt | `m02._ket_qua_kham`, trigger `trg_phieusk_chot` |
| KS07 | Kết luận chính trị thiếu nhận xét và người ký | `m03._chinh_tri` |
| KS08 | Bản ghi xét duyệt bị sửa ngoài chương trình → không chốt được | `core.xd_dung_ma`, `m04._kiem_chot` |
| KS09 | Giấy triệu tập giao dưới 15 ngày | `core.kiem_15` |
| KS10 | Bù đổi cho lệnh không bị trả về | `m04` 04.04 |
| KS11 | Gửi ma_nd/ten_nd giả mạo → hệ thống vẫn lưu người trong phiên | `kiemsoat.stamp` |
| KS12 | N1 xem MB08 → 403; MB08 loại bản ghi sai mã | `m05.bao_cao_mb08` |
| KS13 | N1 sao lưu → 403; N4 sao lưu → có tệp và nhật ký "Sao lưu" | `m06` 00.06 |

Rà soát cuối (giai đoạn 12):
- Xóa CSDL, chạy lại `seed.py`, đăng nhập lần lượt 4 tài khoản và duyệt 43 trang mỗi tài khoản: **không có lỗi 500**.
- Đã chạy `/code-review` sau mỗi giai đoạn; mọi phát hiện đều đã sửa và có test hồi quy (ghi trong `PROGRESS.md`).
- `/security-scan` (AgentShield, chỉ quét cấu hình tác tử): từ C 60/100 lên B 79/100, rồi **A 95/100** sau khi thu hẹp quyền trong `.claude/settings.json`: bỏ `python:*`, `py:*`, `pip:*` và các wildcard `.venv/Scripts`; chỉ cho phép đúng các lệnh của quy trình (`pip install -r requirements.txt`, `python gen_schema.py`, `python seed.py`, `python app.py`, `pytest -q` trong `.venv`, cho macOS và Windows). Còn 1 mức cao và 2 mức trung bình, giữ có chủ đích: quy trình cần cả Bash, Edit, Write; chặn ghi `> /dev/` sẽ chặn luôn `> /dev/null`; PreToolUse hook đã có ở cấp toàn cục (ECC).
- Rà soát thủ công mã ứng dụng theo OWASP không thấy lỗi mức cao hoặc trung bình:
  - SQL tham số hóa;
  - không dùng `|safe`;
  - CSP không cho script/style nội dòng;
  - CSRF cho mọi form;
  - debug tắt;
  - khóa bí mật nằm ngoài mã;
  - tên tệp phục hồi được kiểm bằng regex;
  - tệp tải lên ≤ 2 MB và được kiểm từng dòng.

## 3. Khác biệt so với chương 5

| Nội dung chương 5 | Chương trình thực tế | Lý do |
|---|---|---|
| Bảng 5.2: `app.py` chứa 21 + 7 + 4 chức năng; `views.py` chứa MB08, MB10 | Mỗi phân hệ một tệp `m01.py` … `m07.py` (Blueprint). Thêm `kiemsoat.py` (need/log/stamp) và `printing.py` (MB02, MB04, MB09). `views.py` chỉ giữ menu và bộ lọc; MB08, MB10 nằm ở `m05.py` | Mỗi tệp dưới 800 dòng, dễ kiểm thử. Lớp kiểm soát dùng chung tránh lặp mã |
| Bảng 5.2: `smoke.py`, `flow.py`, 16/16 đạt | `tests/test_smoke.py`, `tests/test_flow.py` và 13 tệp test khác, 320/320 đạt | Chạy bằng pytest theo CLAUDE.md; mở rộng phạm vi kiểm thử |
| Mã kiểm tra toàn vẹn SHA-256 | HMAC-SHA256 với khóa nằm ngoài CSDL (`instance/secret.key` hoặc `NVQS_SECRET`) | Người sửa trực tiếp CSDL không tự tính lại được mã |
| `matkhau` lưu dạng băm | PBKDF2-SHA256 với 600.000 vòng; cột rộng 200 ký tự | Đủ chỗ cho chuỗi băm có tham số |
| Ràng buộc theo từ điển dữ liệu | Thêm chỉ mục duy nhất `ux_gtt_dangky`, `ux_lenh_chinhthuc` (SQLite coi các NULL là khác nhau), `ux_cb_mo` (không trùng cảnh báo đang mở). Thêm trigger KS06, KS08, KS10 | Kiểm tra ngay ở CSDL, kể cả khi sửa ngoài chương trình |
| Nhật ký hoạt động | Chốt kết quả khám ghi "Duyệt"; kiểm tra toàn vẹn và quét cảnh báo ghi "Kiểm tra"; in mẫu biểu ghi "Xuất báo cáo"; phục hồi ghi "Phục hồi" | Giữ đúng danh mục `hanhdong` đã thiết kế |
| Quyền 07.03 | Chỉ N1 được cấp (Q0703) | Theo mục 6.3.2 và 6.4.4: N1 giao xác minh từ cảnh báo |
| Giao diện (Hình 5.1 – 5.23, 6.1 – 6.4) | Thiết kế lại toàn bộ bố cục, dùng được trên máy tính và điện thoại: menu theo nhóm có ô tìm chức năng (ngăn kéo trên điện thoại); trang chủ hiện tiến độ 10 bước của đợt, việc cần làm theo quyền, cảnh báo ghi bằng lời; bảng dài có ô lọc; sửa theo từng dòng bằng khung mở rộng, lỗi kiểm tra thì mở lại đúng dòng với giá trị vừa nhập; chọn nhiều dòng có thanh thao tác; ngày dạng dd/mm/yyyy; mỗi phân hệ một màu và biểu tượng, đầu trang có thanh tiến độ bước, công dân có ảnh chữ cái, danh sách trống có minh họa; **không hiển thị mã chức năng** (Bảng 5.4 vẫn đối chiếu được qua tiêu đề tab); không hiển thị mã nội bộ: mã KS trong thông báo (giữ ở thuộc tính data-ks), mã công dân, phiếu, đơn, xét duyệt (thay bằng họ tên), mã trạng thái, tên bảng, số hiệu mẫu biểu. Trang quản trị viết cho người không chuyên: tài khoản dạng thẻ, mật khẩu tạm hiện một lần; phân quyền bằng công tắc theo vai trò (thay ma trận A/nA), có cảnh báo khi rời trang chưa lưu; nhật ký hoạt động theo ngày, mỗi thay đổi ghi "trước → sau" bằng lời (thay chuỗi JSON). Trường, bảng và thông báo kiểm soát giữ đúng nội dung các hình. **Ảnh chụp màn hình chương 5, 6 cần chụp lại** | Người dùng quyết định ngày 05/12/2026: tối ưu trải nghiệm trước rồi đến giao diện, không cần giống ảnh chụp |
| Kết luận chính trị | Chỉ có giá trị cho đợt khi xác minh trong năm thực hiện đợt đó (từ 01/01 năm trước năm tuyển quân) | Bảng 4.6 bước 4; tránh dùng kết luận của đợt cũ |
| 02.05, 04.03, 04.04 | Chỉ ghi được cho đợt đang ở bước 9, tức đợt gần nhất đã đến ngày giao quân | Tránh sửa dữ liệu của đợt đã xong |
| Bù đổi (KS10) | Chỉ bù cho lệnh bị trả về (TRA_VE). Lệnh vắng (VANG) báo Hội đồng xử lý, không bù | Bảng 6.3 quy tắc TRA_VE, Điều 35 |
| Mã xét duyệt | Bản ghi mới có mã `XD{năm tuyển quân}{số trong mã CD}`; dữ liệu giả lập vẫn dùng `XD#####` | Một công dân mỗi đợt có đúng một mã, không trùng |
| 01.01 Điều 13, 14 | Căn cứ từng người ghi trong nhật ký hoạt động | Từ điển dữ liệu không có cột căn cứ; không thêm cột ngoài thiết kế |
| 07.03 | Chỉ quét cho đợt đang thực hiện (riêng TRA_VE theo đợt ở bước 9), nên trang không có ô chọn đợt như Hình 6.3. Cảnh báo đã đóng mà điều kiện vẫn còn thì lần quét sau sinh lại | Bảng CANHBAO không có cột đợt; mục 6.3.1 chỉ cấm sinh trùng khi cảnh báo còn mở |
| 07.02 | Đếm người đủ 17 tuổi lấy từ tệp dân cư chỉ tính nam, xác định giới tính theo chữ số thứ 4 của số CCCD | Tệp dân cư (mục 6.2.1) không có cột giới tính |
| 07.04 | Ngoài cảnh báo, giao được cả từ dòng LECH của 07.01 (`ma_cb` NULL) | Mục 6.4.1 nêu "thông tin lệch" cần xác minh; B23 cho phép `ma_cb` NULL |
| MB10 | Tính theo lệnh gọi đã giao nhận và ngày giao nhận, không theo tình trạng hiện tại của công dân | In lại báo cáo kỳ cũ vẫn ra cùng kết quả |
| MB09 (Hình 1.13) | Khối ký ghi người ký trong dữ liệu ("Chủ tịch UBND xã"), không phải "Chỉ huy trưởng quân sự" như ảnh mẫu | Người ký lệnh lấy từ dữ liệu của chức năng 04.02 |
| Hình 6.1 (khớp 11, chưa có 76, lệch 1) | Tệp giả lập 46 dòng: khớp 38, chưa có 6, lệch 2 | Tệp sinh từ chính hồ sơ giả lập của `seed.py` |
| Mã đợt không tồn tại | Báo 404 "Không có đợt tuyển quân này", không lặng lẽ chuyển sang đợt hiện tại | Tránh ghi nhầm đợt khi form cũ hoặc bị sửa |
| Lệnh chạy PowerShell | README có lệnh cho cả macOS/Linux và PowerShell | Máy phát triển là macOS |
| Lệnh đã trả về hoặc đã bù đổi | Không in lại MB09 (trả 409) | KS10: tránh hai lệnh trông như hợp lệ cho cùng một suất |
