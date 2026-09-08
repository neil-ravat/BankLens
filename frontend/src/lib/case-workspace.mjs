export function feedbackBySignal(feedback) {
  return feedback.reduce((latest, item) => {
    if (!latest.has(item.signal_id)) latest.set(item.signal_id, item);
    return latest;
  }, new Map());
}
