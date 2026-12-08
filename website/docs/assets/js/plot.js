/* 小型 SVG 圖表：座標軸、線、點、誤差帶、幾何圖形、圖例與游標讀值。
 * 用法：var chart = GravPlot.create(host, {xLabel, yLabel, height}); chart.draw({x, y, items});
 * 顏色用角色名稱（s1、s2、s3、ink、mute…），實際色碼在 widgets.css。
 */
(function (root) {
  "use strict";

  var COLORS = Object.freeze({
    s1: "var(--gv-s1)",
    s2: "var(--gv-s2)",
    s3: "var(--gv-s3)",
    ink: "var(--gv-ink)",
    mute: "var(--gv-mute)",
    grid: "var(--gv-grid)",
    axis: "var(--gv-axis)",
    earth: "var(--gv-earth)",
    rock: "var(--gv-rock)",
    surface: "var(--gv-surface)",
  });
  var DEFAULTS = Object.freeze({
    height: 260,
    margin: Object.freeze({ top: 14, right: 18, bottom: 42, left: 58 }),
    xLabel: "",
    yLabel: "",
    equal: false, // x、y 同比例（剖面用），高度自動算
    invertY: false, // 深度往下
    hover: true,
    xTicks: 7,
    yTicks: 5,
  });
  var MIN_WIDTH = 280;
  var BLEED = 6; // 裁切框比繪圖區大一點 (px)，剛好在邊界上的點才不會被切一半
  var clipSerial = 0;

  function color(name) {
    return COLORS[name] || name || COLORS.ink;
  }

  function escapeText(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function niceStep(span, target) {
    var raw = span / Math.max(target, 1);
    var power = Math.pow(10, Math.floor(Math.log10(raw)));
    var ratio = raw / power;
    var nice = ratio < 1.5 ? 1 : ratio < 3.5 ? 2 : ratio < 7.5 ? 5 : 10;
    return nice * power;
  }

  function ticks(min, max, target) {
    var step = niceStep(max - min, target);
    var first = Math.ceil(min / step - 1e-9) * step;
    var values = [];
    for (var v = first; v <= max + step * 1e-9; v += step) {
      values.push(Math.abs(v) < step * 1e-9 ? 0 : v);
    }
    return { values: values, step: step };
  }

  function decimalsFor(step) {
    return Math.min(5, Math.max(0, -Math.floor(Math.log10(step) + 1e-9)));
  }

  function formatNumber(value, decimals) {
    return value.toFixed(decimals).replace("-", "−");
  }

  /** 把資料範圍放寬到好看的刻度上；範圍為 0 時給一個最小寬度。 */
  function niceDomain(min, max, minSpan) {
    var lo = Math.min(min, max);
    var hi = Math.max(min, max);
    if (hi - lo < (minSpan || 1e-9)) {
      var mid = (hi + lo) / 2;
      lo = mid - (minSpan || 1) / 2;
      hi = mid + (minSpan || 1) / 2;
    }
    var step = niceStep(hi - lo, 4);
    return [Math.floor(lo / step + 1e-9) * step, Math.ceil(hi / step - 1e-9) * step];
  }

  function layout(host, opts, spec) {
    var m = opts.margin;
    var width = Math.max(MIN_WIDTH, host.clientWidth || 680);
    var plotW = width - m.left - m.right;
    var xSpan = spec.x[1] - spec.x[0];
    var ySpan = spec.y[1] - spec.y[0];
    var plotH = opts.equal ? (plotW * ySpan) / xSpan : opts.height - m.top - m.bottom;
    return {
      width: width,
      height: plotH + m.top + m.bottom,
      left: m.left,
      top: m.top,
      plotW: plotW,
      plotH: plotH,
      sx: function (x) {
        return m.left + ((x - spec.x[0]) / xSpan) * plotW;
      },
      sy: function (y) {
        var f = (y - spec.y[0]) / ySpan;
        return m.top + (opts.invertY ? f : 1 - f) * plotH;
      },
      lengthX: function (d) {
        return (d / xSpan) * plotW;
      },
      invertX: function (px) {
        return spec.x[0] + ((px - m.left) / plotW) * xSpan;
      },
    };
  }

  function pathOf(xs, ys, g) {
    var d = "";
    var pen = false;
    for (var i = 0; i < xs.length; i += 1) {
      if (!isFinite(ys[i])) {
        pen = false;
        continue;
      }
      d += (pen ? "L" : "M") + g.sx(xs[i]).toFixed(1) + " " + g.sy(ys[i]).toFixed(1);
      pen = true;
    }
    return d;
  }

  var RENDER = {
    line: function (it, g) {
      return (
        '<path d="' + pathOf(it.xs, it.ys, g) + '" fill="none" style="stroke:' + color(it.color) +
        '" stroke-width="' + (it.width || 2) + '" stroke-linejoin="round" stroke-linecap="round"' +
        (it.dash ? ' stroke-dasharray="' + it.dash + '"' : "") + (it.opacity ? ' opacity="' + it.opacity + '"' : "") + "/>"
      );
    },
    points: function (it, g) {
      var r = it.r || 4;
      return it.xs
        .map(function (x, i) {
          return (
            '<circle cx="' + g.sx(x).toFixed(1) + '" cy="' + g.sy(it.ys[i]).toFixed(1) + '" r="' + r +
            '" style="fill:' + (it.hollow ? color("surface") : color(it.color)) + ";stroke:" +
            (it.hollow ? color(it.color) : color("surface")) + '" stroke-width="' + (it.hollow ? 1.6 : 1.2) + '"/>'
          );
        })
        .join("");
    },
    errors: function (it, g) {
      return it.xs
        .map(function (x, i) {
          var px = g.sx(x).toFixed(1);
          return (
            '<line x1="' + px + '" x2="' + px + '" y1="' + g.sy(it.ys[i] - it.err).toFixed(1) + '" y2="' +
            g.sy(it.ys[i] + it.err).toFixed(1) + '" style="stroke:' + color(it.color) + '" stroke-width="1" opacity="0.55"/>'
          );
        })
        .join("");
    },
    band: function (it, g) {
      var upper = pathOf(it.xs, it.hi, g);
      var lower = pathOf(it.xs.slice().reverse(), it.lo.slice().reverse(), g).replace("M", "L");
      return '<path d="' + upper + lower + 'Z" style="fill:' + color(it.color) + '" opacity="' + (it.opacity || 0.15) + '"/>';
    },
    hline: function (it, g) {
      return RENDER.segment({ x1: g.x0, x2: g.x1, y1: it.y, y2: it.y, color: it.color || "axis", dash: it.dash, width: it.width || 1 }, g);
    },
    vline: function (it, g) {
      return RENDER.segment({ x1: it.x, x2: it.x, y1: g.y0, y2: g.y1, color: it.color || "axis", dash: it.dash, width: it.width || 1 }, g);
    },
    segment: function (it, g) {
      return (
        '<line x1="' + g.sx(it.x1).toFixed(1) + '" y1="' + g.sy(it.y1).toFixed(1) + '" x2="' + g.sx(it.x2).toFixed(1) +
        '" y2="' + g.sy(it.y2).toFixed(1) + '" style="stroke:' + color(it.color) + '" stroke-width="' + (it.width || 1.5) + '"' +
        (it.dash ? ' stroke-dasharray="' + it.dash + '"' : "") + "/>"
      );
    },
    text: function (it, g) {
      return (
        '<text x="' + (g.sx(it.x) + (it.dx || 0)).toFixed(1) + '" y="' + (g.sy(it.y) + (it.dy || 0)).toFixed(1) +
        '" text-anchor="' + (it.anchor || "start") + '" class="gp-label' + (it.strong ? " gp-strong" : "") + (it.plain ? " gp-plain" : "") +
        '" style="fill:' + color(it.color || "ink") + '">' + escapeText(it.text) + "</text>"
      );
    },
    circle: function (it, g) {
      return (
        '<circle cx="' + g.sx(it.x).toFixed(1) + '" cy="' + g.sy(it.y).toFixed(1) + '" r="' +
        Math.max(1.5, g.lengthX(it.r)).toFixed(1) + '" style="fill:' + color(it.fill || "s1") + ";stroke:" +
        color(it.stroke || "surface") + '" stroke-width="' + (it.strokeWidth || 1.5) + '" opacity="' + (it.opacity || 1) + '"' +
        (it.dash ? ' stroke-dasharray="' + it.dash + '"' : "") + "/>"
      );
    },
    poly: function (it, g) {
      var pts = it.points
        .map(function (p) {
          return g.sx(p[0]).toFixed(1) + "," + g.sy(p[1]).toFixed(1);
        })
        .join(" ");
      return (
        '<polygon points="' + pts + '" style="fill:' + color(it.fill || "rock") + ";stroke:" + color(it.stroke || "none") +
        '" stroke-width="' + (it.strokeWidth || 1) + '" opacity="' + (it.opacity || 1) + '"/>'
      );
    },
    dot: function (it, g) {
      return (
        '<circle cx="' + g.sx(it.x).toFixed(1) + '" cy="' + g.sy(it.y).toFixed(1) + '" r="' + (it.r || 5) +
        '" style="fill:' + color(it.color) + ";stroke:" + color("surface") + '" stroke-width="2"/>'
      );
    },
  };

  function axesMarkup(g, opts, spec) {
    var xt = ticks(spec.x[0], spec.x[1], opts.xTicks);
    var yt = ticks(spec.y[0], spec.y[1], opts.yTicks);
    var xd = decimalsFor(xt.step);
    var yd = decimalsFor(yt.step);
    var out = "";
    var bottom = g.top + g.plotH;
    yt.values.forEach(function (v) {
      var py = g.sy(v).toFixed(1);
      out += '<line class="gp-grid" x1="' + g.left + '" x2="' + (g.left + g.plotW) + '" y1="' + py + '" y2="' + py + '"/>';
      out += '<text class="gp-tick" text-anchor="end" x="' + (g.left - 8) + '" y="' + (g.sy(v) + 4).toFixed(1) + '">' + formatNumber(v, yd) + "</text>";
    });
    xt.values.forEach(function (v) {
      var px = g.sx(v).toFixed(1);
      out += '<line class="gp-tickmark" x1="' + px + '" x2="' + px + '" y1="' + bottom + '" y2="' + (bottom + 4) + '"/>';
      out += '<text class="gp-tick" text-anchor="middle" x="' + px + '" y="' + (bottom + 18) + '">' + formatNumber(v, xd) + "</text>";
    });
    out += '<line class="gp-axis" x1="' + g.left + '" x2="' + (g.left + g.plotW) + '" y1="' + bottom + '" y2="' + bottom + '"/>';
    if (opts.xLabel) {
      out += '<text class="gp-axis-title" text-anchor="middle" x="' + (g.left + g.plotW / 2) + '" y="' + (bottom + 36) + '">' + escapeText(opts.xLabel) + "</text>";
    }
    if (opts.yLabel) {
      var cy = g.top + g.plotH / 2;
      out += '<text class="gp-axis-title" text-anchor="middle" transform="rotate(-90 14 ' + cy + ')" x="14" y="' + (cy + 4) + '">' + escapeText(opts.yLabel) + "</text>";
    }
    return { markup: out, yDecimals: yd, xDecimals: xd };
  }

  function legendMarkup(items) {
    var labelled = items.filter(function (it) {
      return it.label && (it.type === "line" || it.type === "points");
    });
    if (labelled.length < 2) return "";
    return labelled
      .map(function (it) {
        var swatch = it.type === "points" ? "gp-swatch gp-swatch-dot" : "gp-swatch" + (it.dash ? " gp-swatch-dash" : "");
        return '<span class="gp-key"><span class="' + swatch + '" style="color:' + color(it.color) + '"></span>' + escapeText(it.label) + "</span>";
      })
      .join("");
  }

  function nearestIndex(xs, x) {
    var best = 0;
    for (var i = 1; i < xs.length; i += 1) {
      if (Math.abs(xs[i] - x) < Math.abs(xs[best] - x)) best = i;
    }
    return best;
  }

  function create(host, options) {
    var opts = Object.assign({}, DEFAULTS, options || {});
    var clipId = "gp-clip-" + (clipSerial += 1);
    host.classList.add("gp-host");
    host.innerHTML = '<div class="gp-legend"></div><div class="gp-plot"></div><div class="gp-tip" hidden></div>';
    var legendEl = host.querySelector(".gp-legend");
    var plotEl = host.querySelector(".gp-plot");
    var tipEl = host.querySelector(".gp-tip");
    var spec = null;
    var geometry = null;
    var decimals = { x: 1, y: 2 };

    function render() {
      if (!spec) return;
      var g = layout(host, opts, spec);
      g.x0 = spec.x[0];
      g.x1 = spec.x[1];
      g.y0 = spec.y[0];
      g.y1 = spec.y[1];
      geometry = g;
      var axes = axesMarkup(g, opts, spec);
      decimals = { x: axes.xDecimals, y: axes.yDecimals };
      var body = spec.items
        .map(function (it) {
          return RENDER[it.type](it, g);
        })
        .join("");
      plotEl.innerHTML =
        '<svg viewBox="0 0 ' + g.width + " " + g.height.toFixed(0) + '" width="' + g.width + '" height="' + g.height.toFixed(0) +
        '" role="img" aria-label="' + escapeText(opts.ariaLabel || opts.yLabel || "圖") + '">' +
        '<defs><clipPath id="' + clipId + '"><rect x="' + (g.left - BLEED) + '" y="' + (g.top - BLEED) + '" width="' + (g.plotW + 2 * BLEED) + '" height="' + (g.plotH + 2 * BLEED).toFixed(1) + '"/></clipPath></defs>' +
        axes.markup +
        '<g clip-path="url(#' + clipId + ')">' + body + '<g class="gp-cross"></g></g>' +
        "</svg>";
      legendEl.innerHTML = legendMarkup(spec.items);
    }

    function hideTip() {
      tipEl.hidden = true;
      var cross = plotEl.querySelector(".gp-cross");
      if (cross) cross.innerHTML = "";
    }

    function showTip(event) {
      if (!spec || !geometry || !opts.hover) return;
      var rect = plotEl.getBoundingClientRect();
      var px = event.clientX - rect.left;
      var g = geometry;
      if (px < g.left || px > g.left + g.plotW) return hideTip();
      var x = g.invertX(px);
      var rows = [];
      var marks = "";
      var snapX = null;
      spec.items.forEach(function (it) {
        if (!it.label || (it.type !== "line" && it.type !== "points")) return;
        var i = nearestIndex(it.xs, x);
        if (!isFinite(it.ys[i])) return;
        if (snapX === null) snapX = it.xs[i];
        rows.push('<div><span class="gp-swatch" style="color:' + color(it.color) + '"></span>' + escapeText(it.label) +
          "　<b>" + formatNumber(it.ys[i], decimals.y + 1) + "</b></div>");
        marks += '<circle cx="' + g.sx(it.xs[i]).toFixed(1) + '" cy="' + g.sy(it.ys[i]).toFixed(1) + '" r="4" style="fill:' +
          color(it.color) + ";stroke:" + color("surface") + '" stroke-width="2"/>';
      });
      if (!rows.length) return hideTip();
      var cx = g.sx(snapX).toFixed(1);
      plotEl.querySelector(".gp-cross").innerHTML =
        '<line class="gp-crossline" x1="' + cx + '" x2="' + cx + '" y1="' + g.top + '" y2="' + (g.top + g.plotH) + '"/>' + marks;
      tipEl.innerHTML = '<div class="gp-tip-x">' + escapeText(opts.xLabel || "x") + "：" + formatNumber(snapX, decimals.x + 1) + "</div>" + rows.join("");
      tipEl.hidden = false;
      var tipLeft = px + 14;
      if (tipLeft + tipEl.offsetWidth > g.width) tipLeft = px - tipEl.offsetWidth - 14;
      tipEl.style.left = Math.max(0, tipLeft) + "px";
      tipEl.style.top = plotEl.offsetTop + g.top + 4 + "px";
    }

    plotEl.addEventListener("pointermove", showTip);
    plotEl.addEventListener("pointerleave", hideTip);
    if (typeof ResizeObserver !== "undefined") {
      var lastWidth = 0;
      new ResizeObserver(function () {
        var width = host.clientWidth;
        if (width && Math.abs(width - lastWidth) > 1) {
          lastWidth = width;
          render();
        }
      }).observe(host);
    }

    return Object.freeze({
      draw: function (nextSpec) {
        spec = nextSpec;
        render();
      },
    });
  }

  root.GravPlot = Object.freeze({
    create: create,
    niceDomain: niceDomain,
    formatNumber: formatNumber,
  });
})(window);
