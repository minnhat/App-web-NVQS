# Hướng dẫn cài đặt và test

Tài liệu cho người tham gia test tìm lỗi chương trình **Quản lý công dân thực hiện nghĩa vụ quân sự cấp xã**
(bản minh họa web, Flask + SQLite).

> **Mọi dữ liệu trong chương trình đều là giả lập.** Họ tên, số CCCD do máy sinh ngẫu nhiên.
> Không nhập dữ liệu thật của bất kỳ ai khi test.

---

## 1. Chuẩn bị

- **Python 3.10 trở lên** (đã chạy thử với 3.12). Kiểm tra: `python3 --version` (Windows: `py --version`).
  Chưa có thì tải ở https://www.python.org/downloads/ – trên Windows nhớ tích **"Add Python to PATH"** khi cài.
  > **macOS:** `python3` có sẵn của máy thường là **3.9 – không dùng được**. Cài Python mới từ python.org
  > (hoặc `brew install python@3.12`), rồi ở bước 3 thay `python3` bằng `python3.12`
  > (ví dụ `python3.12 -m venv .venv`). Lỡ tạo `.venv` bằng 3.9 thì xóa thư mục `.venv` và tạo lại.
- **Git** để tải mã nguồn (hoặc tải tệp ZIP trên GitHub: nút **Code → Download ZIP**).
- Trình duyệt Chrome, Edge, Firefox hoặc Safari bản mới.
- Không cần Internet khi chạy chương trình.

## 2. Tải mã nguồn

```bash
git clone <địa-chỉ-repo-GitHub>
cd NVQS-App
```

## 3. Cài đặt (chỉ làm một lần)

**macOS / Linux**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python seed.py
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python seed.py
```

Lệnh `seed.py` tạo cơ sở dữ liệu giả lập (`data/nvqs.db`): 6 thôn, 138 công dân, 3 đợt tuyển quân 2025 – 2027.
Chạy xong sẽ thấy dòng `Đã tạo .../data/nvqs.db`.

> Windows báo lỗi "running scripts is disabled"? Các lệnh trên không cần kích hoạt môi trường ảo nên thường không gặp.
> Nếu vẫn gặp, chạy một lần: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## 4. Chạy chương trình

Nên cố định **ngày nghiệp vụ 04/12/2026** để dữ liệu giả lập khớp tiến độ (đợt 2027 đang ở bước 3 – 4 trong 10 bước):

**macOS / Linux**

```bash
NVQS_TODAY=2026-12-04 .venv/bin/python app.py
```

**Windows (PowerShell)**

```powershell
$env:NVQS_TODAY="2026-12-04"; .venv\Scripts\python app.py
```

Mở trình duyệt vào **http://127.0.0.1:5000**. Dừng chương trình: bấm `Ctrl + C` trong cửa sổ dòng lệnh.

Cổng 5000 bị chiếm (trên macOS thường do AirPlay Receiver)? Đổi sang cổng khác, ví dụ 5050:

```bash
NVQS_TODAY=2026-12-04 NVQS_PORT=5050 .venv/bin/python app.py                       # macOS / Linux
```

```powershell
$env:NVQS_TODAY="2026-12-04"; $env:NVQS_PORT="5050"; .venv\Scripts\python app.py   # Windows
```

rồi mở http://127.0.0.1:5050.

**Test trên điện thoại** (điện thoại và máy tính cùng mạng Wi-Fi): thêm biến `NVQS_HOST=0.0.0.0`
(PowerShell: `$env:NVQS_HOST="0.0.0.0"`), rồi trên điện thoại mở `http://<IP-máy-tính>:5000`.
Chỉ làm vậy trong mạng tin cậy (nhà, phòng lab).

## 5. Tài khoản test

Cả 4 tài khoản dùng chung mật khẩu **`Demo@2026`**.

| Tên đăng nhập | Vai trò | Làm được gì |
|---|---|---|
| `troly` | Trợ lý Quân lực | Phần lớn nghiệp vụ: danh sách nguồn, giấy triệu tập, đăng ký lần đầu, biến động, tiếp nhận đơn tạm hoãn / tình nguyện, ghi quyết định cấp tỉnh, chốt quân số, lệnh gọi nhập ngũ, giao nhận quân, bù đổi, báo cáo tại ngũ, đối chiếu dân cư, giám sát cảnh báo, xác minh |
| `hoidong` | Hội đồng NVQS cấp xã | Xét đề nghị tạm hoãn, miễn; xác minh chính trị; xét duyệt, thông qua danh sách đủ điều kiện; báo cáo đủ điều kiện nhập ngũ; phân tích nguồn theo thôn |
| `yte` | Bộ phận y tế | Sơ tuyển, nhập kết quả khám sức khỏe, chốt kết quả, danh sách công khai kết quả khám, phúc tra |
| `quantri` | Quản trị hệ thống | Tài khoản, phân quyền, nhật ký đăng nhập / hoạt động, danh mục, sao lưu – phục hồi, kiểm tra toàn vẹn dữ liệu (không có chức năng nghiệp vụ) |

