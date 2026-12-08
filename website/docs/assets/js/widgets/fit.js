/* 擬合到什麼程度：調階梯與區域趨勢，看 χ 與殘差。資料是網站自己產生的虛構測線。 */
(function () {
  "use strict";
  var P = window.GravPhysics;
  var UI = window.GravUI;
  var XS = P.linspace(0, 300, 61); // m
  var SIGMA = 0.015; // mGal
  var DRHO = -0.45; // 鑽孔給的密度差（礫石 − 砂岩之類），固定不調
  var TRUTH = Object.freeze({ slope: 0.25, x0: 165, t: 5, z: 7 });
  var START = Object.freeze({ slope: 0, x0: 120, t: 2, z: 15, reveal: false });
  var SEED = 48;
  var RUN_LIMIT = Math.floor(Math.log2(XS.length) + 3); // 只有雜訊時很少超過 log₂N + 3 站

  function shapeOf(params) {
    return { shape: "step", x0: params.x0, t: Math.min(params.t, 2 * params.z), z: params.z, drho: DRHO };
  }

  /** 區域趨勢（斜率單位 mGal/km）加階梯，不含基準值。 */
  function modelWithoutBase(params) {
    var body = shapeOf(params);
    return XS.map(function (x) { return (params.slope * x) / 1000 + P.step(x, body, "m"); });
  }

  function buildObserved() {
    var random = P.randomSource(SEED);
    return modelWithoutBase(TRUTH).map(function (v) { return v + 0.02 + SIGMA * random.normal(); });
  }

  /** 基準值 a 取讓殘差平均為 0 的值（觀測的零點是任意的）。 */
  function fitOf(observed, params) {
    var raw = modelWithoutBase(params);
    var base = P.mean(observed.map(function (v, i) { return v - raw[i]; }));
    var computed = raw.map(function (v) { return v + base; });
    var residual = observed.map(function (v, i) { return v - computed[i]; });
    return { computed: computed, residual: residual, chi: P.chi(residual, SIGMA), run: P.longestRun(residual) };
  }

  function chiVerdict(chi) {
    if (chi > 1.2) return "明顯大於 1：還有沒解釋的訊號";
    if (chi < 0.8) return "明顯小於 1：可能擬合過頭，或 σ 估太大";
    return "約 0.8–1.2：和誤差相當";
  }

  function controlDefs() {
    return [
      { type: "range", key: "slope", label: "區域趨勢的斜率 b", min: -0.5, max: 1, step: 0.01, unit: "mGal/km", format: function (v) { return UI.signed(v, 2); } },
      { type: "range", key: "x0", label: "階梯位置 x₀", min: 50, max: 250, step: 1, unit: "m", format: function (v) { return v.toFixed(0); } },
      { type: "range", key: "t", label: "落差 t", min: 0, max: 12, step: 0.1, unit: "m", format: function (v) { return v.toFixed(1); } },
      { type: "range", key: "z", label: "中點深度 z", min: 2, max: 30, step: 0.5, unit: "m", format: function (v) { return v.toFixed(1); } },
      { type: "checkbox", key: "reveal", label: "顯示產生這組資料的參數" },
    ];
  }

  UI.register("fit", function (host) {
    var observed = buildObserved();
    var parts = UI.scaffold(host, {
      title: "試試看：調到什麼程度可以停手",
      charts: [{ name: "fit", caption: "觀測（±σ）與計算" }, { name: "residual", caption: "殘差 ＝ 觀測 − 計算；色帶是 ±σ" }],
    });
    var fitChart = window.GravPlot.create(parts.charts.fit, { xLabel: "沿線距離 (m)", yLabel: "布蓋異常 (mGal)", height: 250 });
    var residualChart = window.GravPlot.create(parts.charts.residual, { xLabel: "沿線距離 (m)", yLabel: "殘差 (mGal)", height: 190 });
    var band = { type: "band", xs: [0, 300], lo: [-SIGMA, -SIGMA], hi: [SIGMA, SIGMA], color: "s1", opacity: 0.15 };

    UI.controls(parts.controls, controlDefs(), START, function (state) {
      var fit = fitOf(observed, state);
      fitChart.draw({
        x: [0, 300],
        y: [-0.1, 0.12],
        items: [
          { type: "errors", xs: XS, ys: observed, err: SIGMA, color: "s2" },
          { type: "points", xs: XS, ys: observed, color: "s2", r: 3, label: "觀測" },
          { type: "line", xs: XS, ys: fit.computed, color: "s1", width: 2.5, label: "計算" },
        ],
      });
      residualChart.draw({
        x: [0, 300],
        y: [-0.08, 0.08],
        items: [band, { type: "hline", y: 0 }, { type: "points", xs: XS, ys: fit.residual, color: "s1", r: 3, label: "殘差" }],
      });
      UI.readout(parts.readout, [
        { label: "正規化誤差 χ", value: fit.chi.toFixed(2), note: chiVerdict(fit.chi) },
        { label: "RMS", value: P.rms(fit.residual).toFixed(3) + " mGal", note: "σ = " + SIGMA + " mGal" },
        { label: "殘差同號最長連續", value: fit.run + " 站", note: fit.run > RUN_LIMIT ? "超過 " + RUN_LIMIT + " 站：有一段沒擬合好" : "不超過 " + RUN_LIMIT + " 站：看不出系統性偏差" },
      ]);
      parts.note.textContent = state.reveal
        ? "產生資料的參數：b = +0.25 mGal/km、x₀ = 165 m、t = 5.0 m、z = 7.0 m，再加上 σ = 0.015 mGal 的雜訊。調到這組，χ 也不會剛好是 1。"
        : "密度差固定為 −0.45 g/cm³（假設由鑽孔岩芯量得）。建議順序：先用兩端調斜率 b，再調位置 x₀ 與落差 t，最後用梯度帶的寬度調深度 z。虛構資料。";
    });
  });
})();
