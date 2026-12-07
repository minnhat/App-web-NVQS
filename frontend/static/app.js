// Hành vi phía trình duyệt – tăng cường dần: tắt JS thì mọi chức năng vẫn chạy bằng form thường.
// Không dùng inline script để giữ Content-Security-Policy chặt (script-src 'self').
(function () {
  "use strict";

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
          var khop = !q || chuan(a.textContent).indexOf(q) !== -1 || (a.dataset.ma || "").indexOf(q) === 0;   // tên, hoặc mã (data-ma) cho người quen mã BFD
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

  // Chỉ dùng chữ người dùng nhìn thấy. Các nút và biểu mẫu trong dòng không tham gia lọc.
  function cellText(cell) {
    if (!cell) { return ""; }
    if (cell.dataset.filterValue !== undefined) { return cell.dataset.filterValue; }
    var copy = cell.cloneNode(true);
    copy.querySelectorAll("details, select, input, textarea, button, form").forEach(function (x) { x.remove(); });
    return copy.textContent.trim().replace(/\s+/g, " ");
  }

  function sortValue(text) {
    var vi = text.match(/\b(\d{1,2})\/(\d{1,2})\/(\d{4})\b/);
    var iso = text.match(/\b\d{4}-\d{2}-\d{2}\b/);
    var hour = text.match(/\b\d{1,2}:\d{2}(?::\d{2})?\b/);
    if (vi || iso) {
      var day = vi ? vi[3] + "-" + vi[2].padStart(2, "0") + "-" + vi[1].padStart(2, "0") : iso[0];
      return day + " " + (hour ? hour[0].padStart(5, "0") : "");
    }
    return text;
  }

  function makeControl(panel, caption, type) {
    var label = document.createElement("label");
    label.textContent = caption;
    var field = document.createElement(type === "select" ? "select" : "input");
    if (type !== "select") { field.type = type; }
    if (type === "search") { field.placeholder = caption; }
    label.append(field);
    panel.append(label);
    return field;
  }

  function option(field, value, label) {
    field.add(new Option(label, value));
  }

  function recordControls(panel, records, fields, apply, title) {
    panel.className = "table-tools data-tools no-print";
    panel.setAttribute("role", "group");
    panel.setAttribute("aria-label", title || "Lọc và sắp xếp dữ liệu");
    var search = makeControl(panel, "Tìm trong danh sách", "search");
    var filters = fields.filter(function (field) { return field.type !== "sort"; }).map(function (field) {
      var input = makeControl(panel, field.label, field.type);
      if (field.type === "select") {
        option(input, "", "Tất cả");
        var values = new Set(field.options || records.map(function (r) { return r.values[field.index]; }).filter(Boolean));
        Array.from(values).sort(new Intl.Collator("vi", {numeric: true}).compare).forEach(function (value) {
          option(input, value, value);
        });
      }
      return {field: field, input: input};
    });
    var sort = makeControl(panel, "Sắp xếp", "select");
    option(sort, "", "Thứ tự ban đầu");
    fields.forEach(function (field) {
      option(sort, field.index + ":1", field.label + (field.type === "date" ? " · cũ trước" : " · tăng dần"));
      option(sort, field.index + ":-1", field.label + (field.type === "date" ? " · mới trước" : " · giảm dần"));
    });
    var footer = document.createElement("div");
    footer.className = "data-tools-footer";
    var total = document.createElement("span");
    total.setAttribute("aria-live", "polite");
    total.className = "table-count";
    var reset = document.createElement("button");
    reset.type = "button";
    reset.className = "btn sec small";
    reset.textContent = "Xóa bộ lọc";
    footer.append(total, reset);
    panel.append(footer);
    var collator = new Intl.Collator("vi", {numeric: true, sensitivity: "base"});

    function update() {
      var query = chuan(search.value.trim());
      var visible = records.filter(function (r) {
        return (!query || query.split(/\s+/).every(function (word) { return r.search.includes(word); })) &&
          filters.every(function (filter) {
            var value = r.values[filter.field.index], chosen = filter.input.value;
            if (!chosen) { return true; }
            if (filter.field.type === "select") { return value === chosen; }
            if (filter.field.type === "date") { return sortValue(value).slice(0, 10) === chosen; }
            return chuan(value).includes(chuan(chosen.trim()));
          });
      });
      var order = records.slice();
      if (sort.value) {
        var slot = sort.value.split(":");
        order.sort(function (a, b) {
          var first = a.values[slot[0]], second = b.values[slot[0]];
          // Giữ những ô trống ở cuối, kể cả khi sắp thứ tự giảm.
          if (!first || !second) { return Number(!first) - Number(!second); }
          return collator.compare(sortValue(first), sortValue(second)) * Number(slot[1]);
        });
      }
      apply(new Set(visible), order);
      total.textContent = visible.length + " / " + records.length + " dòng";
      reset.disabled = !query && !sort.value && filters.every(function (f) { return !f.input.value; });
    }
    panel.addEventListener("input", update);
    panel.addEventListener("change", update);
    reset.addEventListener("click", function () {
      search.value = sort.value = "";
      filters.forEach(function (f) { f.input.value = ""; });
      update();
      search.focus();
    });
    update();
    return update;
  }

  function khoiTaoBang() {
    document.querySelectorAll("main table").forEach(function (table) {
      var preview = table.hasAttribute("data-filter-preview");
      if (table.closest(".table-wrap") || (table.closest(".print-page") && !preview)) { return; }
      var header = Array.from(table.rows).find(function (row) {
        return Array.from(row.cells).some(function (cell) { return cell.tagName === "TH" && cell.scope !== "row"; });
      });
      if (!header) { return; }
      var wrap = document.createElement("div");
      wrap.className = "table-wrap";
      table.before(wrap);
      wrap.append(table);
      if (table.hasAttribute("data-no-filter")) { return; }
      var columns = Array.from(header.cells).map(cellText);
      var spec = table.dataset.filterFields;
      var fields = spec ? spec.split(";").map(function (token) {
        var parts = token.split(":");
        var index = Number(parts[0]);
        return {index: index, type: parts[1] || "search", label: parts[2] || columns[index]};
      }).filter(function (field) { return field.label; }) : columns.map(function (label, index) {
        return {index: index, label: label, type: /Ngày|Thời (gian|điểm)/i.test(label) ? "date" : "search"};
      }).filter(function (field) { return field.label && !/^(STT|TT|#)$/i.test(field.label); }).slice(0, 3);
      if (!fields.length) { return; }
      var records = Array.from(table.rows).filter(function (row) {
        return row !== header && row.parentElement.tagName !== "THEAD" && row.parentElement.tagName !== "TFOOT" &&
          row.cells.length === columns.length &&
          !Array.from(row.cells).some(function (cell) { return cell.colSpan > 1; });
      }).map(function (row) {
        var values = Array.from(row.cells).map(cellText);
        return {node: row, parent: row.parentElement, values: values, search: chuan(values.join(" "))};
      });
      var empty = document.createElement("tr");
      empty.className = "table-empty row-hidden";
      var emptyCell = empty.insertCell();
      emptyCell.colSpan = columns.length;
      emptyCell.textContent = "Không có dòng nào khớp bộ lọc.";
      if (records.length) { records[records.length - 1].parent.append(empty); }
      var panel = document.createElement("div");
      wrap.before(panel);
      function display(visible, order) {
        order.forEach(function (r) {
          r.node.classList.toggle("row-hidden", !visible.has(r));
          r.parent.insertBefore(r.node, empty.parentElement === r.parent ? empty : null);
        });
        empty.classList.toggle("row-hidden", visible.size !== 0);
        document.dispatchEvent(new CustomEvent("bang:loc"));
      }
      var update = recordControls(panel, records, fields, display, table.dataset.filterTitle);
      if (preview) {
        window.addEventListener("beforeprint", function () { display(new Set(records), records); });
        window.addEventListener("afterprint", update);
      }
    });

    document.querySelectorAll("tr[data-href]").forEach(function (r) {
      r.addEventListener("click", function (e) {
        if (!e.target.closest("a, button, input, select, textarea, label")) { window.location.href = r.dataset.href; }
      });
    });
  }

  // Danh sách dạng thẻ (tài khoản, công tắc quyền) dùng cùng bộ điều khiển với bảng.
  function khoiTaoDanhSachLoc() {
    document.querySelectorAll("[data-filter-list]").forEach(function (list) {
      var permissionStatus = list.hasAttribute("data-permission-filter") ? ["Đã cấp", "Chưa cấp"] : null;
      var fields = list.dataset.filterList.split(";").map(function (label, index) {
        return {index: index, label: label.replace(/^~/, ""), type: label.startsWith("~") ? "search" : "select"};
      });
      if (permissionStatus) { fields[2].options = permissionStatus; }
      var records = Array.from(list.querySelectorAll("[data-filter-item]")).map(function (node) {
        var values = JSON.parse(node.dataset.filterItem);
        return {
          node: node,
          parent: node.parentElement,
          values: values,
          search: chuan(values.join(" ") + " " + cellText(node))
        };
      });
      var panel = document.createElement("div");
      list.before(panel);
      var update = recordControls(panel, records, fields, function (visible, order) {
        order.forEach(function (r) {
          r.node.classList.toggle("row-hidden", !visible.has(r));
          r.parent.append(r.node);
        });
        var groups = new Set(order.map(function (r) {
          return r.node.closest("[data-filter-group]");
        }).filter(Boolean));
        groups.forEach(function (group) {
          group.classList.toggle("row-hidden", !group.querySelector("[data-filter-item]:not(.row-hidden)"));
          list.append(group);
        });
      }, list.dataset.filterTitle);
      list.addEventListener("change", function (event) {
        if (!permissionStatus || !event.target.matches("input.switch")) { return; }
        var row = event.target.closest("[data-filter-item]");
        var record = records.find(function (item) { return item.node === row; });
        if (!record) { return; }
        record.values[2] = permissionStatus[event.target.checked ? 0 : 1];
        record.search = chuan(record.values.join(" ") + " " + cellText(record.node));
        update();
      });
    });
  }

  // ---- Form: tự gửi khi đổi lựa chọn, hỏi xác nhận, chống bấm gửi hai lần ----
  function khoiTaoForm() {
    document.querySelectorAll("select.autosubmit").forEach(function (el) {
      el.addEventListener("change", function () { el.form.submit(); });
    });
    // Nút có data-hoi: hỏi lại trước thao tác khó quay lui (khóa tài khoản, cấp lại mật khẩu…)
    document.querySelectorAll("button[data-hoi]").forEach(function (nut) {
      nut.addEventListener("click", function (e) {
        if (!window.confirm(nut.getAttribute("data-hoi"))) { e.preventDefault(); }
      });
    });
    // Form có data-canh-bao-roi (phân quyền): báo "có thay đổi chưa lưu" và hỏi khi rời trang
    document.querySelectorAll("form[data-canh-bao-roi]").forEach(function (f) {
      var trangThai = f.querySelector("[data-trang-thai-luu]");
      var coDoi = false;
      f.addEventListener("change", function () {
        coDoi = true;
        if (trangThai) { trangThai.textContent = "Có thay đổi chưa lưu"; trangThai.classList.add("co-doi"); }
      });
      f.addEventListener("submit", function () { coDoi = false; });
      window.addEventListener("beforeunload", function (e) {
        if (coDoi) { e.preventDefault(); e.returnValue = ""; }
      });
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

  // ---- Chọn nhiều dòng: "chọn tất cả" và đếm số đã chọn trong cùng form ----
  function khoiTaoChonNhieu() {
    document.querySelectorAll("[data-check-all]").forEach(function (tatCa) {
      var f = tatCa.form, ten = tatCa.getAttribute("data-check-all");
      if (!f) { return; }
      var hop = Array.prototype.slice.call(f.querySelectorAll('input[type=checkbox][name="' + ten + '"]'));
      var dem = f.querySelector("[data-check-count]");
      var nut = f.querySelector("[data-check-submit]");
      function capNhat() {
        var n = hop.filter(function (h) { return h.checked; }).length;
        tatCa.checked = n === hop.length && n > 0;
        tatCa.indeterminate = n > 0 && n < hop.length;
        var an = hop.filter(function (h) { return h.checked && h.closest("tr.row-hidden"); }).length;
        if (dem) { dem.textContent = "Đã chọn " + n + "/" + hop.length + (an ? " (" + an + " dòng đang ẩn do lọc)" : ""); }
        if (nut) { nut.disabled = n === 0; }
      }
      tatCa.addEventListener("change", function () {
        hop.forEach(function (h) { h.checked = tatCa.checked; });
        capNhat();
      });
      hop.forEach(function (h) { h.addEventListener("change", capNhat); });
      document.addEventListener("bang:loc", capNhat);
      capNhat();
    });
  }

  // ---- Form sửa trong <details>: lỗi kiểm tra → mở lại đúng dòng, điền lại giá trị vừa nhập ----
  var KHOA_FORM_LOI = "nvqs-form-dang-gui";

  function khoaForm(f) {   // dòng nào: các trường ẩn định danh (ma_cd, ma_phieu, so_lenh…), trừ CSRF
    return Array.prototype.filter.call(f.elements, function (x) {
      return x.type === "hidden" && x.name && x.name !== "csrf_token";
    }).map(function (x) { return x.name + "=" + x.value; }).join("&");
  }

  function khoiTaoGiuForm() {
    var luu = null;
    try { luu = JSON.parse(window.sessionStorage.getItem(KHOA_FORM_LOI) || "null"); } catch (e) { luu = null; }
    window.sessionStorage.removeItem(KHOA_FORM_LOI);
    var cacForm = document.querySelectorAll("details > form:not([data-receipt-form]), details form.edit-form");

    if (luu && luu.duong === window.location.pathname && document.querySelector(".msg.loi")) {
      Array.prototype.some.call(cacForm, function (f) {
        if (khoaForm(f) !== luu.khoa) { return false; }
        Object.keys(luu.gt).forEach(function (ten) {
          var o = f.elements[ten];
          if (o && o.type !== "hidden" && o.type !== "password" && o.value !== undefined) { o.value = luu.gt[ten]; }
        });
        f.closest("details").open = true;
        f.scrollIntoView({ block: "center" });
        var dau = f.querySelector("input:not([type=hidden]), select, textarea");
        if (dau) { dau.focus({ preventScroll: true }); }
        return true;
      });
    }

    cacForm.forEach(function (f) {
      f.addEventListener("submit", function () {
        var gt = {};
        Array.prototype.forEach.call(f.elements, function (o) {
          if (o.name && o.type !== "hidden" && o.type !== "password" && o.type !== "submit") { gt[o.name] = o.value; }
        });
        try {
          window.sessionStorage.setItem(KHOA_FORM_LOI,
            JSON.stringify({ duong: window.location.pathname, khoa: khoaForm(f), gt: gt }));
        } catch (e) { /* trình duyệt chặn lưu tạm: chỉ mất tiện ích mở lại form */ }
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

  function khoiTaoThanNhan() {
    document.querySelectorAll("[data-relative-editor]").forEach(function (editor) {
      var add = editor.querySelector("[data-add-relative]");
      var table = editor.querySelector("tbody");
      var template = editor.querySelector("template");
      add.hidden = false;
      editor.querySelectorAll("[data-remove-relative]").forEach(function (button) { button.hidden = false; });
      add.addEventListener("click", function () {
        var row = template.content.firstElementChild.cloneNode(true);
        row.querySelector("[data-remove-relative]").hidden = false;
        table.append(row);
        row.querySelector("input:not([type=hidden])").focus();
      });
      table.addEventListener("click", function (event) {
        var button = event.target.closest("[data-remove-relative]");
        if (button) {
          button.closest("[data-new-relative]").remove();
          add.focus();
        }
      });
    });
  }

  function khoiTaoDoiChieu() {
    document.querySelectorAll("[data-review-url]").forEach(function (panel) {
      var form = panel.closest("form");
      var citizen = form.querySelector("[name=ma_cd]");
      var content = panel.querySelector("[data-review-content]");
      var pending;
      if (!citizen) { return; }
      async function loadProfile() {
        if (pending) { pending.abort(); }
        if (!citizen.value) {
          content.textContent = "Chọn công dân để xem thông tin đã lưu.";
          return;
        }
        var controller = new AbortController();
        pending = controller;
        var url = new URL(panel.dataset.reviewUrl, window.location.href);
        url.searchParams.set("ma_cd", citizen.value);
        panel.open = true;
        content.textContent = "Đang tải hồ sơ…";
        try {
          var response = await fetch(url, {signal: controller.signal});
          if (!response.ok || response.redirected) { throw new Error(); }
          var html = await response.text();
          if (!controller.signal.aborted) { content.innerHTML = html; }
        } catch (error) {
          if (!controller.signal.aborted) { content.textContent = "Chưa tải được hồ sơ. Chọn lại công dân để thử lại."; }
        }
      }
      citizen.addEventListener("change", loadProfile);
      if (citizen.value) { loadProfile(); }
    });
  }

  function khoiTaoDongHoSo() {
    var table = document.querySelector("[data-roster]");
    var toolbar = document.querySelector("[data-roster-actions]");
    if (!table || !toolbar) { return; }
    var open = toolbar.querySelector("[data-roster-open]");
    var edit = toolbar.querySelector("[data-roster-edit]");
    var remove = toolbar.querySelector("[data-roster-remove]");
    var message = toolbar.querySelector("[data-roster-selection]");
    var selected;
    toolbar.hidden = false;
    function choose(row) {
      if (selected) {
        selected.classList.remove("roster-selected");
        selected.querySelector(".roster-stt").removeAttribute("aria-current");
      }
      selected = row;
      row.classList.add("roster-selected");
      row.querySelector(".roster-stt").setAttribute("aria-current", "true");
      open.disabled = false;
      if (edit) { edit.disabled = !row.dataset.edit; }
      if (remove) {
        remove.hidden = !row.dataset.remove;
        if (row.dataset.remove) { remove.action = row.dataset.remove; }
      }
      message.textContent = row.dataset.name;
    }
    table.addEventListener("click", function (event) {
      var row = event.target.closest("[data-roster-row]");
      if (!row || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) { return; }
      event.preventDefault();
      choose(row);
    });
    open.addEventListener("click", function () { window.location.assign(selected.dataset.open); });
    if (edit) { edit.addEventListener("click", function () { window.location.assign(selected.dataset.edit); }); }
    Array.from(table.querySelectorAll("[data-roster-row]")).some(function (row) {
      if (row.dataset.rosterRow !== table.dataset.selected) { return false; }
      choose(row);
      return true;
    });
  }

  function khoiTaoChonHoSo() {
    document.querySelectorAll("[data-receipt-form]").forEach(function (form) {
      var select = form.querySelector("[data-citizens]");
      var label = form.querySelector("[data-citizen-filter]");
      if (!select || !label) { return; }
      var search = label.querySelector("input");
      label.hidden = false;
      var choices = Array.from(select.options);
      var container = form.querySelector("[data-citizen-checkboxes]");
      var checkboxRows = [];
      if (container) {
        var count = document.createElement("p");
        count.className = "muted";
        count.setAttribute("aria-live", "polite");
        var list = document.createElement("div");
        list.className = "citizen-checkbox-list";
        function updateCount() {
          count.textContent = "Đã chọn " + select.selectedOptions.length + " công dân";
        }
        checkboxRows = choices.map(function (option) {
          var row = document.createElement("label");
          var checkbox = document.createElement("input");
          checkbox.type = "checkbox";
          checkbox.checked = option.selected;
          checkbox.addEventListener("change", function () {
            option.selected = checkbox.checked;
            updateCount();
          });
          row.append(checkbox, document.createTextNode(option.textContent));
          list.append(row);
          return row;
        });
        container.append(count, list);
        container.hidden = false;
        select.closest("[data-citizen-select]").hidden = true;
        updateCount();
      }
      search.addEventListener("input", function () {
        var query = chuan(search.value.trim());
        choices.forEach(function (option, index) {
          var hidden = Boolean(option.value && !option.selected && !chuan(option.textContent).includes(query));
          option.hidden = hidden;
          if (checkboxRows[index]) { checkboxRows[index].hidden = hidden; }
        });
      });
      function fill(changedCitizen) {
        if (select.multiple) { return; }
        var option = select.selectedOptions[0];
        var values = JSON.parse(option && option.dataset.fill || "{}");
        if (changedCitizen) {
          var photo = form.querySelector('input[type="file"][data-health-field]');
          if (photo) { photo.value = ""; }
        }
        form.querySelectorAll("[data-from-profile]").forEach(function (input) {
          var resetHealth = changedCitizen && input.hasAttribute("data-health-field");
          if (input.type === "checkbox") {
            if (resetHealth || !input.checked) { input.checked = values[input.name] === input.value; }
            return;
          }
          if (!resetHealth && input.value && input.value !== input.dataset.autofilled) { return; }
          input.value = values[input.name] || "";
          input.dataset.autofilled = input.value;
        });
      }
      select.addEventListener("change", function () {
        if (select.dataset.newPersonUrl && select.value === "them_moi") {
          window.location.assign(select.dataset.newPersonUrl);
        } else {
          var evidence = form.elements.namedItem("tu_khai_hien_tai");
          if (evidence) { evidence.value = select.selectedOptions[0].dataset.intakeId || ""; }
          fill(true);
        }
      });
      fill();
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    khoiTaoMenu();
    khoiTaoTimChucNang();
    khoiTaoBang();
    khoiTaoDanhSachLoc();
    khoiTaoForm();
    khoiTaoChonNhieu();
    khoiTaoGiuForm();
    khoiTaoThongBao();
    khoiTaoMatKhau();
    khoiTaoIn();
    khoiTaoThanNhan();
    khoiTaoChonHoSo();
    khoiTaoDoiChieu();
    khoiTaoDongHoSo();
  });
})();
