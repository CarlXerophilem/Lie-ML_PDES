const assert = require("node:assert/strict");
const M = require("./math.js");
const close = (a, b, tol = 1e-12) => assert.ok(Math.abs(a - b) <= tol, `${a} != ${b}`);

for (const tuple of [[2.5, 6, 2], [1.5, 2, 1], [3.5, 10, .25], [3.5, 10, 4]]) {
  const a = M.anchor(...tuple);
  const critical = M.fields(a, 1, 1);
  close(critical.D, 0);
  close(critical.N, 0);
  close(2 * a.NH - 3 * a.Nr, a.det);
  assert.ok(a.det < 0);
  for (const b of a.branches) {
    close(3 * b.slope ** 2 + (2 - a.NH) * b.slope - a.Nr, 0, 2e-12);
    const curve = M.continueLocal(a, b);
    assert.equal(curve.stops.length, 0);
    assert.equal(curve.points.length, 121);
    assert.deepEqual(curve.points[60], { r: 1, H: 1, Z: 0, Fr: 1 });
    assert.ok(Math.sign(curve.inner[1].Fr - 1) === Math.sign(b.eigen));
    assert.ok(Math.sign(curve.outer[1].Fr - 1) === -Math.sign(b.eigen));
    for (const pt of curve.points) {
      const f = M.fields(a, pt.r, pt.H);
      assert.ok(pt.H > 0 && Object.values(pt).every(Number.isFinite));
      close(pt.r * pt.H * f.V, 1);
      close(pt.r * f.W, 1);
      close(pt.r * f.q + a.gamma * pt.r ** 2 / 2, a.c3);
    }
  }
}
assert.equal(M.anchor(2.5, 6, 0).branches.length, 0);
assert.equal(M.anchor(2.5, 6, -2).branches.length, 0);
const guard = M.anchor(1.5, 2, .25);
const stopped = M.continueLocal(guard, guard.branches[1]);
assert.ok(stopped.stops.some((s) => /inner: Sonic guard/.test(s)));
assert.ok(stopped.inner.at(-1).r > .97);

for (const m of [1, 2, 3.5]) {
  for (const alpha of [-1.5, 0, 1.5]) {
    for (const x of [-.4, 0, .4]) {
      const pt = M.drift(m, alpha, 2, x);
      const base = M.drift(m, alpha, 0, x);
      close(pt.H * pt.U, 1);
      close(pt.H + pt.Z + pt.U ** 2 / 2, 1.5);
      close(pt.Q + alpha * x, 1);
      close(pt.surface - pt.B, pt.H);
      close(pt.B - base.B, 2 * alpha);
    }
  }
}
assert.equal(M.drift(2, 1, 1, 1), null);
assert.equal(M.drift(2, -1.5, 1, -1), null);
assert.deepEqual(M.symmetry(1), [4, 4, 5]);
assert.deepEqual(M.symmetry(2), [4, 4, 4]);
assert.deepEqual(M.symmetry(3), [5, 5, 5]);
assert.deepEqual(M.symmetry(3.01), [4, 4, 4]);
assert.deepEqual(M.symmetry(4), [4, 4, 4]);
console.log("PASS: annular saddle and guard, exact bed-drift integrals, symmetry strata.");