Lưu ý:
- Mỗi tài khoản chỉ thấy menu của vai trò mình. Muốn đăng nhập 2 tài khoản cùng lúc, dùng thêm cửa sổ ẩn danh
  hoặc trình duyệt khác.
- **Nhập sai mật khẩu 5 lần → tài khoản bị khóa 15 phút.** Muốn mở ngay: đăng nhập `quantri` →
  *Quản lý tài khoản người dùng* → **Mở khóa**.
- Không thao tác 30 phút thì phiên hết hạn, phải đăng nhập lại.
- Tài khoản mới do `quantri` tạo sẽ phải đổi mật khẩu tạm ở lần đăng nhập đầu.

## 6. Gợi ý kịch bản test

1. **Phân quyền:** đăng nhập từng tài khoản, đối chiếu menu với bảng ở mục 5. Thử gõ thẳng địa chỉ một trang
   không được cấp quyền (ví dụ đăng nhập `yte` rồi mở `/quan-tri/tai-khoan`) → phải bị chặn.
2. **Đăng ký nguồn (`troly`):** thêm công dân mới; thử CCCD sai (không đủ 12 số, trùng người đã có), tuổi chưa đủ 17
   → hệ thống phải từ chối và báo rõ lý do.
3. **Giấy triệu tập:** đặt ngày có mặt cách ngày giao giấy dưới 15 ngày → phải bị chặn.
4. **Khám sức khỏe (`yte`):** nhập điểm ngoài 1 – 6, chiều cao ngoài 100 – 250 cm → phải báo lỗi;
   chốt kết quả rồi thử sửa lại → không được sửa.
5. **Xét duyệt (`hoidong`):** ghi xác minh chính trị thiếu nhận xét hoặc người ký → phải báo lỗi;
   xét → thông qua danh sách.
6. **Gọi nhập ngũ (`troly`):** chốt số chính thức vượt chỉ tiêu → phải bị chặn; lập và in lệnh gọi.
7. **Quản trị (`quantri`):** tạo tài khoản, khóa / mở khóa, cấp lại mật khẩu; tắt một chức năng của vai trò rồi
   đăng nhập vai trò đó để kiểm tra menu (test xong nhớ bật lại); xem nhật ký hoạt động; sao lưu rồi phục hồi.
8. **Giao diện:** thu nhỏ cửa sổ hoặc mở trên điện thoại; kiểm tra chữ bị tràn, nút khó bấm, bảng khó đọc.
9. **Trang in:** các nút *In giấy*, *In lệnh*, báo cáo → xem bản in (Ctrl/Cmd + P) có đúng khuôn mẫu không.

## 7. Đưa dữ liệu về ban đầu

Test làm dữ liệu rối? Dừng chương trình (`Ctrl + C`) rồi chạy lại:

```bash
.venv/bin/python seed.py            # Windows: .venv\Scripts\python seed.py
```

Lệnh này xóa và tạo lại toàn bộ dữ liệu giả lập (tài khoản, mật khẩu, phân quyền cũng về như mục 5).

## 8. Chạy bộ test tự động (không bắt buộc)

```bash
.venv/bin/pytest -q                 # Windows: .venv\Scripts\pytest -q
```

Kết quả mong đợi: `326 passed`. Nếu có test lỗi trên máy bạn, gửi kèm toàn bộ phần chữ in ra khi báo lỗi.

## 9. Báo lỗi

Tạo **Issue** trên GitHub, mỗi lỗi một issue, theo mẫu:

```text
Tiêu đề: [Trang / chức năng] Mô tả ngắn lỗi

Tài khoản: troly / hoidong / yte / quantri
Trang: (tên trang hoặc địa chỉ, ví dụ /suc-khoe/0204)
Thiết bị, trình duyệt: (ví dụ Windows 11 – Chrome; iPhone – Safari)

Các bước làm:
1. ...
2. ...

Kết quả mong đợi: ...
Kết quả thực tế: ...

Ảnh chụp màn hình: (đính kèm nếu có)
Lỗi trong cửa sổ dòng lệnh: (dán nếu có, ví dụ khi trang báo "Internal Server Error")
```

Không dán nội dung tệp `instance/secret.key` hay tệp CSDL `data/nvqs.db` vào issue.
