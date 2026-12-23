(() => {
  "use strict";

  const POLL_MS = 450;

  // Map each finished LangGraph node to the 7-segment progress bar index.
  // Segments: 0=Read, 1=Clarify, 2=Plan, 3=Fetch, 4=Analyse, 5=Check, 6=Brief
  const NODE_TO_STEP = {
    assess: { active: 2, label: "Planning the search" },
    ask: { active: 0, label: "Reading your answer" },
    plan: { active: 3, label: "Fetching live job ads" },
    approve: { active: 3, label: "Fetching live job ads" },
    fetch: { active: 4, label: "Analysing postings" },
    analyse: { active: 5, label: "Checking verified facts" },
    check: { active: 6, label: "Writing the brief" },
    write: { active: 7, label: "Brief ready" }
  };

  const els = {
    body: document.body,
    resetBtn: document.getElementById("reset-btn"),

    homeSection: document.getElementById("home-section"),
    runForm: document.getElementById("run-form"),
    roleInput: document.getElementById("role-input"),
    locationInput: document.getElementById("location-input"),
    currencySelect: document.getElementById("currency-select"),
    reviewPlanSelect: document.getElementById("review-plan-select"),
    startBtn: document.getElementById("start-btn"),
    errorBox: document.getElementById("error-box"),
    sampleChips: Array.from(document.querySelectorAll(".sample-chip")),

    runSection: document.getElementById("run-section"),
    progressPanel: document.getElementById("progress-panel"),
    runStatusPill: document.getElementById("run-status-pill"),
    progressHeading: document.getElementById("progress-heading"),
    progressNote: document.getElementById("progress-note"),
    runErrorBox: document.getElementById("run-error-box"),
    progressItems: Array.from(document.querySelectorAll("#progress-bar li")),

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
    planErrorBox: document.getElementById("plan-error-box"),
    planBtn: document.getElementById("plan-btn"),

    resultSection: document.getElementById("result-section"),
    briefRole: document.getElementById("brief-role"),
    outlookLabel: document.getElementById("outlook-label"),
    outlookReason: document.getElementById("outlook-reason"),
    briefSummary: document.getElementById("brief-summary"),
    metricPostings: document.getElementById("metric-postings"),
    metricMedian: document.getElementById("metric-median"),
    metricRange: document.getElementById("metric-range"),
    metricDisclosure: document.getElementById("metric-disclosure"),
    insightsList: document.getElementById("insights-list"),
    recommendationsList: document.getElementById("recommendations-list"),
    confidenceRulesList: document.getElementById("confidence-rules-list"),
    runNotesBody: document.getElementById("run-notes-body"),

    tabMd: document.getElementById("tab-md"),
    tabJson: document.getElementById("tab-json"),
    exportPreview: document.getElementById("export-preview"),
    downloadMdBtn: document.getElementById("download-md-btn"),
    downloadJsonBtn: document.getElementById("download-json-btn")
  };

  let currentRunId = null;
  let pollTimer = null;
  let clarifyAsked = false;
  let lastQuestionsSignature = "";
  let originalPlan = null;
  let latestBrief = null;
  let latestMarkdown = "";
  let activeExportTab = "markdown";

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

  function showError(box, message) {
    box.textContent = message;
    box.hidden = false;
  }

  function clearError(box) {
    box.textContent = "";
    box.hidden = true;
  }

  function showScreen(name) {
    els.body.classList.toggle("is-home", name === "home");
    els.homeSection.hidden = name !== "home";
    els.runSection.hidden = name !== "run";
    els.resultSection.hidden = name !== "result";
    els.resetBtn.hidden = name === "home";
  }

  function updateProgressBar(activeIndex) {
    els.progressItems.forEach((item, index) => {
      item.classList.remove("done", "on", "skipped");
      if (index === 1 && !clarifyAsked && activeIndex >= 2) {
        item.classList.add("skipped");
        return;
      }
      if (index < activeIndex) {
        item.classList.add("done");
      } else if (index === activeIndex) {
        item.classList.add("on");
      }
    });
  }

  function formatMoney(amount, currency) {
    if (amount === null || amount === undefined || Number.isNaN(Number(amount))) {
      return null;
    }
    const formatted = Number(amount).toLocaleString("en-US");
    return currency ? `${currency} ${formatted}` : formatted;
  }

  function renderQuestions(questions) {
    clarifyAsked = true;
    updateProgressBar(1);

    const items = Array.isArray(questions) ? questions : [];
    const signature = JSON.stringify(items);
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
    els.progressPanel.hidden = true;
    els.planCard.hidden = true;
    els.questionsCard.hidden = false;
    els.answerInput.focus();
  }

  function renderPlan(plan) {
    updateProgressBar(2);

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
    clearError(els.planErrorBox);

    els.progressPanel.hidden = true;
    els.questionsCard.hidden = true;
    els.planCard.hidden = false;
    els.planTitles.focus();
  }

  function addRecommendation(label, value) {
    const wrapper = document.createElement("div");
    wrapper.className = "rec-item";

    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.textContent = value;

    wrapper.appendChild(dt);
    wrapper.appendChild(dd);
    els.recommendationsList.appendChild(wrapper);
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

  function updateExportView() {
    const isMd = activeExportTab === "markdown";
    els.tabMd.setAttribute("aria-selected", String(isMd));
    els.tabJson.setAttribute("aria-selected", String(!isMd));
    els.exportPreview.textContent = isMd
      ? latestMarkdown
      : JSON.stringify(latestBrief, null, 2);
  }

  function renderResult(brief, markdown) {
    latestBrief = brief || {};
    latestMarkdown = markdown || "";

    const recs = latestBrief.recommendations || {};
    const outlook = latestBrief.hiring_outlook || {};
    const salary = latestBrief.salary || {};
    const notes = latestBrief.run_notes || {};
    const checks = latestBrief.checks || {};
    const currency = latestBrief.currency || recs.currency || "";

    els.briefRole.textContent = recs.job_title || latestBrief.job_title || "Market brief";
    els.outlookLabel.textContent = outlook.label || latestBrief.outlook || "Competitive";
    els.outlookReason.textContent = outlook.reason || latestBrief.outlook_reason || "";
    els.briefSummary.textContent = latestBrief.summary || "";

    const relevantCount = notes.relevant_postings;
    els.metricPostings.textContent =
      relevantCount === null || relevantCount === undefined ? "Not enough data" : String(relevantCount);

    const medianText = formatMoney(salary.median, currency);
    els.metricMedian.textContent = medianText || "Not enough data";

    const p25Text = formatMoney(salary.p25, currency);
    const p75Text = formatMoney(salary.p75, currency);
    els.metricRange.textContent =
      p25Text && p75Text ? `${p25Text} - ${p75Text}` : "Not enough data";

    if (salary.disclosure_pct === null || salary.disclosure_pct === undefined) {
      els.metricDisclosure.textContent = "Not enough data";
    } else {
      const nStated = salary.n === null || salary.n === undefined ? 0 : salary.n;
      els.metricDisclosure.textContent = `${salary.disclosure_pct}% (${nStated} stated)`;
    }

    const insightNodes = (latestBrief.insights || []).map((item) => {
      const card = document.createElement("div");
      card.className = "insight-card";

      const top = document.createElement("div");
      top.className = "insight-top";

      const level = item.confidence || "Low";
      const conf = document.createElement("span");
      conf.className = `conf ${level}`;

      const bars = document.createElement("i");
      bars.setAttribute("aria-hidden", "true");
      bars.appendChild(document.createElement("u"));
      bars.appendChild(document.createElement("u"));
      bars.appendChild(document.createElement("u"));

      const confText = document.createElement("span");
      confText.textContent = level;
      conf.appendChild(bars);
      conf.appendChild(confText);

      const meta = document.createElement("span");
      meta.className = "insight-meta";
      const parts = [`${item.postings ?? 0} postings`];
      if (item.dimension) {
        parts.push(item.dimension);
      }
      meta.textContent = parts.join(" · ");

      top.appendChild(conf);
      top.appendChild(meta);
      card.appendChild(top);

      const finding = document.createElement("p");
      finding.className = "insight-finding";
      finding.textContent = item.finding || "";
      card.appendChild(finding);

      if (item.justification) {
        const justification = document.createElement("p");
        justification.className = "insight-justification";
        justification.textContent = item.justification;
        card.appendChild(justification);
      }

      return card;
    });
    els.insightsList.replaceChildren(...insightNodes);

    els.recommendationsList.replaceChildren();
    addRecommendation("Job title", recs.job_title || latestBrief.job_title || "Not enough data");
    addRecommendation("Salary band", recs.salary_band || "Not enough data");
    const topSkills = Array.isArray(recs.top_skills) && recs.top_skills.length
      ? recs.top_skills
      : (Array.isArray(latestBrief.top_skills) ? latestBrief.top_skills : []);
    addRecommendation("Top skills", topSkills.length ? topSkills.join(", ") : "Not enough data");
    if (recs.hiring_company) {
      addRecommendation("Hiring company", `${recs.hiring_company} (open market figures)`);
    }

    const rules = notes.confidence_rules || {};
    const ruleNodes = Object.entries(rules).map(([key, val]) => {
      const li = document.createElement("li");
      const label = document.createElement("b");
      label.textContent = `${key}: `;
      const desc = document.createElement("span");
      desc.textContent = String(val);
      li.appendChild(label);
      li.appendChild(desc);
      return li;
    });
    els.confidenceRulesList.replaceChildren(...ruleNodes);

    els.runNotesBody.replaceChildren();
    const qaItems = (notes.questions_and_answers || []).map((turn) => {
      const qText = (turn.questions || []).join(" ");
      return `Asked: ${qText} Answer: ${turn.reply || ""}`;
    });
    addNotesGroup("Clarifications", qaItems);

    if (notes.plan) {
      const p = notes.plan;
      const titles = Array.isArray(p.titles) ? p.titles.join(", ") : "";
      addNotesGroup("Plan", [
        `Titles: ${titles}; Location: ${p.location || "whole country"}; Max days old: ${p.max_days_old ?? ""}`
      ]);
    }

    const searchItems = (notes.searches || []).map((s) => {
      const where = s.where || "whole country";
      return `Searched '${s.what}' in '${where}', last ${s.max_days_old} days`;
    });
    addNotesGroup("Searches", searchItems);

    addNotesGroup("Sample and checks", [
      `Fetched ${notes.postings_fetched ?? 0} postings, ${notes.relevant_postings ?? 0} relevant`,
      `Unsupported skills removed: ${checks.unsupported_skills_dropped ?? 0}. Failed batches: ${checks.failed_batches ?? 0}`
    ]);
    addNotesGroup("Assumptions", notes.assumptions || []);

    activeExportTab = "markdown";
    updateExportView();
    showScreen("result");
    if (window.TalentSkyline) {
      window.TalentSkyline.show(notes.relevant_postings || 0);
    }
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

  function resetToHome() {
    stopPolling();
    if (window.TalentSkyline) {
      window.TalentSkyline.hide();
    }
    currentRunId = null;
    clarifyAsked = false;
    lastQuestionsSignature = "";
    originalPlan = null;
    latestBrief = null;
    latestMarkdown = "";

    clearError(els.errorBox);
    clearError(els.runErrorBox);
    clearError(els.planErrorBox);

    els.startBtn.disabled = false;
    els.answerBtn.disabled = false;
    els.planBtn.disabled = false;

    els.questionsCard.hidden = true;
    els.planCard.hidden = true;
    els.progressPanel.hidden = false;
    updateProgressBar(0);
    showScreen("home");
    els.roleInput.focus();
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
        els.questionsCard.hidden = true;
        els.planCard.hidden = true;
        els.progressPanel.hidden = false;
        clearError(els.runErrorBox);

        if (data.node === "ask") {
          clarifyAsked = true;
        }
        const step = data.node && NODE_TO_STEP[data.node]
          ? NODE_TO_STEP[data.node]
          : { active: 0, label: "Reading your request" };
        els.progressHeading.textContent = step.label;
        updateProgressBar(step.active);
        schedulePoll(runId);
        return;
      }

      if (data.status === "questions") {
        stopPolling();
        renderQuestions(data.questions || []);
        return;
      }

      if (data.status === "plan") {
        stopPolling();
        renderPlan(data.plan || {});
        return;
      }

      if (data.status === "done") {
        stopPolling();
        renderResult(data.brief, data.markdown);
        return;
      }

      if (data.status === "error") {
        stopPolling();
        const errType = data.error || "Error";
        els.progressPanel.hidden = false;
        els.questionsCard.hidden = true;
        els.planCard.hidden = true;
        els.runStatusPill.textContent = "Run stopped";
        els.progressHeading.textContent = "Unable to finish";
        showError(
          els.runErrorBox,
          `Something went wrong (${errType}). Try again in a minute.`
        );
        els.startBtn.disabled = false;
        els.answerBtn.disabled = false;
        els.planBtn.disabled = false;
        return;
      }

      schedulePoll(runId);
    } catch (err) {
      stopPolling();
      els.progressPanel.hidden = false;
      showError(
        els.runErrorBox,
        `Something went wrong (${err.message}). Try again in a minute.`
      );
      els.startBtn.disabled = false;
    }
  }

  els.sampleChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      els.roleInput.value = chip.dataset.role || "";
      els.locationInput.value = chip.dataset.location || "";
      clearError(els.errorBox);
      els.roleInput.focus();
    });
  });

  els.runForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearError(els.errorBox);

    const role = els.roleInput.value.trim();
    const location = els.locationInput.value.trim();
    if (!role) {
      showError(els.errorBox, "Please enter a role before sending the scout.");
      els.roleInput.focus();
      return;
    }

    const requestText = location ? `${role}, ${location}` : role;
    els.startBtn.disabled = true;

    try {
      const res = await fetch("/api/runs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          request: requestText,
          user: "default",
          review_plan: els.reviewPlanSelect.value === "true",
          currency: els.currencySelect.value
        })
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Could not start run (${res.status})`);
      }

      const data = await res.json();
      currentRunId = data.id;
      clarifyAsked = false;
      lastQuestionsSignature = "";
      originalPlan = null;

      els.runStatusPill.textContent = "Scout active";
      els.progressHeading.textContent = "Reading your request";
      clearError(els.runErrorBox);
      els.questionsCard.hidden = true;
      els.planCard.hidden = true;
      els.progressPanel.hidden = false;
      updateProgressBar(0);
      showScreen("run");
      schedulePoll(currentRunId);
    } catch (err) {
      showError(els.errorBox, err.message);
      els.startBtn.disabled = false;
    }
  });

  els.questionsForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!currentRunId) return;

    els.answerBtn.disabled = true;
    const answer = els.answerInput.value.trim();

    try {
      const res = await fetch(`/api/runs/${encodeURIComponent(currentRunId)}/resume`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answer })
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Could not submit answer (${res.status})`);
      }
      els.questionsCard.hidden = true;
      els.progressPanel.hidden = false;
      els.progressHeading.textContent = "Reading your answer";
      schedulePoll(currentRunId);
    } catch (err) {
      els.questionsCard.hidden = true;
      els.progressPanel.hidden = false;
      showError(els.runErrorBox, `Something went wrong (${err.message}). Try again in a minute.`);
      els.answerBtn.disabled = false;
    }
  });

  els.planForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!currentRunId) return;
    clearError(els.planErrorBox);

    const rawTitles = els.planTitles.value
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    if (rawTitles.length === 0 || rawTitles.length > 3) {
      showError(els.planErrorBox, "Enter between 1 and 3 comma-separated titles.");
      els.planTitles.focus();
      return;
    }

    const days = Number(els.planDays.value);
    if (!Number.isInteger(days) || days < 1 || days > 90) {
      showError(els.planErrorBox, "Max days old must be a whole number from 1 to 90.");
      els.planDays.focus();
      return;
    }

    const location = els.planLocation.value.trim();
    const titlesJoined = rawTitles.join(", ");
    const unchanged =
      originalPlan &&
      titlesJoined === originalPlan.titles &&
      location === originalPlan.location &&
      days === originalPlan.max_days_old;

    const payload = unchanged
      ? {}
      : { titles: rawTitles, location: location, max_days_old: days };

    els.planBtn.disabled = true;

    try {
      const res = await fetch(`/api/runs/${encodeURIComponent(currentRunId)}/resume`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Could not approve plan (${res.status})`);
      }
      els.planCard.hidden = true;
      els.progressPanel.hidden = false;
      els.progressHeading.textContent = "Fetching live job ads";
      updateProgressBar(3);
      schedulePoll(currentRunId);
    } catch (err) {
      showError(els.planErrorBox, `Something went wrong (${err.message}). Try again in a minute.`);
      els.planBtn.disabled = false;
    }
  });

  els.tabMd.addEventListener("click", () => {
    activeExportTab = "markdown";
    updateExportView();
  });

  els.tabJson.addEventListener("click", () => {
    activeExportTab = "json";
    updateExportView();
  });

  els.downloadMdBtn.addEventListener("click", () => {
    if (!latestMarkdown) return;
    downloadFile("market-brief.md", latestMarkdown, "text/markdown;charset=utf-8");
  });

  els.downloadJsonBtn.addEventListener("click", () => {
    if (!latestBrief) return;
    downloadFile(
      "market-brief.json",
      JSON.stringify(latestBrief, null, 2),
      "application/json;charset=utf-8"
    );
  });

  els.resetBtn.addEventListener("click", resetToHome);
})();
