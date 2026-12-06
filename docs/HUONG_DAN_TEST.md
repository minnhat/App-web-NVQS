# Hướng dẫn chạy và test (Windows)

Mọi lệnh gõ trong **PowerShell**, tại thư mục dự án (`NVQS-App`). Dữ liệu trong chương trình đều là giả lập.

- **Môi trường** – cài **Python 3.10 trở lên** từ https://www.python.org/downloads/ (khi cài tích ô
  **"Add Python to PATH"**), rồi chạy một lần các lệnh sau để tự cài thư viện và tạo dữ liệu giả lập:

  ```powershell
  py -m venv .venv
  .venv\Scripts\pip install -r requirements.txt
  .venv\Scripts\python seed.py
  ```

- **Chạy web** – chạy lệnh dưới, rồi mở trình duyệt vào http://127.0.0.1:5000 (tắt bằng `Ctrl + C`):

  ```powershell
  $env:NVQS_TODAY="2026-12-04"; .venv\Scripts\python app.py
  ```

  Muốn đưa dữ liệu về ban đầu: tắt web, chạy lại `.venv\Scripts\python seed.py`.

- **Tài khoản test** – mật khẩu chung **`Demo@2026`**:

  | Đối tượng người dùng | Tên đăng nhập |
  |---|---|
  | Trợ lý Quân lực | `troly` |
  | Hội đồng NVQS cấp xã | `hoidong` |
  | Bộ phận y tế | `yte` |
  | Quản trị hệ thống | `quantri` |
