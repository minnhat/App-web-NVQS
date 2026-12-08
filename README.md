# Quản lý hồ sơ nghĩa vụ quân sự cấp xã

Ứng dụng Flask, Jinja và SQLite chạy trên localhost. Đặc tả dùng để triển khai là `../BTL_NVQS.docx`. Dữ liệu cài sẵn phục vụ diễn tập.

## Lần đầu trên Windows

Mở PowerShell ở `Web_NVQS`. Cần Python 3.10 trở lên và kết nối để cài các gói lần đầu.

```powershell
Set-Location .\App-web-NVQS
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe seed.py
.\.venv\Scripts\python.exe app.py
```

Lệnh seed tạo mới `data/nvqs.db` và từ chối ghi đè tệp đã có. Với bộ dữ liệu riêng, đặt `$env:NVQS_DB` thành đường dẫn tuyệt đối tới DB trước khi chạy. Giữ khóa tương ứng ở `instance/secret.key` hoặc dùng cùng giá trị `NVQS_SECRET` như lần khởi tạo.

Bạn có thể đặt `$env:NVQS_TEN_XA` thành tên đơn vị đầy đủ (gồm xã hoặc phường) trước khi chạy. Báo cáo do hệ thống lập để trống phần tên địa phương nếu chưa có cấu hình này.

## Mở lại hằng ngày

Từ `Web_NVQS` chạy hai lệnh dưới đây. Máy đã có DB và khóa sẽ nâng cấp cấu trúc khi ứng dụng kết nối. Khi chuyển máy, đóng Flask rồi chép cả DB, khóa và các bản sao lưu cùng nhau.

```powershell
Set-Location .\App-web-NVQS
.\.venv\Scripts\python.exe app.py
```

Mở http://127.0.0.1:5000. Tài khoản giả lập theo thứ tự N1–N4 là `troly`, `hoidong`, `yte`, `quantri`, dùng mật khẩu `Demo@2026`. Bấm Ctrl+C tại PowerShell để dừng. Giao diện, biểu tượng và phông hệ thống đều dùng tài nguyên cục bộ.

## Nguồn giao diện

