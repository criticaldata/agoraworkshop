/** Offline, payload-free reconciliation of a single non-overlapping serial batch.
 * A logged start without a terminal is an interruption, not a completed response.
 * The caller supplies independently frozen request order and a batch identifier.
 */
export type AttemptEvent = {
  runId: string;
  id: string;
  index: number;
  event: "start" | "terminal";
  failed?: boolean;
};

export function reconcileAttempts(
  runId: string,
  planned: readonly string[],
  events: readonly AttemptEvent[],
) {
  if (!runId || planned.some(id => !id) || new Set(planned).size !== planned.length) {
    throw new Error("Invalid run or request plan");
  }
  let succeeded = 0;
  let failed = 0;
  for (const [offset, item] of events.entries()) {
    const index = Math.floor(offset / 2);
    const kind = offset % 2 === 0 ? "start" : "terminal";
    if (index >= planned.length || item.runId !== runId || item.index !== index ||
        item.id !== planned[index] || item.event !== kind ||
        (kind === "start" ? item.failed !== undefined : typeof item.failed !== "boolean")) {
      throw new Error(`Invalid attempt chain at event ${offset}`);
    }
    if (kind === "terminal") {
      if (item.failed) failed++;
      else succeeded++;
    }
  }
  const interrupted = events.length % 2;
  const attempted = succeeded + failed + interrupted;
  return {
    planned: planned.length, attempted, succeeded, failed, interrupted,
    unstarted: planned.length - attempted,
    allTerminal: succeeded + failed === planned.length,
  };
}
