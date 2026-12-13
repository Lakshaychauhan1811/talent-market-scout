(() => {
  "use strict";

  const POLL_MS = 450;

  // Map the latest finished node to the step currently running.
  const NODE_TO_RUNNING_STEP = {
    ask: 0,      // ask finished -> assess ("Understanding the request") is running
    assess: 1,   // assess finished -> plan ("Planning") is running
    plan: 2,     // plan finished -> fetch ("Fetching job ads") is running
    approve: 2,  // approve finished -> fetch ("Fetching job ads") is running
    fetch: 3,    // fetch finished -> analyse ("Analysing") is running
    analyse: 3,  // analyse batch finished -> analyse/check ("Analysing") is running
    check: 4,    // check finished -> write ("Writing the brief") is running
    write: 5     // write finished -> all steps complete
  };

  const els = {
    form: document.getElementById("run-form"),
    requestInput: document.getElementById("request-input"),
    userInput: document.getElementById("user-input"),
    currencyInput: document.getElementById("currency-input"),
    reviewPlanInput: document.getElementById("review-plan-input"),
    startBtn: document.getElementById("start-btn"),
    resetBtn: document.getElementById("reset-btn"),
    errorBox: document.getElementById("error-box"),

    progressCard: document.getElementById("progress-card"),
    progressItems: Array.from(document.querySelectorAll("#progress-list li")),

    questionsCard: document.getElementById("questions-card"),
    questionsList: document.getElementById("questions-list"),
    questionsForm: document.getElementById("questions-form"),
    answerInput: document.getElementById("answer-input"),
    answerBtn: document.getElementById("answer-btn"),

    planCard: document.getElementById("plan-card"),
    planForm: document.getElementById("plan-form"),
    planTitles: document.getElementById("plan-titles"),
    planLocation: document.getElementById("plan-location"),
    planDays: document.getElementById("plan-days"),
    planBtn: document.getElementById("plan-btn"),

    resultSection: document.getElementById("result-section"),
    briefTitle: document.getElementById("brief-title"),
    outlookBadge: document.getElementById("outlook-badge"),
    outlookReason: document.getElementById("outlook-reason"),
    briefSummary: document.getElementById("brief-summary"),
    metricPostings: document.getElementById("metric-postings"),
    metricMedian: document.getElementById("metric-median"),
    metricRange: document.getElementById("metric-range"),
    metricDisclosure: document.getElementById("metric-disclosure"),
    insightsList: document.getElementById("insights-list"),
    recommendationsList: document.getElementById("recommendations-list"),
    runNotesBody: document.getElementById("run-notes-body"),
    downloadJsonBtn: document.getElementById("download-json-btn"),
    downloadMdBtn: document.getElementById("download-md-btn")
  };

  let currentRunId = null;
  let pollTimer = null;
  let lastQuestionsSignature = "";
  let originalPlan = null;
  let latestBrief = null;
  let latestMarkdown = "";

  function show(el) {
    el.classList.remove("hidden");
  }

  function hide(el) {
    el.classList.add("hidden");
  }

  function showError(message) {
    els.errorBox.textContent = message;
    show(els.errorBox);
  }

  function clearError() {
    els.errorBox.textContent = "";
    hide(els.errorBox);
  }

  function stopPolling() {
    if (pollTimer !== null) {
      clearTimeout(pollTimer);
      pollTimer = null;
    }
  }

  function schedulePoll(runId) {
    stopPolling();
    pollTimer = setTimeout(() => pollRun(runId), POLL_MS);
  }

  function setProgressStep(activeStep, pauseLabel) {
    els.progressItems.forEach((item, index) => {
      const stateEl = item.querySelector(".step-state");
      item.classList.remove("is-active", "is-done");
      if (index < activeStep) {
        item.classList.add("is-done");
        stateEl.textContent = "Done";
      } else if (index === activeStep) {
        item.classList.add("is-active");
        stateEl.textContent = pauseLabel || "Running";
      } else {
        stateEl.textContent = "";
      }
    });
  }

  function activeStepForNode(node) {
    if (!node || !(node in NODE_TO_RUNNING_STEP)) {
      return 0;
    }
    return NODE_TO_RUNNING_STEP[node];
  }

  function formatMoney(amount, currency) {
    if (amount === null || amount === undefined || Number.isNaN(Number(amount))) {
      return null;
    }
    const formatted = Number(amount).toLocaleString("en-US");
    return currency ? `${currency} ${formatted}` : formatted;
  }

  function addRecommendationRow(label, value) {
    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.textContent = value;
    els.recommendationsList.appendChild(dt);
    els.recommendationsList.appendChild(dd);
  }

  function addNotesGroup(title, items) {
    if (!items || items.length === 0) {
      return;
    }
    const group = document.createElement("div");
    group.className = "notes-group";

    const heading = document.createElement("h4");
    heading.textContent = title;
    group.appendChild(heading);

    const list = document.createElement("ul");
    items.forEach((text) => {
      const li = document.createElement("li");
      li.textContent = text;
      list.appendChild(li);
    });
    group.appendChild(list);
    els.runNotesBody.appendChild(group);
  }

  function confidenceClass(level) {
    const normalized = String(level || "").toLowerCase();
    if (normalized === "high") return "tag tag-high";
    if (normalized === "medium") return "tag tag-medium";
    return "tag tag-low";
  }

  function renderQuestions(questions) {
    const signature = JSON.stringify(questions);
    const items = Array.isArray(questions) ? questions : [];
    const nodes = items.map((q) => {
      const li = document.createElement("li");
      li.textContent = String(q);
      return li;
    });
    els.questionsList.replaceChildren(...nodes);

    if (signature !== lastQuestionsSignature) {
      els.answerInput.value = "";
      lastQuestionsSignature = signature;
    }
    els.answerBtn.disabled = false;
    hide(els.planCard);
    show(els.questionsCard);
    els.answerInput.focus();
  }

  function renderPlan(plan) {
    const titles = Array.isArray(plan.titles) ? plan.titles.join(", ") : "";
    const location = plan.location || "";
    const days = Number(plan.max_days_old || 30);

    originalPlan = {
      titles: titles,
      location: location,
      max_days_old: days
    };

    els.planTitles.value = titles;
    els.planLocation.value = location;
    els.planDays.value = String(days);
    els.planBtn.disabled = false;

    hide(els.questionsCard);
    show(els.planCard);
    els.planTitles.focus();
  }

  function renderResult(brief, markdown) {
    latestBrief = brief;
    latestMarkdown = markdown || "";

    const recs = brief.recommendations || {};
    const outlook = brief.hiring_outlook || {};
    const salary = brief.salary || {};
    const notes = brief.run_notes || {};
    const checks = brief.checks || {};
    const currency = brief.currency || recs.currency || "";

    els.briefTitle.textContent = recs.job_title || brief.job_title || "Market brief";
    const outlookLabel = outlook.label || brief.outlook || "Competitive";
    els.outlookBadge.textContent = outlookLabel;
    els.outlookBadge.className =
      outlookLabel === "Hard to fill" ? "tag tag-high" :
        outlookLabel === "Competitive" ? "tag tag-medium" : "tag tag-low";
    els.outlookReason.textContent = outlook.reason || brief.outlook_reason || "";
    els.briefSummary.textContent = brief.summary || "";

    const relevantCount = notes.relevant_postings;
    els.metricPostings.textContent =
      relevantCount === null || relevantCount === undefined ? "Not enough data" : String(relevantCount);

    const medianText = formatMoney(salary.median, currency);
    els.metricMedian.textContent = medianText || "Not enough data";

    const p25Text = formatMoney(salary.p25, currency);
    const p75Text = formatMoney(salary.p75, currency);
    els.metricRange.textContent =
      p25Text && p75Text ? `${p25Text} – ${p75Text}` : "Not enough data";

    if (salary.disclosure_pct === null || salary.disclosure_pct === undefined) {
      els.metricDisclosure.textContent = "Not enough data";
    } else {
      const nStated = salary.n === null || salary.n === undefined ? 0 : salary.n;
      els.metricDisclosure.textContent = `${salary.disclosure_pct}% (${nStated} stated)`;
    }

    const insightCards = (brief.insights || []).map((item) => {
      const card = document.createElement("div");
      card.className = "insight-card";

      const meta = document.createElement("div");
      meta.className = "insight-meta";

      const tag = document.createElement("span");
      tag.className = confidenceClass(item.confidence);
      tag.textContent = item.confidence || "Low";
      meta.appendChild(tag);

      const count = document.createElement("span");
      count.className = "insight-count";
      count.textContent = `${item.postings ?? 0} postings`;
      meta.appendChild(count);

      if (item.dimension) {
        const dim = document.createElement("span");
        dim.className = "insight-dimension";
        dim.textContent = item.dimension;
        meta.appendChild(dim);
      }

      const finding = document.createElement("p");
      finding.className = "insight-finding";
      finding.textContent = item.finding || "";

      card.appendChild(meta);
      card.appendChild(finding);

      if (item.justification) {
        const justification = document.createElement("p");
        justification.className = "insight-justification";
        justification.textContent = item.justification;
        card.appendChild(justification);
      }

      return card;
    });
    els.insightsList.replaceChildren(...insightCards);

    els.recommendationsList.replaceChildren();
    addRecommendationRow("Job title", recs.job_title || brief.job_title || "Not enough data");
    addRecommendationRow("Salary band", recs.salary_band || "Not enough data");
    const topSkills = Array.isArray(recs.top_skills) && recs.top_skills.length
      ? recs.top_skills
      : (Array.isArray(brief.top_skills) ? brief.top_skills : []);
    addRecommendationRow("Top skills", topSkills.length ? topSkills.join(", ") : "Not enough data");
    if (recs.hiring_company) {
      addRecommendationRow("Hiring company", `${recs.hiring_company} (figures describe the open market)`);
    }

    els.runNotesBody.replaceChildren();
    const qaItems = (notes.questions_and_answers || []).map((turn) => {
      const qText = (turn.questions || []).join(" ");
      return `Asked: ${qText} Answer: ${turn.reply || ""}`;
    });
    addNotesGroup("Clarifications", qaItems);

    const searchItems = (notes.searches || []).map((s) => {
      const where = s.where || "whole country";
      return `Searched '${s.what}' in '${where}', last ${s.max_days_old} days`;
    });
    addNotesGroup("Searches", searchItems);

    addNotesGroup("Sample and checks", [
      `Fetched ${notes.postings_fetched ?? 0} postings, ${notes.relevant_postings ?? 0} relevant`,
      `Unsupported skills removed: ${checks.unsupported_skills_dropped ?? 0}. Failed batches: ${checks.failed_batches ?? 0}`
    ]);

    const rules = notes.confidence_rules || {};
    const ruleItems = Object.entries(rules).map(([key, val]) => `${key}: ${val}`);
    addNotesGroup("How confidence is set", ruleItems);
    addNotesGroup("Assumptions", notes.assumptions || []);

    hide(els.questionsCard);
    hide(els.planCard);
    show(els.resultSection);
  }

  function downloadFile(filename, content, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function resetToNewRequest() {
    stopPolling();
    currentRunId = null;
    lastQuestionsSignature = "";
    originalPlan = null;
    latestBrief = null;
    latestMarkdown = "";

    clearError();
    hide(els.progressCard);
    hide(els.questionsCard);
    hide(els.planCard);
    hide(els.resultSection);
    hide(els.resetBtn);

    els.startBtn.disabled = false;
    els.answerBtn.disabled = false;
    els.planBtn.disabled = false;
    els.requestInput.value = "";
    els.requestInput.focus();
  }

  async function pollRun(runId) {
    if (runId !== currentRunId) {
      return;
    }

    try {
      const res = await fetch(`/api/runs/${encodeURIComponent(runId)}`);
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Request failed (${res.status})`);
      }
      const data = await res.json();
      if (runId !== currentRunId) {
        return;
      }

      if (data.status === "running") {
        setProgressStep(activeStepForNode(data.node));
        hide(els.questionsCard);
        hide(els.planCard);
        hide(els.resetBtn);
        schedulePoll(runId);
        return;
      }

      if (data.status === "questions") {
        stopPolling();
        setProgressStep(0, "Waiting for answer");
        renderQuestions(data.questions || []);
        show(els.resetBtn);
        return;
      }

      if (data.status === "plan") {
        stopPolling();
        setProgressStep(1, "Waiting for approval");
        renderPlan(data.plan || {});
        show(els.resetBtn);
        return;
      }

      if (data.status === "done") {
        stopPolling();
        setProgressStep(5);
        renderResult(data.brief || {}, data.markdown || "");
        els.startBtn.disabled = false;
        show(els.resetBtn);
        return;
      }

      if (data.status === "error") {
        stopPolling();
        hide(els.questionsCard);
        hide(els.planCard);
        showError(`The run failed (${data.error || "UnknownError"}). Check keys and rate limits, then retry.`);
        els.startBtn.disabled = false;
        show(els.resetBtn);
      }
    } catch (err) {
      stopPolling();
      showError(err.message || "Could not reach the server.");
      els.startBtn.disabled = false;
      show(els.resetBtn);
    }
  }

  els.form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearError();

    const requestText = els.requestInput.value.trim();
    if (!requestText) {
      showError("Please enter a hiring request.");
      els.requestInput.focus();
      return;
    }
    if (requestText.length > 500) {
      showError("Hiring request must be 500 characters or fewer.");
      els.requestInput.focus();
      return;
    }

    stopPolling();
    els.startBtn.disabled = true;
    lastQuestionsSignature = "";
    originalPlan = null;
    latestBrief = null;
    latestMarkdown = "";
    hide(els.questionsCard);
    hide(els.planCard);
    hide(els.resultSection);

    try {
      const res = await fetch("/api/runs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          request: requestText,
          user: els.userInput.value.trim() || "default",
          review_plan: els.reviewPlanInput.checked,
          currency: els.currencyInput.value.trim().toUpperCase()
        })
      });

      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || `Could not start run (${res.status})`);
      }

      currentRunId = data.id;
      setProgressStep(0);
      show(els.progressCard);
      hide(els.resetBtn); // a running search cannot be cancelled
      schedulePoll(currentRunId);
    } catch (err) {
      showError(err.message || "Could not start the run.");
      els.startBtn.disabled = false;
    }
  });

  els.questionsForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!currentRunId) return;

    clearError();
    els.answerBtn.disabled = true;
    const answer = els.answerInput.value.trim() || "no preference";

    try {
      const res = await fetch(`/api/runs/${encodeURIComponent(currentRunId)}/resume`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answer })
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || `Could not send answer (${res.status})`);
      }

      hide(els.questionsCard);
      setProgressStep(0);
      schedulePoll(currentRunId);
    } catch (err) {
      showError(err.message || "Could not send answer.");
      els.answerBtn.disabled = false;
    }
  });

  els.planForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!currentRunId) return;

    clearError();
    const rawTitles = els.planTitles.value.trim();
    const location = els.planLocation.value.trim();
    const days = Number(els.planDays.value);

    const titles = rawTitles.split(",").map((t) => t.trim()).filter(Boolean).slice(0, 3);
    if (!titles.length) {
      showError("Please enter at least one job title.");
      els.planTitles.focus();
      return;
    }
    if (!Number.isInteger(days) || days < 1 || days > 90) {
      showError("Max days old must be a whole number from 1 to 90.");
      els.planDays.focus();
      return;
    }

    els.planBtn.disabled = true;

    const unchanged =
      originalPlan &&
      rawTitles === originalPlan.titles &&
      location === originalPlan.location &&
      days === originalPlan.max_days_old;

    const bodyPayload = unchanged ? {} : { titles, location, max_days_old: days };

    try {
      const res = await fetch(`/api/runs/${encodeURIComponent(currentRunId)}/resume`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(bodyPayload)
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || `Could not approve plan (${res.status})`);
      }

      hide(els.planCard);
      setProgressStep(2);
      schedulePoll(currentRunId);
    } catch (err) {
      showError(err.message || "Could not approve plan.");
      els.planBtn.disabled = false;
    }
  });

  els.downloadJsonBtn.addEventListener("click", () => {
    if (!latestBrief) return;
    downloadFile("brief.json", JSON.stringify(latestBrief, null, 2), "application/json");
  });

  els.downloadMdBtn.addEventListener("click", () => {
    if (!latestMarkdown) return;
    downloadFile("brief.md", latestMarkdown, "text/markdown");
  });

  els.resetBtn.addEventListener("click", resetToNewRequest);
})();