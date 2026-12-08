/* 潮汐示意曲線，以及「迴圈多長，潮汐就不能再當成直線」。不是可用來修正資料的理論潮汐。 */
(function () {
  "use strict";
  var UI = window.GravUI;
  // 四個主要分潮的週期（小時）與示意振幅（mGal）：M2、S2、O1、K1。
  var COMPONENTS = Object.freeze([
    { period: 12.42, amplitude: 0.075, phase: 0 },
    { period: 12.0, amplitude: 0.035, phase: 0 },
    { period: 25.82, amplitude: 0.03, phase: 1.0 },
    { period: 23.93, amplitude: 0.02, phase: 2.2 },
  ]);
  var STEP_HOURS = 0.1;
  var START = Object.freeze({ span: 48, begin: 9, length: 1 });

  function tide(hours) {
    return COMPONENTS.reduce(function (sum, c) {
      return sum + c.amplitude * Math.cos((2 * Math.PI * hours) / c.period + c.phase);
    }, 0);
  }

  function series(span) {
    var xs = [];
    for (var h = 0; h <= span + 1e-9; h += span > 100 ? 0.5 : STEP_HOURS) xs.push(h);
    return { xs: xs, ys: xs.map(tide) };
  }

  /** 迴圈修正把潮汐當成直線；這裡算潮汐偏離那條直線最多多少。 */
  function leftover(begin, length) {
    var g0 = tide(begin);
    var g1 = tide(begin + length);
    var worst = 0;
    for (var h = 0; h <= length; h += 0.02) {
      worst = Math.max(worst, Math.abs(tide(begin + h) - (g0 + ((g1 - g0) * h) / length)));
    }
    return worst;
  }

  function controlDefs() {
    var twoDays = function (s) { return s.span === 48; };
    return [
      { type: "choice", key: "span", label: "看多久", options: [{ value: 48, label: "2 天" }, { value: 720, label: "30 天" }] },
      { type: "range", key: "begin", label: "迴圈出發時間", min: 0, max: 40, step: 0.5, unit: "時", format: function (v) { return v.toFixed(1); }, show: twoDays },
      { type: "range", key: "length", label: "迴圈長度", min: 0.5, max: 6, step: 0.5, unit: "小時", format: function (v) { return v.toFixed(1); }, show: twoDays },
    ];
  }

  UI.register("tide", function (host) {
    var parts = UI.scaffold(host, {
      title: "試試看：潮汐的樣子，和迴圈該多長",
      charts: [{ name: "plot", caption: "潮汐造成的重力變化（示意）" }],
    });
    var chart = window.GravPlot.create(parts.charts.plot, { xLabel: "時間（小時）", yLabel: "重力變化 (mGal)", height: 240 });
    UI.controls(parts.controls, controlDefs(), START, function (state) {
      var data = series(state.span);
      var items = [{ type: "hline", y: 0 }];
      if (state.span === 48) {
        var end = state.begin + state.length;
        items.push({ type: "band", xs: [state.begin, end], lo: [-0.2, -0.2], hi: [0.2, 0.2], color: "s2", opacity: 0.18 });
        items.push({ type: "segment", x1: state.begin, y1: tide(state.begin), x2: end, y2: tide(end), color: "s2", width: 2 });
      }
      items.push({ type: "line", xs: data.xs, ys: data.ys, color: "s1", width: 2, label: "潮汐" });
      chart.draw({ x: [0, state.span], y: [-0.2, 0.2], items: items });
      if (state.span === 48) {
        var miss = leftover(state.begin, state.length);
        UI.readout(parts.readout, [
          { label: "迴圈期間潮汐改變", value: UI.signed(tide(state.begin + state.length) - tide(state.begin), 3) + " mGal", note: "會和儀器漂移一起被迴圈修正扣掉" },
          { label: "修正後殘留的潮汐", value: "最多 " + miss.toFixed(3) + " mGal", note: miss > 0.01 ? "已經和讀數誤差差不多：迴圈太長" : "比讀數誤差小：可以接受" },
        ]);
        parts.note.textContent = "橘色區段是一個迴圈，橘線是「把潮汐當成直線」的假設。迴圈 1 小時以內，曲線和直線幾乎重合；拉到 4 小時以上就差很多，要先扣理論潮汐或把迴圈切短。";
      } else {
        UI.readout(parts.readout, [
          { label: "一天", value: "兩次高、兩次低", note: "半日潮，週期約 12.4 小時" },
          { label: "一個月", value: "兩次大潮、兩次小潮", note: "大潮的幅度約為小潮的 2.7 倍" },
        ]);
        parts.note.textContent = "幅度每兩週變大一次（大潮：日、月、地球排成一線），再變小（小潮）。示意曲線，只用四個分潮；實際的修正要用測站經緯度與時間算理論潮汐。";
      }
    });
  });
})();
