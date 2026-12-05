// Hành vi phía trình duyệt – tăng cường dần: tắt JS thì mọi chức năng vẫn chạy bằng form thường.
// Không dùng inline script để giữ Content-Security-Policy chặt (script-src 'self').
(function () {
  "use strict";

  var SO_DONG_TOI_THIEU_DE_LOC = 8;   // bảng ít dòng hơn thì không cần ô tìm

  function chuan(s) {   // so khớp không phân biệt hoa thường, dấu tiếng Việt
    return (s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d");
  }

  // ---- Menu: ngăn kéo trên điện thoại ----
  function khoiTaoMenu() {
    var nut = document.querySelector("[data-nav-toggle]");
    if (!nut) { return; }
    function dat(mo) {
      document.body.classList.toggle("nav-open", mo);
      nut.setAttribute("aria-expanded", mo ? "true" : "false");
      nut.setAttribute("aria-label", mo ? "Đóng menu chức năng" : "Mở menu chức năng");
    }
    nut.addEventListener("click", function () { dat(!document.body.classList.contains("nav-open")); });
    document.querySelectorAll("[data-nav-close]").forEach(function (el) {
      el.addEventListener("click", function () { dat(false); });
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && document.body.classList.contains("nav-open")) { dat(false); nut.focus(); }
    });
    // Mục đang mở luôn nằm trong vùng nhìn thấy của menu
    var dangMo = document.querySelector(".menu-item.active");
    if (dangMo && dangMo.scrollIntoView) { dangMo.scrollIntoView({ block: "nearest" }); }
  }

  // ---- Menu: tìm chức năng theo mã hoặc tên; phím "/" để tìm ----
  function khoiTaoTimChucNang() {
    var o = document.querySelector("[data-nav-filter]");
    if (!o) { return; }
    var rong = document.querySelector("[data-nav-empty]");
    o.addEventListener("input", function () {
      var q = chuan(o.value.trim()), conLai = 0;
      document.querySelectorAll(".menu-group").forEach(function (g) {
        var thay = 0;
        g.querySelectorAll(".menu-item").forEach(function (a) {
          var khop = !q || chuan(a.textContent).indexOf(q) !== -1;
          a.hidden = !khop;
          if (khop) { thay++; }
        });
        g.hidden = thay === 0;
        if (q && thay) { g.open = true; }
        conLai += thay;
      });
      if (rong) { rong.classList.toggle("on", conLai === 0); }
    });
    o.addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        var dau = document.querySelector(".menu-item:not([hidden])");
        if (dau) { e.preventDefault(); window.location.href = dau.href; }
      }
    });
    document.addEventListener("keydown", function (e) {
      var t = e.target.tagName;
      if (e.key === "/" && t !== "INPUT" && t !== "TEXTAREA" && t !== "SELECT") {
        e.preventDefault();
        if (window.matchMedia("(max-width: 960px)").matches) {
          var nut = document.querySelector("[data-nav-toggle]");
          if (nut && !document.body.classList.contains("nav-open")) { nut.click(); }
        }
        o.focus();
      }
    });
  }

  // ---- Bảng: cuộn ngang trên màn hình hẹp, ô tìm cho bảng dài, dòng bấm được ----
  function khoiTaoBang() {
    document.querySelectorAll("main table").forEach(function (bang) {
      if (bang.closest(".print-page") || bang.closest(".table-wrap")) { return; }
      var boc = document.createElement("div");
      boc.className = "table-wrap";
      bang.parentNode.insertBefore(boc, bang);
      boc.appendChild(bang);

      var dong = Array.prototype.filter.call(bang.rows, function (r) { return !r.querySelector("th"); });
      var coDuLieu = dong.filter(function (r) { return !(r.cells.length === 1 && r.cells[0].colSpan > 1); });
      if (coDuLieu.length < SO_DONG_TOI_THIEU_DE_LOC || bang.hasAttribute("data-no-filter")) { return; }

      var cc = document.createElement("div");
      cc.className = "table-tools";
      var o = document.createElement("input");
      o.type = "search";
      o.placeholder = "Tìm trong bảng…";
      o.setAttribute("aria-label", "Tìm trong bảng");
      var dem = document.createElement("span");
      dem.className = "table-count";
      dem.setAttribute("aria-live", "polite");
      cc.appendChild(o);
      cc.appendChild(dem);
      boc.parentNode.insertBefore(cc, boc);

      var trong = document.createElement("tr");
      trong.className = "table-empty row-hidden";
      var td = document.createElement("td");
      td.colSpan = (bang.rows[0] && bang.rows[0].cells.length) || 1;
      td.textContent = "Không có dòng nào khớp.";
      trong.appendChild(td);
      (bang.tBodies[0] || bang).appendChild(trong);

      function capNhat() {
        var q = chuan(o.value.trim()), thay = 0;
        coDuLieu.forEach(function (r) {
          var khop = !q || chuan(r.textContent).indexOf(q) !== -1;
          r.classList.toggle("row-hidden", !khop);
          if (khop) { thay++; }
        });
        trong.classList.toggle("row-hidden", thay !== 0);
        dem.textContent = q ? ("Hiển thị " + thay + "/" + coDuLieu.length + " dòng") : (coDuLieu.length + " dòng");
      }
      o.addEventListener("input", capNhat);
      capNhat();
    });

    // Dòng có data-href: bấm cả dòng để mở (vẫn giữ liên kết thật trong dòng cho bàn phím)
    document.querySelectorAll("tr[data-href]").forEach(function (r) {
      r.addEventListener("click", function (e) {
        if (e.target.closest("a, button, input, select, textarea, label")) { return; }
        window.location.href = r.getAttribute("data-href");
      });
    });
  }

  // ---- Form: tự gửi khi đổi lựa chọn, hỏi xác nhận, chống bấm gửi hai lần ----
  function khoiTaoForm() {
    document.querySelectorAll("select.autosubmit").forEach(function (el) {
      el.addEventListener("change", function () { el.form.submit(); });
    });
    document.querySelectorAll("form.confirm").forEach(function (f) {
      f.addEventListener("submit", function (e) {
        if (!window.confirm(f.dataset.confirm || "Xác nhận thực hiện?")) { e.preventDefault(); e.stopImmediatePropagation(); }
      });
    });
    document.querySelectorAll("form[method=post], form[method=POST]").forEach(function (f) {
      f.addEventListener("submit", function (e) {
        if (e.defaultPrevented) { return; }
        if (f.dataset.dangGui) { e.preventDefault(); return; }
        f.dataset.dangGui = "1";
        var nut = e.submitter;
        // Khóa nút sau khi trình duyệt đã lấy dữ liệu form (giữ name/value của nút được bấm)
        window.setTimeout(function () {
          if (nut) { nut.classList.add("is-busy"); nut.setAttribute("aria-disabled", "true"); }
        }, 0);
      });
    });
  }

  // ---- Thông báo: nút đóng cho thông báo thành công ----
  function khoiTaoThongBao() {
    document.querySelectorAll(".msg.ok").forEach(function (m) {
      var x = document.createElement("button");
      x.type = "button";
      x.className = "msg-close";
      x.setAttribute("aria-label", "Đóng thông báo");
      x.textContent = "×";
      x.addEventListener("click", function () { m.remove(); });
      m.appendChild(x);
    });
  }

  // ---- Đăng nhập: hiện/ẩn mật khẩu, nhắc Caps Lock ----
  function khoiTaoMatKhau() {
    document.querySelectorAll("[data-pw-toggle]").forEach(function (nut) {
      var o = document.getElementById(nut.getAttribute("aria-controls"));
      if (!o) { return; }
      nut.hidden = false;
      nut.addEventListener("click", function () {
        var hien = o.type === "password";
        o.type = hien ? "text" : "password";
        nut.textContent = hien ? "Ẩn" : "Hiện";
        nut.setAttribute("aria-pressed", hien ? "true" : "false");
        o.focus();
      });
    });
    document.querySelectorAll("[data-capslock]").forEach(function (canh) {
      var o = document.getElementById(canh.getAttribute("data-capslock"));
      if (!o) { return; }
      o.addEventListener("keyup", function (e) {
        canh.classList.toggle("on", !!(e.getModifierState && e.getModifierState("CapsLock")));
      });
    });
  }

  // ---- In ----
  function khoiTaoIn() {
    document.querySelectorAll("[data-print]").forEach(function (b) {
      b.addEventListener("click", function () { window.print(); });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    khoiTaoMenu();
    khoiTaoTimChucNang();
    khoiTaoBang();
    khoiTaoForm();
    khoiTaoThongBao();
    khoiTaoMatKhau();
    khoiTaoIn();
  });
})();
