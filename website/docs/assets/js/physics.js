/* 重力公式與統計小工具（純函式，不碰畫面）。
 * 重力一律 mGal、密度差 g/cm³；長度單位由 unit 決定（"m" 或 "km"）。
 * 瀏覽器用 window.GravPhysics，Node 測試用 require()。
 */
(function (root) {
  "use strict";

  // G = 6.6743e-11 m³/(kg·s²)；換成「mGal ／ (g/cm³ · m)」是 0.0066743。
  var G_PER_M = 0.0066743;
  var UNIT_SCALE = Object.freeze({ m: 1, km: 1000 });

  var NORMAL_GRAVITY_EQUATOR = 978032.677; // GRS80，mGal
  var NORMAL_GRAVITY_C2 = 0.005279041;
  var NORMAL_GRAVITY_C4 = 0.000023272;
  var LATITUDE_GRADIENT = 0.812; // mGal/km，乘 sin 2φ
  var FREE_AIR_GRADIENT = 0.3086; // mGal/m
  var SPHERE_HALF_WIDTH = Math.sqrt(Math.pow(2, 2 / 3) - 1); // ≈ 0.766

  function gravityConstant(unit) {
    var scale = UNIT_SCALE[unit];
    if (!scale) {
      throw new Error("unit 只能是 m 或 km：" + unit);
    }
    return G_PER_M * scale;
  }

  /** 常數 2G、2πG、(4/3)πG，對應階梯、圓柱（與無限板）、球。 */
  function constants(unit) {
    var g = gravityConstant(unit);
    return Object.freeze({
      step: 2 * g,
      slab: 2 * Math.PI * g,
      sphere: (4 / 3) * Math.PI * g,
    });
  }

  function sphere(x, body, unit) {
    var u = x - body.x0;
    return (
      (constants(unit).sphere * body.drho * Math.pow(body.R, 3) * body.z) /
      Math.pow(u * u + body.z * body.z, 1.5)
    );
  }

  function cylinder(x, body, unit) {
    var u = x - body.x0;
    return (constants(unit).slab * body.drho * body.R * body.R * body.z) / (u * u + body.z * body.z);
  }

  /** 斷層階梯：x0 右側多（或少）一層厚 t 的岩層，z 是階梯中點深度。 */
  function step(x, body, unit) {
    return constants(unit).step * body.drho * body.t * (Math.PI / 2 + Math.atan((x - body.x0) / body.z));
  }

  function slab(drho, thickness, unit) {
    return constants(unit).slab * drho * thickness;
  }

  var SHAPES = Object.freeze({ sphere: sphere, cylinder: cylinder, step: step });

  function anomaly(x, body, unit) {
    var fn = SHAPES[body.shape];
    if (!fn) {
      throw new Error("未知的形狀：" + body.shape);
    }
    return fn(x, body, unit);
  }

  /** 多個形狀相加（疊加原理）。 */
  function superpose(x, bodies, unit) {
    return bodies.reduce(function (sum, body) {
      return sum + anomaly(x, body, unit);
    }, 0);
  }

  /** 半高半寬：圓柱 = z，球 ≈ 0.766 z；階梯沒有這個量。 */
  function halfWidth(body) {
    if (body.shape === "cylinder") return body.z;
    if (body.shape === "sphere") return SPHERE_HALF_WIDTH * body.z;
    return NaN;
  }

  /** GRS80 正常重力（mGal），緯度用度。 */
  function normalGravity(latitudeDeg) {
    var s2 = Math.pow(Math.sin((latitudeDeg * Math.PI) / 180), 2);
    return NORMAL_GRAVITY_EQUATOR * (1 + NORMAL_GRAVITY_C2 * s2 + NORMAL_GRAVITY_C4 * s2 * s2);
  }

  /** 往北每公里正常重力增加多少（mGal/km）。 */
  function latitudeGradient(latitudeDeg) {
    return LATITUDE_GRADIENT * Math.sin((2 * latitudeDeg * Math.PI) / 180);
  }

  function freeAirCorrection(heightM) {
    return FREE_AIR_GRADIENT * heightM;
  }

  function bouguerCorrection(density, heightM) {
    return constants("m").slab * density * heightM;
  }

  /** 迴圈漂移：基站前後兩次讀數的差除以時間；各站扣掉「漂移率 × 經過時間」。 */
  function driftCorrect(times, readings) {
    var n = times.length;
    if (n < 2 || readings.length !== n) {
      throw new Error("至少要兩筆讀數，時間與讀數的筆數要相同");
    }
    var elapsed = times[n - 1] - times[0];
    if (!(elapsed > 0)) {
      throw new Error("最後一筆的時間要比第一筆晚");
    }
    var rate = (readings[n - 1] - readings[0]) / elapsed;
    var corrections = times.map(function (t) {
      return rate * (t - times[0]);
    });
    var corrected = readings.map(function (value, i) {
      return value - corrections[i];
    });
    return { rate: rate, corrections: corrections, corrected: corrected };
  }

  function mean(values) {
    return (
      values.reduce(function (sum, v) {
        return sum + v;
      }, 0) / values.length
    );
  }

  function rms(values) {
    return Math.sqrt(
      mean(
        values.map(function (v) {
          return v * v;
        })
      )
    );
  }

  /** 正規化誤差 χ = √(平均的 (殘差/σ)²)。 */
  function chi(residuals, sigma) {
    if (!(sigma > 0)) {
      throw new Error("σ 要大於 0");
    }
    return rms(residuals) / sigma;
  }

  /** 殘差同號最長連續幾站（0 視為中斷）。 */
  function longestRun(residuals) {
    var best = 0;
    var run = 0;
    var last = 0;
    residuals.forEach(function (value) {
      var sign = value > 0 ? 1 : value < 0 ? -1 : 0;
      run = sign !== 0 && sign === last ? run + 1 : sign !== 0 ? 1 : 0;
      last = sign;
      if (run > best) best = run;
    });
    return best;
  }

  function correlation(a, b) {
    if (a.length !== b.length || a.length < 2) {
      throw new Error("兩組資料的長度要相同，且至少兩點");
    }
    var ma = mean(a);
    var mb = mean(b);
    var sab = 0;
    var saa = 0;
    var sbb = 0;
    for (var i = 0; i < a.length; i += 1) {
      sab += (a[i] - ma) * (b[i] - mb);
      saa += (a[i] - ma) * (a[i] - ma);
      sbb += (b[i] - mb) * (b[i] - mb);
    }
    return saa > 0 && sbb > 0 ? sab / Math.sqrt(saa * sbb) : 0;
  }

  /** 高斯低通：波長等於 cutoff 的成分剩一半。邊緣用範圍內的權重正規化。 */
  function gaussianLowPass(xs, ys, cutoff) {
    var sigma = (cutoff * Math.sqrt(Math.log(2) / 2)) / Math.PI;
    return xs.map(function (x) {
      var weightSum = 0;
      var valueSum = 0;
      for (var j = 0; j < xs.length; j += 1) {
        var d = (xs[j] - x) / sigma;
        if (Math.abs(d) > 4) continue;
        var w = Math.exp(-0.5 * d * d);
        weightSum += w;
        valueSum += w * ys[j];
      }
      return valueSum / weightSum;
    });
  }

  function linspace(start, end, count) {
    var out = [];
    for (var i = 0; i < count; i += 1) {
      out.push(start + ((end - start) * i) / (count - 1));
    }
    return out;
  }

  /** 可重現的亂數（mulberry32）與標準常態亂數。示範資料用，固定種子。 */
  function randomSource(seed) {
    var state = seed >>> 0;
    function uniform() {
      state = (state + 0x6d2b79f5) >>> 0;
      var t = state;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    }
    function normal() {
      var u1 = Math.max(uniform(), 1e-12);
      return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * uniform());
    }
    return { uniform: uniform, normal: normal };
  }

  var api = Object.freeze({
    FREE_AIR_GRADIENT: FREE_AIR_GRADIENT,
    SPHERE_HALF_WIDTH: SPHERE_HALF_WIDTH,
    constants: constants,
    sphere: sphere,
    cylinder: cylinder,
    step: step,
    slab: slab,
    anomaly: anomaly,
    superpose: superpose,
    halfWidth: halfWidth,
    normalGravity: normalGravity,
    latitudeGradient: latitudeGradient,
    freeAirCorrection: freeAirCorrection,
    bouguerCorrection: bouguerCorrection,
    driftCorrect: driftCorrect,
    mean: mean,
    rms: rms,
    chi: chi,
    longestRun: longestRun,
    correlation: correlation,
    gaussianLowPass: gaussianLowPass,
    linspace: linspace,
    randomSource: randomSource,
  });

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.GravPhysics = api;
  }
})(typeof window !== "undefined" ? window : this);
