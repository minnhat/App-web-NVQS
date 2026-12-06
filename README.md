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

## Mở lại hằng ngày

Từ `Web_NVQS` chạy hai lệnh dưới đây. Máy đã có DB và khóa sẽ nâng cấp cấu trúc khi ứng dụng kết nối. Khi chuyển máy, đóng Flask rồi chép cả DB, khóa và các bản sao lưu cùng nhau.

```powershell
Set-Location .\App-web-NVQS
.\.venv\Scripts\python.exe app.py
```

Mở http://127.0.0.1:5000. Tài khoản giả lập theo thứ tự N1–N4 là `troly`, `hoidong`, `yte`, `quantri`, dùng mật khẩu `Demo@2026`. Bấm Ctrl+C tại PowerShell để dừng. Giao diện, biểu tượng và phông hệ thống đều dùng tài nguyên cục bộ.

## Kiểm thử

Trong thư mục `App-web-NVQS` sau khi cài môi trường:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Pytest dựng DB giả lập trong thư mục tạm và chép một bản cho mỗi ca. Trình duyệt có thể in ra PDF bằng chức năng In trên trang chứng từ hoặc báo cáo.

## Tìm mã nguồn

| Vị trí | Nội dung |
|---|---|
| `app.py`, `backend/application.py` | Khởi động, cấu hình, đăng nhập và tra cứu hồ sơ |
| `backend/m01.py`–`m07.py` | Các URL nghiệp vụ, báo cáo, quản trị và ISR |
| `backend/bieumau.py`, `backend/chungtu.py` | Trường dữ liệu nguồn, tiếp nhận, phiên bản và bản đính kèm |
| `backend/kiemsoat.py`, `backend/rights.py` | Quyền từ phiên và nhật ký |
| `frontend/templates/`, `frontend/static/` | Jinja, mẫu in, CSS và JS |
| `database/gen_schema.py` | Sinh `database/schema.sql` bằng `python -m database.gen_schema` |
| `database/migrations/`, `database/upgrade.py` | Thay đổi sau schema nền, cùng áp dụng cho DB mới và DB đã có |
| `data/demo/`, `database/seed.py` | CSV dân cư giả lập và bộ dữ liệu khởi tạo |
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
