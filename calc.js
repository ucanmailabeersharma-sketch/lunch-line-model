// The fluid rule from model.py, for the calculator in index.html.
// Same equations as deadline(), window(), fluid_served() and lines_needed().
// Units: minutes, except secondsPerStudent.
(function (root) {
  const SEAT_TARGET = 20;
  const TO_TABLE = 0.5;
  const BUSSING = 13 / 60;

  function fluid(input) {
    const n = Math.round(input.students * input.buying);
    const service = input.secondsPerStudent / 60;
    const deadline = input.period - SEAT_TARGET - TO_TABLE - BUSSING;
    const window = deadline - input.walkMin;
    if (window <= 0 || n <= 0 || service <= 0 || input.lines < 1) {
      return { inLine: n, deadline, window, share: n <= 0 ? 1 : 0, linesNeeded: null };
    }
    const a = input.walkMin;
    const b = input.walkMax;
    const t = deadline;
    const arrived = t >= b ? n : n * (t - a) / (b - a);
    const busy = input.lines * (t - a) / service;
    const served = Math.min(arrived, busy);
    const linesNeeded = Math.max(1, Math.ceil(0.9 * n * service / window - 1e-9));
    return { inLine: n, deadline, window, share: served / n, linesNeeded };
  }

  const api = { fluid };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.LunchLine = api;
})(this);
