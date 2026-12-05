# HTTT quản lý, điều hành công dân thực hiện NVQS cấp xã/phường

Bài tập lớn học phần 03AB. Đây là bản minh họa web (Flask + SQLite) theo đặc tả `docs/BTL_NVQS.md`:
- 21 chức năng nghiệp vụ, chia thành 5 phân hệ M01 – M05;
- 7 chức năng quản trị (M06);
- 4 chức năng ISR (M07);
- trang in các mẫu MB02, MB04, MB08, MB09, MB10.

**Mọi dữ liệu đều là giả lập.** Họ tên và số CCCD do `seed.py` sinh ngẫu nhiên.

> **Người test tìm lỗi:** đọc [HUONG_DAN_TEST.md](HUONG_DAN_TEST.md) – cài đặt từng bước, lệnh chạy, tài khoản test, kịch bản gợi ý và mẫu báo lỗi.

## Yêu cầu

- Python 3.10 trở lên (đã chạy thử với 3.12). Trên macOS, `python3` có sẵn thường là 3.9: cài bản mới rồi dùng `python3.12 -m venv .venv`.
- Không cần Internet khi chạy. CSS và JS nằm trong `static/`, không dùng CDN.

## Cài đặt và chạy

macOS / Linux:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python seed.py          # tạo data/nvqs.db và data/dan_cu_gia_lap.csv
.venv/bin/python app.py           # mở http://127.0.0.1:5000
```

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python seed.py
.venv\Scripts\python app.py
```

Dữ liệu giả lập dựng theo ngày nghiệp vụ **04/12/2026**, trùng ngày chụp màn hình trong báo cáo; đợt 2027 đang ở bước 3 – 4. Muốn thấy đúng như ảnh chụp, cố định ngày trước khi chạy:

```bash
NVQS_TODAY=2026-12-04 .venv/bin/python app.py              # macOS / Linux
$env:NVQS_TODAY="2026-12-04"; .venv\Scripts\python app.py  # PowerShell
```

## Tài khoản thử

Mật khẩu của cả 4 tài khoản là `Demo@2026`.

| Tài khoản | Nhóm | Chức năng được cấp |
|---|---|---|
| `troly` | N1 – Trợ lý Quân lực | 01.01 – 01.05, 02.01, 02.03, 03.01, 03.03, 04.01 – 04.04, 05.02, 07.01 – 07.04, tra cứu hồ sơ |
| `hoidong` | N2 – Hội đồng NVQS | 03.02, 03.04, 03.05, 05.01, 07.02, tra cứu hồ sơ |
| `yte` | N3 – Bộ phận y tế | 02.02, 02.04, 02.05, tra cứu hồ sơ |
| `quantri` | N4 – Quản trị | 00.01 – 00.07 |

Menu chỉ hiện những chức năng nhóm được cấp. Mỗi lần gọi một route, máy chủ đều kiểm tra quyền trong bảng PHANQUYEN.

## Biến môi trường (đều không bắt buộc)

| Biến | Ý nghĩa | Mặc định |
|---|---|---|
| `NVQS_SECRET` | Khóa bí mật dùng cho phiên đăng nhập và mã kiểm tra HMAC | Tự sinh lần đầu vào `instance/secret.key` (quyền 0600; tệp không đưa vào git) |
| `NVQS_TODAY` | Ngày nghiệp vụ, dạng YYYY-MM-DD | Ngày hệ thống |
| `NVQS_DB` | Đường dẫn CSDL | `data/nvqs.db` |
| `NVQS_HOST`, `NVQS_PORT` | Địa chỉ, cổng máy chủ | `127.0.0.1`, `5000` (chỉ dùng trong mạng nội bộ) |
| `NVQS_DEBUG` | Đặt `1` để bật chế độ debug khi phát triển | tắt |

Đổi khóa bí mật (xóa `instance/secret.key` hoặc đổi `NVQS_SECRET`) thì mã kiểm tra toàn vẹn cũ không còn khớp. Khi đó phải chạy lại `seed.py`.

## Kiểm thử

```bash
.venv/bin/pytest -q                 # 326 test (Windows: .venv\Scripts\pytest -q)
```

- `tests/test_smoke.py`: quyền của 4 nhóm trên cả 32 chức năng, cả GET và POST; menu; tra cứu hồ sơ; CSRF; trường hợp chưa đăng nhập.
- `tests/test_flow.py`: luồng 10 bước của đợt 2027 qua giao diện; KS01 – KS13 mỗi giải pháp có ít nhất một trường hợp bị chặn.
- `tests/test_m01.py` … `test_m07.py`, `test_in.py`, `test_csdl.py`, `test_khoitao.py`: kiểm thử theo từng phân hệ.

## Cấu trúc tệp

| Tệp | Nội dung |
|---|---|
| `gen_schema.py`, `schema.sql` | Sinh lược đồ 25 bảng (B01 – B23, cùng B07.1 và B12.1): PK, FK, CHECK, UNIQUE, trigger KS06/KS08/KS10 |
| `core.py` | Kết nối CSDL, băm mật khẩu (KS01), mã kiểm tra HMAC-SHA256 (KS06, KS08), quy tắc độ tuổi (Điều 30), kiểm tra 15 ngày (KS09) |
| `rights.py` | Danh mục 32 chức năng, bảng QUYEN, phân quyền mặc định N1 – N4 |
| `kiemsoat.py` | Lớp kiểm soát dùng chung: `need()` (KS02), `log()` (KS04), `stamp()` (KS11), chọn đợt |
| `app.py` | Đăng nhập (KS01), trang chủ, tra cứu hồ sơ, đăng ký các phân hệ |
| `views.py` | Menu theo quyền, bộ lọc hiển thị (ngày, ngày giờ, nhãn mã) |
| `giaodien.py`, `static/icons.svg` | Màu và biểu tượng theo phân hệ, thẻ công dân có ảnh chữ cái, đổi mã chức năng trong chữ thành tên chức năng (mã chỉ còn ở tiêu đề tab) |
| `tongquan.py` | Trang chủ: tiến độ 10 bước của đợt (Bảng 1.3), việc cần làm theo quyền |
| `static/style.css`, `static/app.js` | Giao diện co giãn máy tính – điện thoại; JS tăng cường dần (ô tìm chức năng phím `/`, lọc bảng, chọn nhiều dòng, mở lại form khi lỗi), trang vẫn dùng được khi tắt JS |
| `m01.py` … `m07.py` | Phân hệ M01 – M07 (Blueprint); `templates/m01` … `templates/m07` |
| `printing.py`, `templates/in/` | Trang in MB02, MB04, MB09 |
| `seed.py` | Dữ liệu giả lập: 6 thôn, 138 công dân, 3 đợt 2025 – 2027; tệp dân cư giả lập cho 07.01 |
| `tests/` | Kiểm thử bằng pytest |

Báo cáo mức hoàn thành và các điểm khác với chương 5: xem `BAO_CAO_HOAN_THANH.md`.
