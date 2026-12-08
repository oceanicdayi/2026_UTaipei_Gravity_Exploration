/* 布蓋密度選錯時的假異常（Nettleton 法）。資料是示範用的虛構測線。 */
(function () {
  "use strict";
  var P = window.GravPhysics;
  var UI = window.GravUI;
  var XS = P.linspace(0, 10, 101); // km
  var TRUE_DENSITY = 2.3;
  var BODY = Object.freeze({ shape: "cylinder", x0: 5.0, z: 0.8, R: 0.3, drho: 0.4 });
  var NOISE = 0.03;
  var SEED = 20261202;

  function bump(x, centre, width) {
    return Math.exp(-Math.pow((x - centre) / width, 2));
  }

  /** 高程 (m)：一座 60 m 的丘、一個 25 m 的谷。 */
  function elevation(x) {
    return 40 + 60 * bump(x, 3, 1.2) - 25 * bump(x, 7.6, 0.8) + 12 * bump(x, 9.4, 0.6);
  }

  function removeMean(values) {
    var m = P.mean(values);
    return values.map(function (v) { return v - m; });
  }

  function buildLine() {
    var random = P.randomSource(SEED);
    var heights = XS.map(elevation);
    var signal = XS.map(function (x) { return P.cylinder(x, BODY, "km"); });
    // 「自由空間異常」：測站下方岩層（用平板近似）的引力 + 地下異常體 + 雜訊。
    var freeAir = heights.map(function (h, i) {
      return P.bouguerCorrection(TRUE_DENSITY, h) + signal[i] + NOISE * random.normal();
    });
    return Object.freeze({ heights: heights, signal: signal, freeAir: freeAir });
  }

  function bouguerAnomaly(line, density) {
    return removeMean(line.freeAir.map(function (fa, i) { return fa - P.bouguerCorrection(density, line.heights[i]); }));
  }

  function describe(r) {
    if (Math.abs(r) < 0.1) return "幾乎不相關：這個密度可以用";
    return r > 0 ? "正相關：密度選太小，異常跟著地形起伏" : "負相關：密度選太大，異常和地形相反";
  }

  UI.register("nettleton", function (host) {
    var line = buildLine();
    var parts = UI.scaffold(host, {
      title: "試試看：布蓋密度選錯，會多出跟著地形走的假異常",
      charts: [{ name: "topo", caption: "測線的高程" }, { name: "anomaly", caption: "布蓋異常（已扣掉平均值）" }],
    });
    var topo = window.GravPlot.create(parts.charts.topo, { xLabel: "沿線距離 (km)", yLabel: "高程 (m)", height: 170, yTicks: 3 });
    var anomaly = window.GravPlot.create(parts.charts.anomaly, { xLabel: "沿線距離 (km)", yLabel: "布蓋異常 (mGal)", height: 240 });
    var defs = [
      { type: "range", key: "density", label: "布蓋密度 ρ", min: 1.8, max: 2.9, step: 0.01, unit: "g/cm³", format: function (v) { return v.toFixed(2); } },
      { type: "checkbox", key: "reveal", label: "顯示答案（真正的地下訊號與岩層密度）" },
    ];
    topo.draw({
      x: [0, 10],
      y: [0, 120],
      items: [
        { type: "band", xs: XS, lo: XS.map(function () { return 0; }), hi: line.heights, color: "earth", opacity: 1 },
        { type: "line", xs: XS, ys: line.heights, color: "ink", width: 1.5, label: "高程" },
      ],
    });
    UI.controls(parts.controls, defs, { density: 2.67, reveal: false }, function (state) {
      var ba = bouguerAnomaly(line, state.density);
      var r = P.correlation(ba, line.heights);
      var items = [{ type: "hline", y: 0 }, { type: "line", xs: XS, ys: ba, color: "s1", width: 2, label: "布蓋異常（ρ = " + state.density.toFixed(2) + "）" }];
      if (state.reveal) {
        items.push({ type: "line", xs: XS, ys: removeMean(line.signal), color: "s2", width: 2, dash: "6 4", label: "真正的地下訊號" });
      }
      anomaly.draw({ x: [0, 10], y: [-2, 3], items: items });
      UI.readout(parts.readout, [
        { label: "布蓋異常和高程的相關係數", value: UI.signed(r, 2), note: describe(r) },
        { label: "60 m 的丘留下的假異常", value: UI.signed(P.bouguerCorrection(TRUE_DENSITY - state.density, 60), 2) + " mGal", note: state.reveal ? "＝ 0.04194 ×（" + TRUE_DENSITY.toFixed(2) + " − ρ）× 60" : "勾選「顯示答案」可以看算式" },
      ]);
      parts.note.textContent = state.reveal
        ? "這條虛構測線的岩層密度是 " + TRUE_DENSITY.toFixed(2) + " g/cm³，地下 0.8 km 有一個高密度圓柱（x = 5 km，約 +1.9 mGal）。密度選對時，布蓋異常只剩這個訊號。"
        : "拉動密度，找出讓「相關係數」最接近 0 的值：這就是 Nettleton 法。虛構資料；布蓋修正用平板近似，沒有做地形修正。";
    });
  });
})();