- Ảnh đăng nhập `frontend/static/images/tien-tan-binh-2024.jpg` do Báo Quân đội nhân dân ghi nhận, đăng trong bài về ngày giao nhận quân 25/2/2024. Ảnh được căn khung bằng CSS. [Bài đăng trên Báo Điện tử Chính phủ](https://baochinhphu.vn/hom-nay-thanh-nien-30-dia-phuong-len-duong-nhap-ngu-102240225163543231.htm)
- Phù hiệu nền xanh hình khiên `frontend/static/images/phu-hieu-quan-doi.svg` của Thongth4992 và LeenoDT, dùng nguyên bản SVG theo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Nguồn trên Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Sleeve_Insignia_of_People%27s_Army_of_Vietnam_%282020s%29_Vector_Version.svg)
- CSS menu áp dụng mẫu đường phân cách và đánh dấu mục hiện hành từ USWDS Side navigation. Màu, khoảng cách và chữ được chỉnh trong stylesheet của NVQS. [Mã nguồn USWDS](https://github.com/uswds/uswds/tree/develop/packages/usa-sidenav) · [Giấy phép CC0](https://github.com/uswds/uswds/blob/develop/LICENSE.md)

## Kiểm thử

Trong thư mục `App-web-NVQS` sau khi cài môi trường:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Pytest dựng DB giả lập trong thư mục tạm và chép một bản cho mỗi ca. Trình duyệt có thể in ra PDF bằng chức năng In trên trang chứng từ hoặc báo cáo.

## Tìm mã nguồn

| Vị trí | Nội dung |
|---|---|
| `gen_schema.py`, `schema.sql` | Sinh lược đồ B01 – B23 (`python gen_schema.py`) |
| `core.py` | Kết nối CSDL, băm mật khẩu (KS01), mã kiểm tra toàn vẹn (KS06, KS08), độ tuổi Điều 30, nguồn sơ tuyển |
| `rights.py` | Danh mục chức năng, quyền và phân quyền mặc định N1 – N4 |
| `app.py` | Khởi động, đăng nhập, phân quyền, nhật ký, tra cứu hồ sơ; đăng ký các phân hệ |
| `views.py` | Giao diện chung các trang (menu, bộ lọc hiển thị) |
| `seed.py`, `data/demo/` | Tạo CSDL, dữ liệu giả lập và CSV dân cư giả lập |
| `backend/m01.py`–`m07.py` | Phân hệ M01 – M07 (Bảng 5.3); MB08, MB10 ở `m05.py` |
| `backend/bieumau.py`, `backend/chungtu.py`, `backend/ghibang.py` | Chứng từ nguồn, phiên bản, bản đính kèm; ghi kết quả vào bảng B06 – B14 |
| `backend/kiemsoat.py` | Kiểm tra quyền từ phiên và ghi nhật ký |
| `frontend/templates/`, `frontend/static/` | Jinja, mẫu in, CSS và JS |
| `database/migrations/`, `database/upgrade.py` | Thay đổi sau schema nền, cùng áp dụng cho DB mới và DB đã có |
| `tests/smoke.py`, `tests/flow.py` | Kiểm thử quyền 4 nhóm; luồng 10 bước và KS01 – KS13 (cùng các `tests/test_*.py`) |
| `data/nvqs.db`, `instance/secret.key`, `backups/` | DB đang dùng, khóa riêng của máy và bản sao lưu |
| `tests/`, `docs/` | Pytest và tài liệu chuyên đề của các phiên bản trước |

Các mẫu MB02 và MB09 mở từ số chứng từ đã tiếp nhận. MB04 mở từ hồ sơ đăng ký. MB08 và MB10 ở nhóm Báo cáo. Với dữ liệu cũ, đối chiếu bản gốc khi thông tin cơ quan hoặc chức danh còn thiếu.


## Nhập hồ sơ và dùng tệp

- **N1:** Từ Hồ sơ công dân → Danh sách đăng ký, chọn **Nhập bộ hồ sơ Excel**. Mở mục Cột Excel và mã thôn, điền ba trang hồ sơ, lý lịch, tự khai sức khỏe với cùng CCCD rồi tải một tệp .xlsx. Hệ thống thêm hồ sơ nguồn, giữ dữ liệu đã có và đưa phần tự khai đến màn hình sơ tuyển của N3. **Đăng ký lần đầu** dùng hồ sơ này để nhập phiếu chính thức và ghi MB04. **Giấy gọi và kết quả nhận về** tập hợp giấy gọi, quyết định đã ban hành và bảng kết quả do N2, N3 chuyển.
- **N2:** Ghi kết quả xác minh, đề nghị, biên bản xét duyệt và xuất MB08.
- **N3:** Chọn công dân trên màn hình sơ tuyển để xem phần tự khai đã nộp. Ghi kết luận sơ tuyển, khám hoặc phúc tra theo chứng từ chuyên môn.
- **N4:** Các nhánh tài khoản và quyền, nhật ký, danh mục và dữ liệu.

Với danh sách hành chính hoặc rà soát, CSV một cột **ma_cd** dùng các mã hồ sơ đã tồn tại. Với danh sách phê duyệt, tải một bản gốc. Hệ thống lấy các mã trực tiếp từ CSV một cột hoặc từ các công dân đã chọn khi bản gốc là PDF, Word hay ảnh.

Chức năng in trong ứng dụng chỉ dành cho MB02, MB04, MB08, MB09 và MB10. MB01 dùng để đối chiếu. MB03, MB05, MB06 và MB07 được xem dưới dạng dữ liệu đã tiếp nhận, hoặc tải lại tệp gốc đã gửi.
