// 用教材裡的算例核對公式。在 website/ 底下跑：node --test tests/physics.test.js
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const P = require("../docs/assets/js/physics.js");

const near = (actual, expected, tolerance) =>
  assert.ok(Math.abs(actual - expected) <= tolerance, `${actual} 應該約等於 ${expected}（±${tolerance}）`);

test("常數：km 是 13.35、41.94、27.96；m 是千分之一", () => {
  const km = P.constants("km");
  near(km.step, 13.35, 0.005);
  near(km.slab, 41.94, 0.005);
  near(km.sphere, 27.96, 0.005);
  near(P.constants("m").slab, 0.04194, 0.000005);
  assert.throws(() => P.constants("mile"));
});

test("斷層階梯：作業一附錄的算例", () => {
  const body = { shape: "step", x0: 0, t: 1, z: 1.5, drho: -0.3 };
  const expected = [[-3, -1.86], [-1.5, -3.15], [0, -6.29], [1.5, -9.44], [3, -10.73]];
  expected.forEach(([x, value]) => near(P.step(x, body, "km"), value, 0.01));
  near(P.step(1e9, body, "km"), -12.58, 0.01);
  near(P.step(1e9, body, "km"), P.slab(-0.3, 1, "km"), 1e-6);
});

test("水平圓柱：作業一附錄的算例，半高半寬等於深度", () => {
  const body = { shape: "cylinder", x0: 0, z: 2, R: 1, drho: 0.3 };
  [[0, 6.29], [1, 5.03], [2, 3.15], [4, 1.26]].forEach(([x, value]) =>
    near(P.cylinder(x, body, "km"), value, 0.01));
  near(P.cylinder(P.halfWidth(body), body, "km"), P.cylinder(0, body, "km") / 2, 1e-9);
});

test("球：半高半寬約 0.77 z；簡報非唯一性的兩個模型曲線相同", () => {
  const body = { shape: "sphere", x0: 0, z: 2, R: 1, drho: 0.3 };
  near(P.SPHERE_HALF_WIDTH, 0.766, 0.001);
  near(P.sphere(P.halfWidth(body), body, "km"), P.sphere(0, body, "km") / 2, 1e-9);
  near(P.sphere(0, body, "km"), 2.1, 0.01);
  const other = { shape: "sphere", x0: 0, z: 2, R: Math.cbrt(0.5), drho: 0.6 };
  [-4, -1, 0, 2, 6].forEach((x) => near(P.sphere(x, other, "km"), P.sphere(x, body, "km"), 1e-9));
});

test("公尺與公里算出來一樣", () => {
  const km = { shape: "cylinder", x0: 0.1, z: 0.012, R: 0.004, drho: -2.0 };
  const m = { shape: "cylinder", x0: 100, z: 12, R: 4, drho: -2.0 };
  near(P.cylinder(0.1, km, "km"), P.cylinder(100, m, "m"), 1e-9);
  near(P.cylinder(100, m, "m"), -0.112, 0.001); // 簡報：淺層空洞約 −0.1 mGal
});

test("疊加：兩個方向相反的階梯，遠處回到 0", () => {
  const bodies = [
    { shape: "step", x0: -2, t: 1, z: 1.5, drho: -0.3 },
    { shape: "step", x0: 2, t: 1, z: 1.5, drho: 0.3 },
  ];
  near(P.superpose(1e9, bodies, "km"), 0, 1e-6);
  assert.ok(P.superpose(0, bodies, "km") < -5);
  assert.throws(() => P.anomaly(0, { shape: "cube" }, "km"));
});

test("修正量：正常重力、緯度梯度、自由空間、布蓋", () => {
  near(P.normalGravity(0), 978032.677, 1e-6);
  near(P.normalGravity(90), 983218.6, 0.1);
  near(P.normalGravity(45), 980619.9, 0.05); // 中緯度：兩個係數都有作用
  near(P.normalGravity(90) - P.normalGravity(0), 5186, 1); // 簡報：約 5,200
  near(P.latitudeGradient(24.97), 0.62, 0.005); // 作業二附錄：中壢約 0.62 mGal/km
  const numeric = (P.normalGravity(25.001) - P.normalGravity(24.999)) / (0.002 * 110.8);
  near(P.latitudeGradient(25), numeric, 0.01);
  near(P.freeAirCorrection(1), 0.3086, 1e-9);
  near(P.bouguerCorrection(2.67, 1), 0.112, 0.0005);
  near(P.freeAirCorrection(1) - P.bouguerCorrection(2.0, 1), 0.225, 0.001);
});

test("漂移修正：簡報迴圈一的例子", () => {
  const times = [0, 5, 10, 15, 20, 25, 30];
  const readings = [140.1, 140.2, 140.3, 140.5, 140.25, 140.35, 140.15];
  const result = P.driftCorrect(times, readings);
  near(result.rate, 0.05 / 30, 1e-12);
  near(result.corrected[0], 140.1, 1e-9);
  near(result.corrected[6], 140.1, 1e-9);
  near(result.corrected[1], 140.2 - 5 * (0.05 / 30), 1e-9);
  assert.throws(() => P.driftCorrect([0], [1]));
  assert.throws(() => P.driftCorrect([5, 5], [1, 2]));
  assert.throws(() => P.driftCorrect([0, 5, 10], [1, 2]));
  assert.throws(() => P.driftCorrect([10, 5, 0], [1, 2, 3]));
});

test("誤差統計：χ、RMS、同號最長連續、相關係數", () => {
  near(P.rms([3, -4]), Math.sqrt(12.5), 1e-12);
  near(P.chi([0.01, -0.01, 0.01], 0.01), 1, 1e-12);
  near(P.chi([3, -4], 1), Math.sqrt(12.5), 1e-12); // 大小不同的殘差：只有 RMS 會得到這個值
  near(P.chi([3, -4], 2), Math.sqrt(12.5) / 2, 1e-12);
  assert.throws(() => P.chi([1], 0));
  assert.equal(P.longestRun([1, 2, -1, -2, -3, 0, -1, 4]), 3);
  assert.equal(P.longestRun([]), 0);
  near(P.correlation([1, 2, 3], [2, 4, 6]), 1, 1e-12);
  near(P.correlation([1, 2, 3], [3, 2, 1]), -1, 1e-12);
  assert.equal(P.correlation([1, 1, 1], [1, 2, 3]), 0);
  assert.throws(() => P.correlation([1], [1]));
});

test("低通濾波：常數不變，長波留下、短波濾掉", () => {
  const xs = P.linspace(0, 100, 201);
  P.gaussianLowPass(xs, xs.map(() => 7), 10).forEach((v) => near(v, 7, 1e-9));
  const centred = (wavelength) => {
    const ys = xs.map((x) => Math.cos((2 * Math.PI * (x - 50)) / wavelength));
    return P.gaussianLowPass(xs, ys, 10)[100];
  };
  near(centred(10), 0.5, 0.02); // 截止波長剩一半
  assert.ok(centred(40) > 0.95);
  assert.ok(centred(4) < 0.05);
});

test("亂數：同一個種子得到同一串數字，平均接近 0", () => {
  const a = P.randomSource(42);
  const b = P.randomSource(42);
  const first = [a.normal(), a.normal(), a.uniform()];
  assert.deepEqual(first, [b.normal(), b.normal(), b.uniform()]);
  const sample = Array.from({ length: 4000 }, () => a.normal());
  near(P.mean(sample), 0, 0.06);
  near(P.rms(sample), 1, 0.06);
});
