const { test } = require("node:test");
const assert = require("node:assert/strict");
const W = require("./workflow.js");
const M = require("./math.js");

const truth = [2.35, 5.3, 2.25];
const csv = W.synthetic(truth, 0);

test("frozen LNN uses the exact anchor and an analytic radial derivative", () => {
  const at = W.predict(truth, [1, 1.3 - 1e-5, 1.3, 1.3 + 1e-5]);
  assert.equal(at[0].H, 1);
  assert.equal(at[0].Z, 0);
  assert.equal(at[0].Hp, M.anchor(...truth).branches[0].slope);
  assert.ok(Math.abs(at[2].Hp - (at[3].H - at[1].H) / 2e-5) < 1e-8);
  const f = W.forward(truth);
  assert.equal(f.lnn.length, 231);
  assert.equal(f.reference.length, 231);
  assert.ok(f.coarseCheck.H > 0 && f.coarseCheck.H < 2e-6);
  assert.ok(f.mismatch.H > 0.001 && f.maxDivided > 0);
});

test("noiseless gauges recover the in-family fixture and pass independent held-out scores", () => {
  const result = W.backward(csv, 0);
  assert.equal(result.status, "supported");
  assert.equal(result.train.length, 20);
  assert.equal(result.held.length, 5);
  assert.ok(Number.isFinite(result.lnn.cost));
  assert.ok(result.refined.cost < result.lnn.cost);
  for (let i = 0; i < truth.length; i++) assert.ok(Math.abs(result.refined.nu[i] - truth[i]) < 1e-4);
  assert.ok(result.heldScore.H < 1e-7 && result.heldScore.Z < 1e-7);
  assert.ok(result.equation.detJ < 0 && result.equation.branch === "H_plus");
});

test("noisy data flag weak identification rather than a unique PDE", () => {
  const result = W.backward(W.synthetic(truth, 1), 1);
  assert.equal(result.status, "weak");
  assert.ok(result.heldScore.H <= result.tolerance && result.heldScore.Z <= result.tolerance);
  assert.ok(result.sensitivity.smallest * .25 < result.sigma);
});

test("incompatible observations are rejected without an equation", () => {
  const foreign = csv.split("\n").map((row, i) => i ? row.split(",")[0] + ",2.2,1.3" : row).join("\n");
  const result = W.backward(foreign, 0);
  assert.equal(result.status, "rejected");
  assert.equal(result.equation, null);
  assert.ok(result.heldScore.Z > result.tolerance);
});

test("input and continuation guards fail closed", () => {
  const duplicate = csv.split("\n");
  duplicate[2] = duplicate[1];
  assert.throws(() => W.parseCSV(duplicate.join("\n")), /distinct gauge radii/);
  assert.throws(() => W.parseCSV(csv.replace("r,H,Z", "x,H,Z")), /header/);
  assert.throws(() => W.parseCSV(csv.replace("0.850000000000,", "0.20,")), /0.85/);
  assert.throws(() => W.forward([2.5, 6, 0]), /Use m/);
  assert.throws(() => W.predict(truth, [2.01]), /Radius/);
  assert.throws(() => W.forward([3.5, 2, 1]), /continuation stopped/);
});

test("unknown-flux 6-column evidence ledger blocks parent export on quotient-only or equivalence classes", () => {
  const ok = W.evaluateEvidenceLedger("transverse_parent_verified");
  assert.equal(ok.canExportParentPde, true);
  assert.equal(Object.keys(ok.columns).length, 6);
  for (const blocked of ["radial_quotient_only", "chi_equivalence_class", "field_observable_only"]) {
    const res = W.evaluateEvidenceLedger(blocked);
    assert.equal(res.canExportParentPde, false);
    assert.match(res.gateReason, /disabled/i);
  }
});
