// Unit tests for the browser game's pure helpers. Run: node --test tests/js
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const drop = require("../../src/koa/static/chord_drop.js");
const W = { perfect: 0.08, good: 0.18 };

test("judge uses the same windows as the server", () => {
  assert.equal(drop.judge(0.05, W), "perfect");
  assert.equal(drop.judge(-0.12, W), "good");
  assert.equal(drop.judge(0.2, W), "miss");
});

test("nearestNote respects lanes and resolved notes", () => {
  const notes = [{ t: 1.0, dir: "D" }, { t: 1.25, dir: "U" }, { t: 1.5, dir: "D" }];
  const resolved = [false, false, false];
  assert.equal(drop.nearestNote(notes, resolved, 1.15, null, W), 1);
  assert.equal(drop.nearestNote(notes, resolved, 1.15, "D", W), 0);
  resolved[0] = true;
  assert.equal(drop.nearestNote(notes, resolved, 1.05, "D", W), -1);
  assert.equal(drop.nearestNote(notes, resolved, 3.0, null, W), -1);
});

test("onset detector fires on attacks, once per strum, not on steady ringing", () => {
  const det = new drop.OnsetDetector();
  const fired = [];
  let t = 0;
  const feed = (level, n) => { for (let i = 0; i < n; i++, t += 0.006) if (det.push(level, t)) fired.push(t); };
  feed(0.002, 30);            // room noise
  feed(0.3, 1); feed(0.25, 30);  // strum + ring (decays slowly)
  feed(0.6, 1); feed(0.4, 30);   // next strum while the first still rings
  feed(0.4, 60);              // steady sound: no new onsets
  assert.equal(fired.length, 2);
});

test("onset detector ignores quiet noise below the floor", () => {
  const det = new drop.OnsetDetector();
  let n = 0;
  for (let i = 0; i < 500; i++) n += det.push(0.004 * (1 + Math.sin(i)), i * 0.006) ? 1 : 0;
  assert.equal(n, 0);
});

test("medianOffset measures consistent lateness and needs 3+ taps", () => {
  const notes = [1, 2, 3, 4, 5];
  assert.ok(Math.abs(drop.medianOffset(notes, [1.05, 2.04, 3.06, 4.05, 9], 0.3) - 0.05) < 1e-9);
  assert.equal(drop.medianOffset(notes, [1.05, 2.04], 0.3), null);
});
