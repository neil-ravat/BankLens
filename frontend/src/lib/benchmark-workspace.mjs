const signalLabels = {
  high_fan_in: "High fan-in",
  high_fan_out: "High fan-out",
  high_weighted_activity: "High weighted activity",
  high_average_transfer: "High average transfer",
  money_frequency_mismatch: "Money/frequency mismatch",
};

export function selectGraph(graphs, file) {
  return graphs.find((graph) => graph.file === file) || graphs[0] || null;
}

export function signalLabel(code) {
  return signalLabels[code] || code.replaceAll("_", " ");
}

export function formatShare(value) {
  return `${(value * 100).toFixed(2)}%`;
}

export function hasFlaggedAccounts(graph) {
  return Boolean(graph?.flagged_accounts?.length);
}
