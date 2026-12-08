/* 區域與剩餘異常：用低通濾波分開長波長與短波長。資料是示範用的虛構剖面。 */
(function () {
  "use strict";
  var P = window.GravPhysics;
  var UI = window.GravUI;
  var XS = P.linspace(0, 60, 241); // km
  var NOISE = 0.05;
  var SEED = 1961;
  var LOCAL_BODIES = Object.freeze([
    { shape: "cylinder", x0: 14, z: 1.5, R: 0.5, drho: 0.15 },
    { shape: "cylinder", x0: 23, z: 2.5, R: 0.9, drho: 0.15 },
    { shape: "cylinder", x0: 43, z: 2.0, R: 0.8, drho: -0.15 },
  ]);

  /** 深部的寬緩背景：一個很寬的盆地加上微微的傾斜。 */
  function regionalField(x) {
    return -18 - 22 * Math.exp(-Math.pow((x - 32) / 14, 2)) + 0.12 * (x - 30);
  }

  function buildProfile() {
    var random = P.randomSource(SEED);
    var local = XS.map(function (x) { return P.superpose(x, LOCAL_BODIES, "km"); });
    var observed = XS.map(function (x, i) { return regionalField(x) + local[i] + NOISE * random.normal(); });
    return Object.freeze({ local: local, observed: observed });
  }

  UI.register("regional", function (host) {
    var profile = buildProfile();
    var parts = UI.scaffold(host, {
      title: "試試看：截止波長怎麼選，剩餘異常就長什麼樣",
      charts: [{ name: "total", caption: "布蓋異常與區域異常" }, { name: "residual", caption: "剩餘異常 ＝ 布蓋異常 − 區域異常" }],
    });
    var total = window.GravPlot.create(parts.charts.total, { xLabel: "沿線距離 (km)", yLabel: "mGal", height: 230 });
    var residualChart = window.GravPlot.create(parts.charts.residual, { xLabel: "沿線距離 (km)", yLabel: "mGal", height: 210 });
    var defs = [
      { type: "range", key: "cutoff", label: "截止波長 λc", min: 2, max: 60, step: 1, unit: "km", format: function (v) { return v.toFixed(0); } },
      { type: "checkbox", key: "reveal", label: "顯示答案（淺部三個異常體真正的訊號）" },
    ];
    UI.controls(parts.controls, defs, { cutoff: 15, reveal: false }, function (state) {
      var regional = P.gaussianLowPass(XS, profile.observed, state.cutoff);
      var residual = profile.observed.map(function (v, i) { return v - regional[i]; });
      var misfit = P.rms(residual.map(function (v, i) { return v - profile.local[i]; }));
      total.draw({
        x: [0, 60],
        y: [-45, -10],
        items: [
          { type: "line", xs: XS, ys: profile.observed, color: "s2", width: 2, label: "布蓋異常" },
          { type: "line", xs: XS, ys: regional, color: "s1", width: 2, dash: "7 4", label: "區域異常（低通）" },
        ],
      });
      var items = [{ type: "hline", y: 0 }, { type: "line", xs: XS, ys: residual, color: "s1", width: 2, label: "剩餘異常" }];
      if (state.reveal) {
        items.push({ type: "line", xs: XS, ys: profile.local, color: "s3", width: 2, dash: "6 4", label: "淺部異常體真正的訊號" });
      }
      residualChart.draw({ x: [0, 60], y: [-4, 4], items: items });
      UI.readout(parts.readout, [
        { label: "截止波長 λc", value: state.cutoff.toFixed(0) + " km", note: "比它長的留在區域異常" },
        { label: "剩餘異常對應的最大深度", value: "Zs ≤ " + (state.cutoff / 3).toFixed(1) + " km", note: "Jung (1961)：λc ≥ 3 Zs" },
        { label: "和真正訊號的差（RMS）", value: state.reveal ? misfit.toFixed(2) + " mGal" : "勾選答案後顯示" },
      ]);
      parts.note.textContent =
        "λc 太小（幾 km）：區域異常跟著每個小起伏走，剩餘異常被削平。λc 太大：盆地的寬緩低區漏進剩餘異常。兩端沒有資料可以平均，剩餘異常在邊緣不可靠。虛構資料。";
    });
  });
})();
