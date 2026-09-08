import assert from "node:assert/strict";
import test from "node:test";
import { formatShare, hasFlaggedAccounts, selectGraph, signalLabel } from "../src/lib/benchmark-workspace.mjs";

const graphs = [{ file: "GN.gpickle", flagged_accounts: [] }, { file: "GT.gpickle", flagged_accounts: [{ node: "x" }] }];

test("selects the requested graph and falls back to the first graph", () => {
  assert.equal(selectGraph(graphs, "GT.gpickle").file, "GT.gpickle");
  assert.equal(selectGraph(graphs, "missing.gpickle").file, "GN.gpickle");
});

test("formats benchmark labels and empty states", () => {
  assert.equal(signalLabel("high_fan_in"), "High fan-in");
  assert.equal(formatShare(0.1234), "12.34%");
  assert.equal(hasFlaggedAccounts(graphs[0]), false);
  assert.equal(hasFlaggedAccounts(graphs[1]), true);
});
