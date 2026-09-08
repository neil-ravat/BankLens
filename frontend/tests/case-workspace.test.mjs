import assert from "node:assert/strict";
import test from "node:test";
import { feedbackBySignal } from "../src/lib/case-workspace.mjs";

test("indexes feedback by signal", () => {
  const result = feedbackBySignal([
    { signal_id: "signal-1", corrected_subcategory: "salary" },
    { signal_id: "signal-2", corrected_subcategory: "emi" },
  ]);

  assert.equal(result.get("signal-1").corrected_subcategory, "salary");
  assert.equal(result.get("signal-2").corrected_subcategory, "emi");
});

test("keeps the newest correction when history contains multiple entries", () => {
  const result = feedbackBySignal([
    { signal_id: "signal-1", corrected_subcategory: "salary" },
    { signal_id: "signal-1", corrected_subcategory: "transfer" },
  ]);

  assert.equal(result.get("signal-1").corrected_subcategory, "salary");
});
