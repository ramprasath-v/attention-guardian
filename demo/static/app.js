const $ = (selector) => document.querySelector(selector);

const elements = {
  experiment: $("#experiment-screen"), results: $("#results-screen"), reset: $("#reset"),
  runBoth: $("#run-both"), runNote: $("#run-note"), baseline: $("#baseline-panel"),
  guardian: $("#guardian-panel"), liveSummary: $("#live-summary"),
  probeSummary: $("#probe-summary"),
  viewResults: $("#view-results"), back: $("#back-to-experiment"),
};
let running = false;
let completedSides = 0;
let liveResults = {baseline: null, guardian: null};

function resultParts(panel) {
  return {
    activity: panel.querySelector(".activity"),
    status: panel.querySelector(".status-line"),
    decision: panel.querySelector(".decision"),
    mark: panel.querySelector(".decision-mark"),
    reason: panel.querySelector(".reason"),
    outcome: panel.querySelector(".outcome"),
  };
}

function setWaiting(panel) {
  const parts = resultParts(panel);
  panel.className = "result-side waiting";
  parts.activity.hidden = true;
  parts.status.textContent = "READY";
  parts.decision.textContent = "—";
  parts.mark.textContent = "";
  parts.reason.textContent = "The actual returned model reason will appear here.";
  parts.outcome.hidden = true;
  parts.outcome.textContent = "";
}

function setEvaluating(panel) {
  const parts = resultParts(panel);
  panel.className = "result-side evaluating";
  parts.activity.hidden = false;
  parts.mark.textContent = "";
  parts.outcome.hidden = true;
}

function setResult(panel, data) {
  const parts = resultParts(panel);
  panel.className = `result-side ${data.correct ? "correct" : "incorrect"}`;
  parts.activity.hidden = true;
  parts.status.textContent = `${Number(data.seconds).toFixed(2)} SECONDS`;
  parts.decision.textContent = data.decision;
  parts.mark.textContent = data.correct ? "✓" : "×";
  parts.reason.textContent = data.reason || "The model returned no reason.";
  parts.outcome.hidden = false;
  if (data.correct) parts.outcome.textContent = "✓ CORRECT";
  else if (data.expected === "IGNORE" && data.decision === "ATTENTION") parts.outcome.textContent = "× UNNECESSARY ALERT";
  else parts.outcome.textContent = "× INCORRECT";
}

function setError(panel, message) {
  const parts = resultParts(panel);
  panel.className = "result-side error";
  parts.activity.hidden = true;
  parts.status.textContent = "CALL FAILED";
  parts.decision.textContent = "ERROR";
  parts.mark.textContent = "×";
  parts.reason.textContent = message;
  parts.outcome.hidden = false;
  parts.outcome.textContent = "OTHER SIDE CONTINUES INDEPENDENTLY";
}

function summarizeLiveProbe() {
  const baseline = liveResults.baseline;
  const guardian = liveResults.guardian;
  if (!baseline || !guardian) {
    return "The live probe did not complete on both paths. The measured benchmarks are the evaluation.";
  }
  if (baseline.correct && guardian.correct) {
    return "Both got this example right. One live example is not the evaluation.";
  }
  if (!baseline.correct && guardian.correct) {
    return "History only alerted. Attention Guardian reconciled the completed task.";
  }
  if (baseline.correct && !guardian.correct) {
    return "History only got this example right. Attention Guardian did not.";
  }
  return "Both missed this live example. One live example is not the evaluation.";
}

function sideFinished() {
  completedSides += 1;
  if (completedSides !== 2) return;
  running = false;
  elements.runBoth.disabled = false;
  elements.runBoth.textContent = "RUN COMPARISON AGAIN ↗";
  elements.runNote.textContent = "Both live paths finished. Results are shown exactly as returned.";
  elements.probeSummary.textContent = summarizeLiveProbe();
  elements.liveSummary.hidden = false;
  elements.viewResults.disabled = false;
}

async function runSide(name, panel) {
  try {
    const response = await fetch(`/api/c08/${name}`, {method: "POST"});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
    liveResults[name] = {decision: data.decision, correct: data.correct};
    setResult(panel, data);
  } catch (error) {
    liveResults[name] = null;
    setError(panel, error.message || String(error));
  } finally {
    sideFinished();
  }
}

function showScreen(name) {
  const showResults = name === "results";
  elements.experiment.hidden = showResults;
  elements.results.hidden = !showResults;
  elements.reset.hidden = showResults;
  window.scrollTo({top: 0, behavior: "instant"});
}

function resetExperiment() {
  if (running) return;
  completedSides = 0;
  liveResults = {baseline: null, guardian: null};
  setWaiting(elements.baseline);
  setWaiting(elements.guardian);
  elements.liveSummary.hidden = true;
  elements.viewResults.disabled = true;
  elements.runBoth.disabled = false;
  elements.runBoth.innerHTML = "RUN COMPARISON <span aria-hidden=\"true\">↗</span>";
  elements.runNote.textContent = "Two fresh model conversations.";
  showScreen("experiment");
}

function runComparison() {
  if (running) return;
  running = true;
  completedSides = 0;
  liveResults = {baseline: null, guardian: null};
  elements.runBoth.disabled = true;
  elements.viewResults.disabled = true;
  elements.liveSummary.hidden = true;
  elements.runNote.textContent = "Both paths are running independently…";
  setEvaluating(elements.baseline);
  setEvaluating(elements.guardian);

  // Start both requests before awaiting either one. ThreadingHTTPServer gives
  // each path an independent request and a fresh Gemini conversation.
  void runSide("baseline", elements.baseline);
  void runSide("guardian", elements.guardian);
}

elements.runBoth.addEventListener("click", runComparison);
elements.reset.addEventListener("click", resetExperiment);
elements.viewResults.addEventListener("click", () => showScreen("results"));
elements.back.addEventListener("click", () => showScreen("experiment"));
resetExperiment();
