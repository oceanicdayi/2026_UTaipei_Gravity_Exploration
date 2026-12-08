/* 疊加原理：兩個方向相反的階梯（地塹）加一個高密度圓柱。 */
(function () {
  "use strict";
  var P = window.GravPhysics;
  var UI = window.GravUI;
  var UNIT = "km";
  var XS = P.linspace(-12, 12, 241);
  var DEPTH = 4;
  var SHALLOW = 1; // 地塹外的基盤頂深度 (km)
  var THROW = 1; // 落差 (km)
  var CONTRAST = -0.35; // 沉積層 − 基盤 (g/cm³)
  var INTRUSION = Object.freeze({ z: 1.0, R: 0.5, drho: 0.4 });
  var OFFSET_LIMIT = 0.5; // 最陡處離斷層多遠算「偏掉」(km)
  var START = Object.freeze({ left: true, right: true, body: true, width: 6, xc: 5.5 });

  function bodiesOf(state) {
    var middle = SHALLOW + THROW / 2;
    return {
      left: { shape: "step", x0: -state.width / 2, t: THROW, z: middle, drho: CONTRAST },
      right: { shape: "step", x0: state.width / 2, t: THROW, z: middle, drho: -CONTRAST },
      body: { shape: "cylinder", x0: state.xc, z: INTRUSION.z, R: INTRUSION.R, drho: INTRUSION.drho },
    };
  }

  function curves(state) {
    var bodies = bodiesOf(state);
    var part = function (key) {
      return XS.map(function (x) { return state[key] ? P.anomaly(x, bodies[key], UNIT) : 0; });
    };
    var left = part("left");
    var right = part("right");
    var body = part("body");
    return {
      left: left,
      right: right,
      body: body,
      total: XS.map(function (_, i) { return left[i] + right[i] + body[i]; }),
    };
  }

  /** 梯度最陡的位置（下降最快、上升最快各一）。 */
  function steepest(total) {
    var down = { slope: 0, x: NaN };
    var up = { slope: 0, x: NaN };
    for (var i = 1; i < XS.length; i += 1) {
      var slope = (total[i] - total[i - 1]) / (XS[i] - XS[i - 1]);
      var x = (XS[i] + XS[i - 1]) / 2;
      if (slope < down.slope) down = { slope: slope, x: x };
      if (slope > up.slope) up = { slope: slope, x: x };
    }
    return { down: down, up: up };
  }

  function sectionItems(state) {
    var half = state.width / 2;
    var deep = SHALLOW + THROW;
    // 基盤頂深度：左段、中段、右段。只開一條斷層時，就是單一個階梯。
    var leftTop = state.right && !state.left ? deep : SHALLOW;
    var middleTop = state.left || state.right ? deep : SHALLOW;
    var rightTop = state.left && !state.right ? deep : SHALLOW;
    var items = [
      { type: "poly", fill: "earth", points: [[-12, 0], [12, 0], [12, DEPTH], [-12, DEPTH]] },
      { type: "poly", fill: "rock", points: [[-12, leftTop], [-half, leftTop], [-half, middleTop], [half, middleTop], [half, rightTop], [12, rightTop], [12, DEPTH], [-12, DEPTH]] },
      { type: "text", x: -11.5, y: 0.55, text: "沉積層", color: "ink", plain: true },
      { type: "text", x: -11.5, y: 3.5, text: "基盤", color: "ink", plain: true },
    ];
    if (state.body) {
      items.push({ type: "circle", x: state.xc, y: INTRUSION.z, r: INTRUSION.R, fill: "s3" });
    }
    return items;
  }

  function readoutRows(state, total) {
    var edge = steepest(total);
    var min = Math.min.apply(null, total);
    var rows = [{ label: "合計的最低值", value: UI.fixed(min, 2) + " mGal", note: "在 x = " + UI.fixed(XS[total.indexOf(min)], 1) + " km" }];
    if (state.left) {
      rows.push({ label: "下降最陡處", value: "x = " + UI.fixed(edge.down.x, 2) + " km", note: faultNote("左斷層", -state.width / 2, edge.down.x) });
    }
    if (state.right) {
      rows.push({ label: "上升最陡處", value: "x = " + UI.fixed(edge.up.x, 2) + " km", note: faultNote("右斷層", state.width / 2, edge.up.x) });
    }
    return rows;
  }

  /** 最陡處離斷層超過 OFFSET_LIMIT 時，直接說出來：這正是疊加之後容易讀錯的地方。 */
  function faultNote(name, faultX, steepestX) {
    var where = name + "在 x = " + UI.fixed(faultX, 2) + " km";
    return Math.abs(steepestX - faultX) > OFFSET_LIMIT ? where + "：最陡處被別的異常體拉走了" : where;
  }

  UI.register("superpose", function (host) {
    var parts = UI.scaffold(host, {
      title: "試試看：把剖面拆成簡單形狀再相加",
      charts: [{ name: "curve" }, { name: "section", caption: "地下剖面（縱軸是深度，不誇大）" }],
    });
    var curve = window.GravPlot.create(parts.charts.curve, { xLabel: "水平距離 x (km)", yLabel: "Δg (mGal)", height: 270 });
    var section = window.GravPlot.create(parts.charts.section, { equal: true, invertY: true, hover: false, yLabel: "深度 (km)", yTicks: 3 });
    var defs = [
      { type: "checkbox", key: "left", label: "左斷層（右側下陷）" },
      { type: "checkbox", key: "right", label: "右斷層（右側抬升）" },
      { type: "checkbox", key: "body", label: "高密度侵入體（圓柱）" },
      { type: "range", key: "width", label: "兩條斷層的間距", min: 1, max: 12, step: 0.5, unit: "km", format: function (v) { return v.toFixed(1); } },
      { type: "range", key: "xc", label: "侵入體的位置", min: -10, max: 10, step: 0.5, unit: "km", format: function (v) { return UI.signed(v, 1); } },
    ];
    UI.controls(parts.controls, defs, START, function (state) {
      var c = curves(state);
      curve.draw({
        x: [-12, 12],
        y: [-18, 16],
        items: [
          { type: "hline", y: 0 },
          { type: "line", xs: XS, ys: c.left, color: "s1", width: 1.5, label: "左斷層" },
          { type: "line", xs: XS, ys: c.right, color: "s2", width: 1.5, label: "右斷層" },
          { type: "line", xs: XS, ys: c.body, color: "s3", width: 1.5, label: "侵入體" },
          { type: "line", xs: XS, ys: c.total, color: "ink", width: 3, label: "合計（地表量到的）" },
        ],
      });
      section.draw({ x: [-12, 12], y: [0, DEPTH], items: sectionItems(state) });
      UI.readout(parts.readout, readoutRows(state, c.total));
      parts.note.textContent =
        "把間距縮到 2 km 以下：兩條斷層的效應互相抵消，凹槽變淺，最陡處也不再剛好在斷層上。把侵入體移進地塹：局部的隆起疊在凹槽裡，單看剖面很容易讀錯斷層的落差。";
    });
  });
})();
