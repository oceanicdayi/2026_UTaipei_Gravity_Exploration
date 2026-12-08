/* 迴圈觀測的漂移修正：可改數字的表格 + 修正前後的圖。 */
(function () {
  "use strict";
  var P = window.GravPhysics;
  var UI = window.GravUI;

  var CLASS_EXAMPLE = Object.freeze({
    key: "class",
    label: "課堂例題（迴圈一）",
    decimals: 3,
    rows: Object.freeze([
      ["A（基站）", 0, 140.1], ["B", 5, 140.2], ["C", 10, 140.3], ["D", 15, 140.5],
      ["E", 20, 140.25], ["F", 25, 140.35], ["A-2（回基站）", 30, 140.15],
    ]),
  });

  function datasets() {
    var field = window.GRAV_FIELD_1202;
    if (!field) return [CLASS_EXAMPLE];
    return [CLASS_EXAMPLE, Object.freeze({
      key: "field",
      label: "12/2 實習（初步判讀）",
      decimals: 4,
      rows: field.stations.map(function (name, i) { return [name, field.minutes[i], field.means[i]]; }),
    })];
  }

  function tableMarkup(rows) {
    var body = rows
      .map(function (row, i) {
        var name = UI.escapeHtml(row[0]); // 測站名稱來自資料檔，不能直接當 HTML
        return (
          "<tr><th scope=\"row\">" + name + "</th>" +
          '<td><input type="number" step="any" data-col="1" data-row="' + i + '" value="' + Number(row[1]) + '" aria-label="' + name + ' 的時間"></td>' +
          '<td><input type="number" step="any" data-col="2" data-row="' + i + '" value="' + Number(row[2]) + '" aria-label="' + name + ' 的讀數"></td>' +
          '<td data-out="corr"></td><td data-out="fixed"></td><td data-out="rel"></td></tr>'
        );
      })
      .join("");
    return (
      '<div class="gv-table-wrap"><table class="gv-table"><thead><tr><th>測站</th><th>時間（分）</th><th>讀數（mGal）</th>' +
      "<th>修正量</th><th>修正後</th><th>相對基站</th></tr></thead><tbody>" + body + "</tbody></table></div>"
    );
  }

  function readRows(table, rows) {
    return rows.map(function (row, i) {
      var cell = function (col) {
        return parseFloat(table.querySelector('input[data-row="' + i + '"][data-col="' + col + '"]').value);
      };
      return [row[0], cell(1), cell(2)];
    });
  }

  function validate(rows) {
    for (var i = 0; i < rows.length; i += 1) {
      if (!isFinite(rows[i][1]) || !isFinite(rows[i][2])) return "「" + rows[i][0] + "」的時間或讀數不是數字。";
      if (i > 0 && rows[i][1] <= rows[i - 1][1]) return "時間要一站比一站晚（「" + rows[i][0] + "」的時間沒有比前一站晚）。";
    }
    return "";
  }

  function fillTable(table, result, base, decimals) {
    Array.prototype.forEach.call(table.querySelectorAll("tbody tr"), function (tr, i) {
      tr.querySelector('[data-out="corr"]').textContent = UI.fixed(result.corrections[i], decimals + 1);
      tr.querySelector('[data-out="fixed"]').textContent = UI.fixed(result.corrected[i], decimals);
      tr.querySelector('[data-out="rel"]').textContent = UI.signed(result.corrected[i] - base, decimals);
    });
  }

  /** 輸入有問題時，把上一次的結果清掉，免得舊數字和錯誤訊息並排。 */
  function clearResults(table, parts) {
    Array.prototype.forEach.call(table.querySelectorAll("[data-out]"), function (cell) { cell.textContent = "—"; });
    parts.readout.innerHTML = "";
    parts.charts.plot.classList.add("gv-stale");
  }

  function chartSpec(times, readings, result) {
    var base = readings[0];
    var raw = readings.map(function (v) { return v - base; });
    var fixed = result.corrected.map(function (v) { return v - base; });
    var last = times.length - 1;
    var all = raw.concat(fixed);
    var pad = (times[last] - times[0]) * 0.04;
    return {
      x: [times[0] - pad, times[last] + pad],
      y: window.GravPlot.niceDomain(Math.min.apply(null, all), Math.max.apply(null, all), 0.02),
      items: [
        { type: "hline", y: 0 },
        { type: "segment", x1: times[0], y1: 0, x2: times[last], y2: raw[last], color: "mute", dash: "5 4", width: 1.5 },
        { type: "line", xs: times, ys: raw, color: "s2", width: 1, opacity: 0.5 },
        { type: "points", xs: times, ys: raw, color: "s2", hollow: true, label: "修正前" },
        { type: "line", xs: times, ys: fixed, color: "s1", width: 1, opacity: 0.5 },
        { type: "points", xs: times, ys: fixed, color: "s1", label: "修正後" },
      ],
    };
  }

  UI.register("loop", function (host) {
    var sets = datasets();
    var parts = UI.scaffold(host, {
      title: "算算看：迴圈的漂移修正",
      charts: [{ name: "plot", caption: "相對於出發時基站讀數的差（mGal）；灰色虛線是假設漂移隨時間直線變化" }],
    });
    var chart = window.GravPlot.create(parts.charts.plot, { xLabel: "時間（分）", yLabel: "讀數 − 基站 (mGal)", height: 250 });
    var current = sets[0];

    function recompute() {
      var table = parts.extra.querySelector("table");
      var rows = readRows(table, current.rows);
      var problem = validate(rows);
      if (problem) {
        parts.note.textContent = problem + "圖是改之前的結果。";
        parts.note.classList.add("gv-error");
        clearResults(table, parts);
        return;
      }
      parts.note.classList.remove("gv-error");
      parts.charts.plot.classList.remove("gv-stale");
      var times = rows.map(function (r) { return r[1]; });
      var readings = rows.map(function (r) { return r[2]; });
      var result = P.driftCorrect(times, readings);
      var closure = readings[readings.length - 1] - readings[0];
      fillTable(table, result, readings[0], current.decimals);
      chart.draw(chartSpec(times, readings, result));
      UI.readout(parts.readout, [
        { label: "閉合差（回基站 − 出發）", value: UI.signed(closure, current.decimals) + " mGal", note: "同一點前後兩次讀數的差" },
        { label: "經過時間", value: UI.fixed(times[times.length - 1] - times[0], 1) + " 分" },
        { label: "漂移率", value: UI.signed(result.rate, 5) + " mGal/分", note: "約 " + UI.signed(result.rate * 60, 3) + " mGal/時" },
      ]);
      parts.note.textContent = current.key === "field"
        ? "這是 12/2 實習紀錄表的每站平均值，由照片判讀，其中 6 筆讀數仍待確認。時間是從第一站起算的分鐘數。"
        : "表格裡的時間與讀數都可以改。把 A-2 的讀數改成 140.10：閉合差變 0，修正量全部是 0。";
    }

    function load(key) {
      current = sets.filter(function (set) { return set.key === key; })[0] || sets[0];
      parts.extra.innerHTML = tableMarkup(current.rows);
      recompute();
    }

    parts.extra.addEventListener("input", recompute);
    var defs = sets.length > 1
      ? [{ type: "choice", key: "set", label: "資料", options: sets.map(function (set) { return { value: set.key, label: set.label }; }) }]
      : [];
    UI.controls(parts.controls, defs, { set: sets[0].key }, function (state) { load(state.set); });
  });
})();
