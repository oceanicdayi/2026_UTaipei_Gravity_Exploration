/* 非唯一性：兩個不同的球，地表重力可以完全相同。 */
(function () {
  "use strict";
  var P = window.GravPhysics;
  var UI = window.GravUI;
  var UNIT = "km";
  var XS = P.linspace(-8, 8, 161);
  var MODEL1 = Object.freeze({ shape: "sphere", x0: 0, z: 2, R: 1, drho: 0.3 });
  var NOISE = 0.1; // 作業一的重力雜訊 (mGal)
  var START = Object.freeze({ lock: true, R: 0.8, drho: 0.6, z: 2 });

  function massOf(body) {
    return body.drho * Math.pow(body.R, 3);
  }

  function model2Of(state) {
    var R = Math.min(state.R, state.z);
    var drho = state.lock ? massOf(MODEL1) / Math.pow(R, 3) : state.drho;
    return Object.freeze({ shape: "sphere", x0: 0, z: state.z, R: R, drho: drho });
  }

  function verdict(maxDiff) {
    if (maxDiff < 1e-6) return "兩條曲線完全重合";
    if (maxDiff < NOISE) return "比雜訊 " + NOISE + " mGal 小：資料分不出來";
    return "比雜訊大：資料分得出來";
  }

  UI.register("nonunique", function (host) {
    var parts = UI.scaffold(host, {
      title: "試試看：擬合得好，不代表模型正確",
      charts: [{ name: "curve" }, { name: "section", caption: "地下剖面：黑色圓圈是模型 1，橘色是模型 2" }],
    });
    var curve = window.GravPlot.create(parts.charts.curve, { xLabel: "水平距離 x (km)", yLabel: "Δg (mGal)", height: 250 });
    var section = window.GravPlot.create(parts.charts.section, { equal: true, invertY: true, hover: false, yLabel: "深度 (km)", yTicks: 3 });
    var y1 = XS.map(function (x) { return P.sphere(x, MODEL1, UNIT); });
    var defs = [
      { type: "range", key: "R", label: "模型 2 的半徑 R", min: 0.5, max: 1.6, step: 0.01, unit: "km", format: function (v) { return v.toFixed(2); } },
      { type: "checkbox", key: "lock", label: "維持質量差不變（Δρ 自動跟著調）" },
      { type: "range", key: "drho", label: "模型 2 的密度差 Δρ", min: 0.05, max: 1.5, step: 0.01, unit: "g/cm³",
        format: function (v) { return UI.signed(v, 2); }, show: function (s) { return !s.lock; } },
      { type: "range", key: "z", label: "模型 2 的深度 z", min: 1, max: 3.5, step: 0.05, unit: "km", format: function (v) { return v.toFixed(2); } },
    ];
    UI.controls(parts.controls, defs, START, function (state) {
      var model2 = model2Of(state);
      var y2 = XS.map(function (x) { return P.sphere(x, model2, UNIT); });
      var maxDiff = Math.max.apply(null, y2.map(function (v, i) { return Math.abs(v - y1[i]); }));
      curve.draw({
        x: [-8, 8],
        y: window.GravPlot.niceDomain(0, Math.max(2.5, Math.max.apply(null, y2)), 1),
        items: [
          { type: "line", xs: XS, ys: y1, color: "ink", width: 4, label: "模型 1：R = 1.00 km，Δρ = +0.30" },
          { type: "line", xs: XS, ys: y2, color: "s2", width: 2, dash: "7 5", label: "模型 2" },
        ],
      });
      section.draw({
        x: [-8, 8],
        y: [0, 4.5],
        items: [
          { type: "poly", fill: "earth", points: [[-8, 0], [8, 0], [8, 4.5], [-8, 4.5]] },
          { type: "circle", x: 0, y: model2.z, r: model2.R, fill: "s2", opacity: 0.85 },
          { type: "circle", x: 0, y: MODEL1.z, r: MODEL1.R, fill: "none", stroke: "ink", strokeWidth: 2.5 },
        ],
      });
      UI.readout(parts.readout, [
        { label: "模型 2 的密度差", value: UI.signed(model2.drho, 2) + " g/cm³", note: "R = " + model2.R.toFixed(2) + " km，z = " + model2.z.toFixed(2) + " km" },
        { label: "質量差（模型 2 ÷ 模型 1）", value: (massOf(model2) / massOf(MODEL1)).toFixed(2) + " 倍", note: "質量差 ∝ Δρ × R³" },
        { label: "兩條曲線最多相差", value: maxDiff.toFixed(3) + " mGal", note: verdict(maxDiff) },
      ]);
      parts.note.textContent = state.lock
        ? "深度相同、質量差相同時，不管 R 怎麼改，曲線都重合：重力分不出「小而重」和「大而輕」。再試著改深度：曲線的寬度變了，所以深度比較有機會從資料看出來。"
        : "現在 Δρ 可以自己調。試著只靠曲線把模型 2 調回和模型 1 重合：你會發現有無限多組 (R, Δρ) 都可以。";
    });
  });
})();
