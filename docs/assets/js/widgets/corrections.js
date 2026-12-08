/* 修正量計算機：緯度、高程、布蓋密度各造成多少 mGal。 */
(function () {
  "use strict";
  var P = window.GravPhysics;
  var UI = window.GravUI;
  var START = Object.freeze({ latitude: 25.0, height: 100, density: 2.67 });

  function rowsOf(state) {
    var freeAir = P.freeAirCorrection(state.height);
    var bouguer = P.bouguerCorrection(state.density, state.height);
    var perMetre = P.FREE_AIR_GRADIENT - P.bouguerCorrection(state.density, 1);
    return [
      { label: "正常重力 gₙ", value: P.normalGravity(state.latitude).toFixed(1) + " mGal", note: "GRS80，緯度 " + state.latitude.toFixed(2) + "°" },
      { label: "往北 100 m，gₙ 增加", value: (P.latitudeGradient(state.latitude) * 0.1).toFixed(3) + " mGal", note: "＝ 0.812 sin 2φ × 0.1 km" },
      { label: "自由空間修正", value: UI.signed(freeAir, 2) + " mGal", note: "＋0.3086 × " + state.height + " m" },
      { label: "布蓋修正", value: UI.signed(-bouguer, 2) + " mGal", note: "−0.04194 × " + state.density.toFixed(2) + " × " + state.height + " m" },
      { label: "兩者合計", value: UI.signed(freeAir - bouguer, 2) + " mGal", note: "每公尺 " + perMetre.toFixed(3) + " mGal" },
      { label: "高程量錯 10 cm", value: "差 " + (perMetre * 0.1).toFixed(3) + " mGal", note: "已經比重力儀的讀數誤差大" },
    ];
  }

  UI.register("corrections", function (host) {
    var parts = UI.scaffold(host, { title: "算算看：各項修正有多大" });
    var defs = [
      { type: "range", key: "latitude", label: "緯度 φ", min: 21.5, max: 25.5, step: 0.01, unit: "°N", format: function (v) { return v.toFixed(2); } },
      { type: "range", key: "height", label: "高程 h", min: 0, max: 1000, step: 1, unit: "m", format: function (v) { return v.toFixed(0); } },
      { type: "range", key: "density", label: "布蓋密度 ρ", min: 1.8, max: 2.9, step: 0.01, unit: "g/cm³", format: function (v) { return v.toFixed(2); } },
    ];
    UI.controls(parts.controls, defs, START, function (state) {
      UI.readout(parts.readout, rowsOf(state));
      parts.note.textContent =
        "把高程拉到 1000 m：自由空間與布蓋修正都是上百 mGal，而要找的異常常只有幾 mGal。所以高程一定要量準，布蓋密度也要選對。";
    });
  });
})();
