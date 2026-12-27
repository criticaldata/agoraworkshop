import { expect, it } from "vitest";
import { reconcileAttempts, type AttemptEvent } from "../src/analysis/reconcileAttempts.js";

const order = ["alpha", "beta", "gamma"];
const start: AttemptEvent = { runId: "toy", id: "alpha", event: "start", index: 0 };
const end: AttemptEvent = { ...start, event: "terminal", failed: false };
const events: AttemptEvent[] = order.flatMap((id, index) => [
  { ...start, id, index }, { ...end, id, index, failed: index === 1 },
]);

it("distinguishes terminal coverage from success", () => {
  expect(reconcileAttempts("toy", order, events)).toEqual({
    planned: 3, attempted: 3, succeeded: 2, failed: 1, interrupted: 0, unstarted: 0, allTerminal: true,
  });
});
it("partitions every prefix, including before first dispatch", () => {
  for (let i = 0; i <= events.length; i++) {
    const x = reconcileAttempts("toy", order, events.slice(0, i));
    expect(x.attempted + x.unstarted).toBe(order.length);
    expect(x.succeeded + x.failed).toBe(Math.floor(i / 2));
    expect(x.interrupted).toBe(i % 2);
    expect(x.allTerminal).toBe(i === events.length);
  }
});
it("rejects duplicate and blank request identifiers", () => {
  for (const invalid of [["x", "x"], [""]]) {
    expect(() => reconcileAttempts("toy", invalid, [])).toThrow();
  }
});
it("rejects orphan, duplicate, reordered, mixed and ambiguous rows", () => {
  const bad: AttemptEvent[][] = [
    [end], [start, start], [start, { ...end, index: 1 }], [start, { ...end, id: "beta" }],
    [start, { ...end, runId: "other" }], [start, { ...end, failed: undefined }],
    [{ ...start, failed: false }], [...events, start],
  ];
  for (const rows of bad) expect(() => reconcileAttempts("toy", order, rows)).toThrow();
});
