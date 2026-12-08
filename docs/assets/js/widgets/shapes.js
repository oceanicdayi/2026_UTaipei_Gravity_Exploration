/* 簡單形狀的重力曲線：球、水平圓柱、斷層階梯。data-mode="contrast" 時只留 Δρ。 */
(function () {
  "use strict";
  var P = window.GravPhysics;
  var UI = window.GravUI;
  var UNIT = "km";
  var XS = P.linspace(-10, 10, 201);
  var SECTION_DEPTH = 6;
  var START = Object.freeze({ shape: "sphere", drho: 0.3, z: 2, R: 1, t: 1 });
  var NAMES = Object.freeze({ sphere: "球", cylinder: "水平圓柱", step: "斷層階梯" });

  /** 把參數限制在物理上合理的範圍：物體不能凸出地面。 */
  function bodyOf(state) {
    return Object.freeze({
      shape: state.shape,
      x0: 0,
      drho: state.drho,
      z: state.z,
      R: Math.min(state.R, state.z),
      t: Math.min(state.t, 2 * state.z),
    });
  }

  function curveOf(body) {
    return XS.map(function (x) {
      return P.anomaly(x, body, UNIT);
    });
  }

  function controlDefs(simple) {
    var defs = [
      { type: "choice", key: "shape", label: "形狀", options: [
        { value: "sphere", label: "球" }, { value: "cylinder", label: "水平圓柱" }, { value: "step", label: "斷層階梯" }] },
      { type: "range", key: "drho", label: "密度差 Δρ", min: -0.6, max: 0.6, step: 0.05, unit: "g/cm³",
        format: function (v) { return UI.signed(v, 2); } },
      { type: "range", key: "z", label: "深度 z", min: 0.5, max: 5, step: 0.1, unit: "km",
        format: function (v) { return v.toFixed(1); } },
      { type: "range", key: "R", label: "半徑 R", min: 0.2, max: 2, step: 0.05, unit: "km",
        format: function (v) { return v.toFixed(2); }, show: function (s) { return s.shape !== "step"; } },
      { type: "range", key: "t", label: "落差 t", min: 0.2, max: 2, step: 0.1, unit: "km",
        format: function (v) { return v.toFixed(1); }, show: function (s) { return s.shape === "step"; } },
    ];
    return simple ? [defs[1]] : defs;
  }

  function curveItems(body, values, reference, simple) {
    var items = [{ type: "hline", y: 0 }];
    if (!simple) items.push({ type: "line", xs: XS, ys: reference, color: "mute", dash: "5 4", width: 1.5, label: "起始參數" });
    items.push({ type: "line", xs: XS, ys: values, color: "s1", width: 2.5, label: simple ? "重力異常 Δg" : "目前參數" });
    var half = P.halfWidth(body);
    if (!simple && isFinite(half) && body.drho !== 0) {
      var peak = P.anomaly(0, body, UNIT);
      items.push({ type: "segment", x1: 0, x2: half, y1: peak / 2, y2: peak / 2, color: "s2", width: 2 });
      items.push({ type: "text", x: half, y: peak / 2, dx: 8, dy: 4, text: "半高半寬 " + half.toFixed(2) + " km", color: "ink" });
    }
    return items;
  }

  function sectionItems(body) {
    var fill = body.drho >= 0 ? "s1" : "s2";
    var items = [{ type: "poly", fill: "earth", points: [[-10, 0], [10, 0], [10, SECTION_DEPTH], [-10, SECTION_DEPTH]] }];
    if (body.shape === "step") {
      var top = body.z - body.t / 2;
      items.push({ type: "poly", fill: fill, opacity: 0.85, points: [[0, top], [10, top], [10, top + body.t], [0, top + body.t]] });
      items.push({ type: "segment", x1: 0, x2: 0, y1: 0, y2: SECTION_DEPTH, color: "ink", dash: "4 4", width: 1 });
      items.push({ type: "text", x: 5, y: body.z, dy: 4, anchor: "middle", text: "這一側多一層 Δρ = " + UI.signed(body.drho, 2), color: "ink", plain: true });
    } else {
      items.push({ type: "circle", x: 0, y: body.z, r: body.R, fill: fill, opacity: 0.9 });
      items.push({ type: "text", x: body.R, y: body.z, dx: 8, dy: 4, text: "Δρ = " + UI.signed(body.drho, 2) + " g/cm³", color: "ink", plain: true });
    }
    return items;
  }

  function readoutRows(body, values) {
    var extreme = values.reduce(function (best, v) { return Math.abs(v) > Math.abs(best) ? v : best; }, 0);
    if (body.shape === "step") {
      return [
        { label: "遠處兩側相差", value: UI.signed(P.slab(body.drho, body.t, UNIT), 2) + " mGal", note: "＝ 2πG·Δρ·t（無限板）" },
        { label: "落差 25% 到 75% 的寬度", value: "約 " + (2 * body.z).toFixed(1) + " km", note: "＝ 2z：越深，梯度帶越寬" },
      ];
    }
    return [
      { label: "正上方的異常", value: UI.signed(extreme, 2) + " mGal", note: NAMES[body.shape] },
      { label: "半高半寬", value: P.halfWidth(body).toFixed(2) + " km", note: body.shape === "cylinder" ? "＝ z" : "≈ 0.77 z" },
    ];
  }

  function noteOf(state, simple) {
    if (simple) return "Δρ 是「物體 − 圍岩」。拉到負值：物體比周圍輕，重力變小；拉到 0：再大的物體也量不到。";
    if (state.shape !== "step" && state.R > state.z) return "R 不能大於 z（物體會凸出地面），這裡以 R = z 計算。";
    if (state.shape === "step" && state.t > 2 * state.z) return "落差不能大於 2z（階梯頂會高出地面），這裡以 t = 2z 計算。";
    return "灰色虛線是起始參數的曲線，方便比較。把 z 加大：曲線變矮、變寬；只改 Δρ 或 R：高度變了，寬度不變。";
  }

  UI.register("shapes", function (host, data) {
    var simple = data.mode === "contrast";
    var parts = UI.scaffold(host, {
      title: simple ? "試試看：密度差決定異常的正負" : "試試看：簡單形狀的重力曲線",
      charts: [{ name: "curve" }, { name: "section", caption: "地下剖面（橫軸與上圖相同，縱軸是深度；不誇大）" }],
    });
    var curve = window.GravPlot.create(parts.charts.curve, { xLabel: "水平距離 x (km)", yLabel: "Δg (mGal)", height: 250 });
    var section = window.GravPlot.create(parts.charts.section, { equal: true, invertY: true, hover: false, yLabel: "深度 (km)", yTicks: 3 });
    var reference = curveOf(bodyOf(START));

    UI.controls(parts.controls, controlDefs(simple), START, function (state) {
      var body = bodyOf(state);
      var values = curveOf(body);
      var all = values.concat(simple ? [-2.5, 2.5] : reference).concat([0]);
      curve.draw({
        x: [-10, 10],
        y: window.GravPlot.niceDomain(Math.min.apply(null, all), Math.max.apply(null, all), 1),
        items: curveItems(body, values, reference, simple),
      });
      section.draw({ x: [-10, 10], y: [0, SECTION_DEPTH], items: sectionItems(body) });
      UI.readout(parts.readout, readoutRows(body, values));
      parts.note.textContent = noteOf(state, simple);
    });
  });
})();
