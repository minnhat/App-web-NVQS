// Hành vi nhỏ phía trình duyệt (không inline script để giữ Content-Security-Policy chặt).
document.addEventListener("DOMContentLoaded", function () {
  // Tự gửi form khi đổi lựa chọn (chọn đợt, chọn công dân)
  document.querySelectorAll("select.autosubmit").forEach(function (el) {
    el.addEventListener("change", function () { el.form.submit(); });
  });
  // Hỏi xác nhận trước thao tác không hoàn tác được
  document.querySelectorAll("form.confirm").forEach(function (f) {
    f.addEventListener("submit", function (e) {
      if (!window.confirm(f.dataset.confirm || "Xác nhận thực hiện?")) { e.preventDefault(); }
    });
  });
  // Nút in trên trang in khuôn mẫu
  document.querySelectorAll("[data-print]").forEach(function (b) {
    b.addEventListener("click", function () { window.print(); });
  });
});
