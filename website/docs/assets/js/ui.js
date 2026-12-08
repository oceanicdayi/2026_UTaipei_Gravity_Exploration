/* 互動元件的共用骨架：註冊、版面、控制項、數值讀出。
 * 文章裡寫 <div class="grav-widget" data-widget="名稱"></div>，載入後自動掛上。
 */
(function (root) {
  "use strict";

  var registry = {};

  function register(name, factory) {
    registry[name] = factory;
  }

  /** 建立元素。text 當純文字放進去，不會被當成 HTML。 */
  function element(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  /** 要拼進 HTML 字串（內文或屬性值）的文字先過這裡。 */
  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /** 建立元件的固定版面，回傳各區塊。charts 是要幾張圖的名稱。 */
  function scaffold(host, config) {
    host.innerHTML = "";
    var parts = { charts: {} };
    if (config.title) host.appendChild(element("div", "gv-title", config.title));
    if (config.intro) host.appendChild(element("p", "gv-intro", config.intro));
    parts.controls = host.appendChild(element("div", "gv-controls"));
    (config.charts || []).forEach(function (chart) {
      if (chart.caption) host.appendChild(element("div", "gv-chart-caption", chart.caption));
      parts.charts[chart.name] = host.appendChild(element("div", "gv-chart"));
    });
    parts.extra = host.appendChild(element("div", "gv-extra"));
    parts.readout = host.appendChild(element("div", "gv-readout"));
    parts.note = host.appendChild(element("p", "gv-note"));
    return parts;
  }

  function formatValue(def, value) {
    var text = def.format ? def.format(value) : String(value);
    return text.replace("-", "−") + (def.unit ? " " + def.unit : "");
  }

  function buildRange(def, state, emit) {
    var wrap = element("label", "gv-control");
    var head = element("span", "gv-control-label", def.label + " ");
    var out = head.appendChild(element("output"));
    var input = element("input");
    input.type = "range";
    input.min = def.min;
    input.max = def.max;
    input.step = def.step;
    input.value = state[def.key];
    out.textContent = formatValue(def, state[def.key]);
    input.addEventListener("input", function () {
      var value = parseFloat(input.value);
      out.textContent = formatValue(def, value);
      emit(def.key, value);
    });
    wrap.appendChild(head);
    wrap.appendChild(input);
    return wrap;
  }

  function buildChoice(def, state, emit) {
    var wrap = element("div", "gv-control gv-choice");
    wrap.setAttribute("role", "radiogroup");
    wrap.setAttribute("aria-label", def.label);
    wrap.appendChild(element("span", "gv-control-label", def.label));
    var group = wrap.appendChild(element("div", "gv-segments"));
    def.options.forEach(function (option) {
      var button = element("button", "gv-segment", option.label);
      button.type = "button";
      button.setAttribute("role", "radio");
      button.setAttribute("aria-checked", String(option.value === state[def.key]));
      button.addEventListener("click", function () {
        Array.prototype.forEach.call(group.children, function (other) {
          other.setAttribute("aria-checked", String(other === button));
        });
        emit(def.key, option.value);
      });
      group.appendChild(button);
    });
    return wrap;
  }

  function buildCheckbox(def, state, emit) {
    var wrap = element("label", "gv-control gv-check");
    var input = element("input");
    input.type = "checkbox";
    input.checked = Boolean(state[def.key]);
    input.addEventListener("change", function () {
      emit(def.key, input.checked);
    });
    wrap.appendChild(input);
    wrap.appendChild(element("span", "", def.label));
    return wrap;
  }

  var BUILDERS = { range: buildRange, choice: buildChoice, checkbox: buildCheckbox };

  /** 建立控制項。每次變動產生新的 state 物件再呼叫 onChange；def.show(state) 決定是否顯示。 */
  function controls(host, defs, initial, onChange) {
    var state = Object.freeze(Object.assign({}, initial));
    var nodes = [];

    function refreshVisibility() {
      nodes.forEach(function (entry) {
        entry.node.hidden = entry.def.show ? !entry.def.show(state) : false;
      });
    }

    function emit(key, value) {
      var patch = {};
      patch[key] = value;
      state = Object.freeze(Object.assign({}, state, patch));
      refreshVisibility();
      onChange(state);
    }

    defs.forEach(function (def) {
      var node = BUILDERS[def.type](def, state, emit);
      nodes.push({ def: def, node: node });
      host.appendChild(node);
    });
    refreshVisibility();
    onChange(state);
  }

  /** 數值讀出：rows = [{label, value, note}]，三個欄位都是純文字。 */
  function readout(host, rows) {
    host.innerHTML = "";
    rows.forEach(function (row) {
      var stat = host.appendChild(element("div", "gv-stat"));
      stat.appendChild(element("div", "gv-stat-label", row.label));
      stat.appendChild(element("div", "gv-stat-value", row.value));
      if (row.note) stat.appendChild(element("div", "gv-stat-note", row.note));
    });
  }

  function signed(value, decimals) {
    if (!isFinite(value)) return "—";
    var text = Math.abs(value).toFixed(decimals);
    // 四捨五入後是 0 的負數不要印成「−0.00」。
    return (value >= 0 || Number(text) === 0 ? "+" : "−") + text;
  }

  function fixed(value, decimals) {
    if (!isFinite(value)) return "—";
    var text = value.toFixed(decimals);
    return Number(text) === 0 ? text.replace("-", "") : text.replace("-", "−");
  }

  function showError(host, message) {
    host.innerHTML = "";
    host.appendChild(element("p", "gv-error", message));
  }

  function mount(host) {
    var name = host.getAttribute("data-widget");
    var factory = registry[name];
    if (host.getAttribute("data-mounted")) return;
    host.setAttribute("data-mounted", "1");
    if (!factory) {
      showError(host, "找不到互動元件「" + name + "」。");
      return;
    }
    try {
      factory(host, host.dataset);
    } catch (error) {
      showError(host, "這個互動元件無法顯示：" + String(error && error.message ? error.message : error));
    }
  }

  function mountAll() {
    Array.prototype.forEach.call(document.querySelectorAll(".grav-widget[data-widget]"), mount);
  }

  root.GravUI = Object.freeze({
    register: register,
    element: element,
    escapeHtml: escapeHtml,
    scaffold: scaffold,
    controls: controls,
    readout: readout,
    signed: signed,
    fixed: fixed,
    mountAll: mountAll,
  });
})(window);
