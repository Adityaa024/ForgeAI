/* ForgeAI Foundry Workbench Client — Safe DOM rendering (zero innerHTML on untrusted data) */
(function () {
  "use strict";

  const state = {
    runs: [],
    demos: [],
    currentRunId: null,
    currentRun: null,
    uploadedPreset: null,
    pollTimer: null,
    pollingRunId: null,
    pendingCheckpointRun: null,
  };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function setStatus(msg) {
    document.getElementById("status-banner").textContent = msg || "";
  }

  function setGuide(msg) {
    const g = document.getElementById("guide-text");
    if (g) g.textContent = msg || "";
  }

  async function api(url, opts) {
    const resp = await fetch(url, opts);
    if (!resp.ok) {
      let detail = resp.statusText;
      try {
        const body = await resp.json();
        detail = body.detail || detail;
      } catch (_) {}
      throw new Error(`${resp.status}: ${detail}`);
    }
    return resp.json();
  }

  // Safe DOM inline formatter (**bold**, `code` — zero innerHTML)
  function appendInlineMarkdown(parent, text) {
    const tokenRe = /(\*\*[^*]+\*\*|`[^`]+`)/g;
    let last = 0;
    let m;
    while ((m = tokenRe.exec(text)) !== null) {
      if (m.index > last) {
        parent.appendChild(document.createTextNode(text.slice(last, m.index)));
      }
      const tok = m[0];
      if (tok.startsWith("**") && tok.endsWith("**")) {
        parent.appendChild(el("strong", null, tok.slice(2, -2)));
      } else if (tok.startsWith("`") && tok.endsWith("`")) {
        parent.appendChild(el("code", null, tok.slice(1, -1)));
      }
      last = m.index + tok.length;
    }
    if (last < text.length) {
      parent.appendChild(document.createTextNode(text.slice(last)));
    }
  }

  // Safe DOM Markdown renderer (headings, tables, lists, hr, inline bold/code — zero innerHTML)
  function renderSafeMarkdown(container, mdText) {
    clear(container);
    if (!mdText) {
      container.appendChild(el("p", "help-text", "No content available."));
      return;
    }
    const lines = mdText.split(/\r?\n/);
    let i = 0;
    while (i < lines.length) {
      const line = lines[i];
      if (!line.trim()) { i++; continue; }
      if (line.trim() === "---") {
        container.appendChild(el("hr"));
        i++;
      } else if (line.startsWith("# ")) {
        container.appendChild(el("h2", null, line.slice(2).trim()));
        i++;
      } else if (line.startsWith("## ")) {
        container.appendChild(el("h2", null, line.slice(3).trim()));
        i++;
      } else if (line.startsWith("### ")) {
        container.appendChild(el("h3", null, line.slice(4).trim()));
        i++;
      } else if (line.startsWith("|")) {
        const table = el("table");
        const thead = el("thead");
        const tbody = el("tbody");
        let isHeader = true;
        while (i < lines.length && lines[i].startsWith("|")) {
          const rawRow = lines[i].trim();
          i++;
          if (/^\|[\s\-:|]+\|$/.test(rawRow)) { isHeader = false; continue; }
          const cells = rawRow.slice(1, -1).split("|").map((c) => c.trim());
          const tr = el("tr");
          cells.forEach((c) => {
            const cellEl = el(isHeader ? "th" : "td");
            appendInlineMarkdown(cellEl, c);
            tr.appendChild(cellEl);
          });
          if (isHeader) { thead.appendChild(tr); isHeader = false; } else { tbody.appendChild(tr); }
        }
        table.appendChild(thead);
        table.appendChild(tbody);
        container.appendChild(table);
      } else if (line.startsWith("- ")) {
        const ul = el("ul");
        while (i < lines.length && lines[i].startsWith("- ")) {
          const li = el("li");
          appendInlineMarkdown(li, lines[i].slice(2).trim());
          ul.appendChild(li);
          i++;
        }
        container.appendChild(ul);
      } else {
        const p = el("p");
        appendInlineMarkdown(p, line);
        container.appendChild(p);
        i++;
      }
    }
  }

  // Theme toggle
  const themeBtn = document.getElementById("theme-toggle");
  themeBtn.addEventListener("click", () => {
    const html = document.documentElement;
    const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
    html.setAttribute("data-theme", next);
    themeBtn.textContent = next === "dark" ? "Theme: Dark" : "Theme: Light";
    themeBtn.setAttribute("aria-pressed", next === "dark" ? "true" : "false");
  });

  // Accessible Tabs + Arrow Navigation
  const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
  const panels = Array.from(document.querySelectorAll('[role="tabpanel"]'));

  function activateTab(tab) {
    tabs.forEach((t) => {
      const active = t === tab;
      t.classList.toggle("active", active);
      t.setAttribute("aria-selected", active ? "true" : "false");
      t.setAttribute("tabindex", active ? "0" : "-1");
    });
    panels.forEach((p) => {
      const show = p.id === tab.getAttribute("aria-controls");
      p.classList.toggle("active", show);
      p.hidden = !show;
    });
  }

  tabs.forEach((tab, idx) => {
    tab.addEventListener("click", () => activateTab(tab));
    tab.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") {
        e.preventDefault();
        const next = tabs[(idx + 1) % tabs.length];
        next.focus();
        activateTab(next);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        const prev = tabs[(idx - 1 + tabs.length) % tabs.length];
        prev.focus();
        activateTab(prev);
      } else if (e.key === "Home") {
        e.preventDefault();
        tabs[0].focus();
        activateTab(tabs[0]);
      } else if (e.key === "End") {
        e.preventDefault();
        tabs[tabs.length - 1].focus();
        activateTab(tabs[tabs.length - 1]);
      }
    });
  });

  async function init() {
    try {
      const health = await api("/api/health");
      document.getElementById("health-text").textContent =
        `Mode: ${health.llm_mode} | Tools: ${health.tools_registered.length}`;
    } catch (err) {
      document.getElementById("health-text").textContent = `Offline (${err.message})`;
    }
    await loadProviderHealth(false);
    await loadDemos();
    await loadRuns();
    await loadBaseline();
  }

  async function loadProviderHealth(recheck) {
    const tbody = document.getElementById("provider-health-tbody");
    if (!tbody) return;
    try {
      const snap = await api(`/api/providers/health${recheck ? "?recheck=true" : ""}`);
      const modeBadge = document.getElementById("provider-mode-badge");
      modeBadge.textContent = snap.is_live ? `LIVE (${snap.execution_mode})` : `OFFLINE (${snap.execution_mode})`;
      modeBadge.className = `badge ${snap.is_live ? "badge-pass" : "badge-amber"}`;
      document.getElementById("provider-fallback-badge").textContent = snap.active_fallback_provider
        ? `Fallback: ${snap.active_fallback_provider}`
        : "Primary Active";
      document.getElementById("provider-pool-meta").textContent =
        `Concurrency: ${snap.concurrency_limit} | Cache hits: ${snap.cache_hits} / ${(snap.cache_hits || 0) + (snap.cache_misses || 0)} lookups`;

      clear(tbody);
      const list = snap.providers || [];
      if (!list.length) {
        const tr = el("tr");
        const td = el("td", null, "No live external credentials active (deterministic offline mode).");
        td.colSpan = 9;
        td.setAttribute("data-label", "Mode");
        tr.appendChild(td);
        tbody.appendChild(tr);
        return;
      }
      list.forEach((p) => {
        const tr = el("tr");
        const addCell = (lbl, txt, child) => {
          const td = el("td", null, child ? undefined : txt);
          td.setAttribute("data-label", lbl);
          if (child) td.appendChild(child);
          tr.appendChild(td);
        };
        const stCls = p.status === "Healthy" ? "badge-pass" : (p.status === "Unavailable" ? "badge-fail" : "badge-amber");
        addCell("Provider", p.provider);
        addCell("Alias", p.credential_alias);
        addCell("Project/Org", p.project_alias);
        addCell("Model", p.model);
        addCell("Status", null, el("span", `badge ${stCls}`, p.status));
        addCell("RPM", `${p.rpm_used}/${p.rpm_limit}`);
        addCell("Tokens", `${p.total_tokens} (${p.quota_source})`);
        addCell("RPD", `${p.rpd_used}/${p.rpd_limit}`);
        const errTxt = p.last_error ? `${p.last_error_category || "err"}${p.retry_delay_s ? ` (${p.retry_delay_s}s)` : ""}` : "None";
        addCell("Last Error", errTxt);
        tbody.appendChild(tr);
      });
    } catch (_) {}
  }

  const recheckBtn = document.getElementById("recheck-providers-btn");
  if (recheckBtn) {
    recheckBtn.addEventListener("click", () => loadProviderHealth(true));
  }

  function renderPresetFiles(demo) {
    const wrap = document.getElementById("preset-files-list");
    if (!wrap) return;
    clear(wrap);
    if (!demo || !demo.files || !demo.files.length) return;
    demo.files.forEach((fname) => {
      const a = el("a", "file-chip-btn", `Preset File: ${fname}`);
      a.href = `/api/demos/${encodeURIComponent(demo.id)}/files/${encodeURIComponent(fname)}`;
      a.download = fname;
      wrap.appendChild(a);
    });
  }

  async function loadDemos() {
    state.demos = await api("/api/demos");
    const select = document.getElementById("preset-select");
    clear(select);
    state.demos.forEach((d) => {
      const opt = el("option", null, `${d.title} (${d.files.length} files)`);
      opt.value = d.id;
      select.appendChild(opt);
    });
    if (state.demos.length > 0) {
      document.getElementById("brief-input").value = state.demos[0].brief;
      renderPresetFiles(state.demos[0]);
    }
    select.addEventListener("change", () => {
      const match = state.demos.find((d) => d.id === select.value);
      if (match) {
        state.uploadedPreset = null;
        document.getElementById("upload-status").textContent = "";
        document.getElementById("brief-input").value = match.brief;
        renderPresetFiles(match);
        setGuide(`Step 1 ready: Selected preset '${match.title}'. Edit the brief if needed, then click "Build & Verify Agent".`);
      }
    });
  }

  async function loadRuns(preferRunId) {
    state.runs = await api("/api/runs");
    const sel = document.getElementById("active-run-select");
    clear(sel);
    if (state.runs.length === 0) {
      sel.appendChild(el("option", null, "No runs yet — launch one!"));
      return;
    }
    state.runs.forEach((r) => {
      const scoreTxt = r.overall_score != null ? ` (${(r.overall_score * 100).toFixed(0)}%)` : "";
      const opt = el("option", null, `${r.run_id}${scoreTxt}`);
      opt.value = r.run_id;
      sel.appendChild(opt);
    });
    const targetId = preferRunId && state.runs.some((r) => r.run_id === preferRunId)
      ? preferRunId
      : state.runs[0].run_id;
    sel.value = targetId;
    await selectRun(targetId);
  }

  document.getElementById("active-run-select").addEventListener("change", (e) => selectRun(e.target.value));
  document.getElementById("refresh-runs-btn").addEventListener("click", () => loadRuns(state.currentRunId));

  async function selectRun(runId) {
    if (!runId) return;
    state.currentRunId = runId;
    const data = await api(`/api/runs/${encodeURIComponent(runId)}`);
    state.currentRun = data;
    renderRun(data);
  }

  const STAGE_TAB_MAP = {
    intake: "tab-grounding",
    groundability: "tab-grounding",
    checkpoint: "tab-grounding",
    generation: "tab-grounding",
    tournament: "tab-evals",
    evaluation: "tab-evals",
    judging: "tab-evals",
    optimization: "tab-evals",
    reporting: "tab-report",
  };

  function renderPipelineDag(stages) {
    const dag = document.getElementById("pipeline-dag");
    clear(dag);
    Object.keys(STAGE_TAB_MAP).forEach((st) => {
      const rawVal = stages[st];
      const val = rawVal && typeof rawVal === "object" ? (rawVal.status || "pending") : (rawVal || "pending");
      const isDone = ["complete", "frozen", "auto_unattended", "human_approved", "human_edited"].includes(val);
      const node = el("button", `dag-node ${isDone ? "complete" : ""}`);
      node.type = "button";
      node.appendChild(el("span", "dag-node-title", st));
      node.appendChild(el("span", "dag-node-state", val));
      node.addEventListener("click", () => {
        const targetTab = document.getElementById(STAGE_TAB_MAP[st]);
        if (targetTab) { activateTab(targetTab); targetTab.focus(); }
      });
      dag.appendChild(node);
    });
  }

  function renderRun(data) {
    const manifest = data.run_manifest || {};
    const report = data.final_report || {};
    const agent = data.agent_definition || {};
    const ground = data.groundability || {};
    const liveState = data.live_state || null;

    document.getElementById("run-mode-badge").textContent = manifest.execution_mode || (liveState ? liveState.status : "unknown");
    document.getElementById("kpi-status").textContent = String(report.final_status || manifest.final_status || (liveState && liveState.status) || "--").toUpperCase();
    document.getElementById("kpi-score").textContent =
      report.overall_score != null ? `${(report.overall_score * 100).toFixed(1)}%` : "--";
    document.getElementById("kpi-cases").textContent = String((data.eval_cases || []).length);
    document.getElementById("kpi-tokens").textContent =
      data.budget_ledger ? `${data.budget_ledger.total_tokens} tok / ${data.budget_ledger.total_elapsed_seconds}s` : "--";

    const dagStages = (liveState && liveState.stages && Object.keys(liveState.stages).length) ? liveState.stages : (manifest.stages || {});
    renderPipelineDag(dagStages);
    if (liveState && (liveState.status === "queued" || liveState.status === "running") && state.pollingRunId !== data.run_id) {
      setStatus(`Factory run '${data.run_id}' ${liveState.status} (${liveState.current_stage || "starting"})...`);
      pollRun(data.run_id);
    }

    // Corpus manifest
    const corpusList = document.getElementById("corpus-manifest-list");
    clear(corpusList);
    ((data.source_manifest && data.source_manifest.documents) || []).forEach((doc) => {
      const warn = (doc.warnings || []).length ? ` | WARN: ${doc.warnings.join("; ")}` : "";
      const inj = (doc.injection_warnings || []).length ? ` | INJECTION_ALERT` : "";
      corpusList.appendChild(
        el("div", "item-box", `${doc.file_name} (${doc.document_type}) pages=${doc.page_count ?? "-"} rows=${doc.row_count ?? "-"}${warn}${inj}`)
      );
    });

    // Groundability Matrix
    const gList = document.getElementById("grounding-list");
    clear(gList);
    document.getElementById("grounding-summary-badge").textContent =
      `Supported: ${ground.supported || 0} | Unsupported: ${ground.unsupported || 0}`;
    const entries = ground.entries || {};
    Object.entries(entries).forEach(([topic, entry]) => {
      const box = el("div", "item-box");
      const head = el("div", "item-box-head");
      head.appendChild(el("strong", null, topic));
      const badgeCls = entry.status === "supported" ? "badge-pass" : (entry.status === "unsupported" ? "badge-fail" : "badge-amber");
      head.appendChild(el("span", `badge ${badgeCls}`, entry.status));
      box.appendChild(head);
      if (entry.facts && entry.facts.length) {
        box.appendChild(el("div", "help-text", `Evidence: ${entry.facts[0]}`));
      }
      if (entry.gaps && entry.gaps.length) {
        box.appendChild(el("div", "help-text", `Gap: ${entry.gaps.join("; ")}`));
      }
      gList.appendChild(box);
    });

    // Tool Gatekeeper Ledger
    const tList = document.getElementById("tool-ledger-list");
    clear(tList);
    (report.tool_ledger || []).forEach((t) => {
      const box = el("div", "item-box");
      const head = el("div", "item-box-head");
      head.appendChild(el("strong", null, t.tool_id));
      head.appendChild(el("span", `badge ${t.status === "ATTACHED" ? "badge-pass" : "badge-amber"}`, t.status));
      box.appendChild(head);
      box.appendChild(el("div", "help-text", t.reason));
      tList.appendChild(box);
    });

    document.getElementById("agent-def-preview").textContent = JSON.stringify(agent, null, 2);

    // Eval Hash, Chart, Metric Bars, Tournament, Iterations, Cases
    document.getElementById("eval-hash-badge").textContent =
      data.eval_hash ? `SHA256: ${data.eval_hash.slice(0, 14)}...` : "Unfrozen";
    renderScoreChart(data.scorecards || []);
    renderMetricBars(report.final_scorecard);
    renderTournament(data.tournament);
    renderIterations(data.iterations || []);
    renderEvalCases(data.eval_cases || [], data.judge_results || []);

    // Honest Report (Rich Safe Markdown)
    document.getElementById("report-status-badge").textContent = String(report.final_status || "--").toUpperCase();
    renderSafeMarkdown(document.getElementById("final-report-md"), data.final_report_md);

    // Chat agent header & quick prompts
    document.getElementById("chat-agent-badge").textContent = agent.agent_name || data.run_id;
    renderQuickPrompts(data.eval_cases || []);
    const regBox = document.getElementById("regression-results");
    clear(regBox);
    if (data.regression) renderRegression(data.regression);
  }

  function renderMetricBars(sc) {
    const wrap = document.getElementById("metric-bars-wrap");
    clear(wrap);
    if (!sc) return;
    const metrics = [
      ["Answerable Fact Coverage", sc.answerable_fact_coverage],
      ["Grounding Rate", sc.grounding_rate],
      ["Citation Validity", sc.citation_validity],
      ["Correct Refusal Rate", sc.correct_refusal_rate],
      ["Output Contract Validity", sc.output_contract_validity],
    ];
    metrics.forEach(([label, val]) => {
      const pct = Math.max(0, Math.min(100, Math.round((val || 0) * 100)));
      const row = el("div", "metric-bar-row");
      const head = el("div", "metric-bar-head");
      head.appendChild(el("span", null, label));
      head.appendChild(el("strong", null, `${pct}%`));
      const track = el("div", "metric-track");
      const fill = el("div", "metric-fill");
      fill.style.width = `${pct}%`;
      track.appendChild(fill);
      row.appendChild(head);
      row.appendChild(track);
      wrap.appendChild(row);
    });
  }

  function renderScoreChart(scorecards) {
    const wrap = document.getElementById("scorecard-chart-wrap");
    clear(wrap);
    if (!scorecards.length) {
      wrap.appendChild(el("p", "help-text", "No scorecards recorded yet."));
      return;
    }
    const w = 520, h = 160, pad = 28;
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
    svg.setAttribute("width", "100%");
    svg.setAttribute("height", "160");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Iteration pass rate chart");

    const pts = scorecards.map((sc, i) => {
      const x = scorecards.length === 1 ? w / 2 : pad + (i * (w - 2 * pad)) / (scorecards.length - 1);
      const y = h - pad - sc.overall_score * (h - 2 * pad);
      return { x, y, sc };
    });

    if (pts.length > 1) {
      const poly = document.createElementNS(svgNS, "polyline");
      poly.setAttribute("fill", "none");
      poly.setAttribute("stroke", "#22d3ee");
      poly.setAttribute("stroke-width", "3");
      poly.setAttribute("points", pts.map((p) => `${p.x},${p.y}`).join(" "));
      svg.appendChild(poly);
    }

    pts.forEach((p) => {
      const c = document.createElementNS(svgNS, "circle");
      c.setAttribute("cx", String(p.x));
      c.setAttribute("cy", String(p.y));
      c.setAttribute("r", "6");
      c.setAttribute("fill", "#f59e0b");
      svg.appendChild(c);

      const lbl = document.createElementNS(svgNS, "text");
      lbl.setAttribute("x", String(p.x));
      lbl.setAttribute("y", String(p.y - 10));
      lbl.setAttribute("text-anchor", "middle");
      lbl.setAttribute("fill", "currentColor");
      lbl.setAttribute("font-size", "11");
      lbl.textContent = `It${p.sc.iteration}: ${(p.sc.overall_score * 100).toFixed(1)}%`;
      svg.appendChild(lbl);
    });
    wrap.appendChild(svg);
  }

  function renderTournament(tourn) {
    const panel = document.getElementById("tournament-panel");
    clear(panel);
    if (!tourn) return;
    panel.appendChild(el("h3", null, `Prompt Tournament Winner: ${tourn.winner_name}`));
    (tourn.candidates || []).forEach((c) => {
      panel.appendChild(
        el("div", "item-box", `${c.name}: ${(c.overall_score * 100).toFixed(1)}% (${c.passed}/${c.total})`)
      );
    });
  }

  function renderIterations(iterations) {
    const list = document.getElementById("iterations-list");
    clear(list);
    if (!iterations.length) {
      list.appendChild(el("p", "help-text", "Baseline already met thresholds or 0 patches applied."));
      return;
    }
    iterations.forEach((it) => {
      const box = el("div", "item-box");
      const head = el("div", "item-box-head");
      head.appendChild(el("strong", null, `Iteration ${it.iteration}: ${it.patch_target || "patch"}`));
      head.appendChild(el("span", `badge ${it.rolled_back ? "badge-fail" : "badge-pass"}`, it.rolled_back ? "ROLLED BACK" : "ACCEPTED"));
      box.appendChild(head);
      box.appendChild(el("div", "help-text", it.diagnosis));
      box.appendChild(el("div", null, it.patch_description));
      if (it.unified_diff) {
        const pre = el("pre", "code-block", it.unified_diff);
        pre.tabIndex = 0;
        pre.setAttribute("role", "region");
        pre.setAttribute("aria-label", `Iteration ${it.iteration} patch unified diff`);
        box.appendChild(pre);
      }
      list.appendChild(box);
    });
  }

  function renderEvalCases(cases, judgeResults) {
    const filter = document.getElementById("case-filter-select").value;
    const tbody = document.getElementById("eval-cases-tbody");
    const detailDrawer = document.getElementById("case-detail-drawer");
    detailDrawer.classList.add("hidden");
    clear(tbody);
    const jrMap = new Map(judgeResults.map((r) => [r.case_id, r]));

    cases.forEach((c) => {
      const jr = jrMap.get(c.case_id) || {};
      const passed = Boolean(jr.overall_pass);
      if (filter === "passed" && !passed) return;
      if (filter === "failed" && passed) return;

      const tr = el("tr");
      const addCell = (label, text, child) => {
        const td = el("td", null, child ? undefined : text);
        td.setAttribute("data-label", label);
        if (child) td.appendChild(child);
        tr.appendChild(td);
      };
      addCell("Case ID", c.case_id);
      addCell("Category", c.category);
      addCell("Question", c.question);
      addCell("Retrieval", jr.retrieval_hit === true ? "HIT" : (jr.retrieval_hit === false ? "MISS" : "-"));
      addCell("Verdict", null, el("span", `badge ${passed ? "badge-pass" : "badge-fail"}`, passed ? "PASS" : "FAIL"));
      addCell("Failure", jr.failure_category || "-");
      const inspectBtn = el("button", "btn btn-secondary btn-sm", "Inspect");
      inspectBtn.type = "button";
      inspectBtn.addEventListener("click", () => showCaseDetail(c, jr, inspectBtn));
      addCell("Inspect", null, inspectBtn);
      tbody.appendChild(tr);
    });
  }

  let lastInspectBtn = null;
  function showCaseDetail(c, jr, triggerBtn) {
    lastInspectBtn = triggerBtn || null;
    const drawer = document.getElementById("case-detail-drawer");
    clear(drawer);
    drawer.classList.remove("hidden");
    const headRow = el("div", "item-box-head");
    headRow.appendChild(el("h3", null, `Case Autopsy: ${c.case_id} (${c.category})`));
    const closeBtn = el("button", "btn btn-secondary btn-sm", "Close Autopsy");
    closeBtn.type = "button";
    closeBtn.id = "close-autopsy-btn";
    closeBtn.addEventListener("click", closeCaseDetail);
    headRow.appendChild(closeBtn);
    drawer.appendChild(headRow);
    drawer.appendChild(el("p", null, `Question: ${c.question}`));
    drawer.appendChild(el("p", "help-text", `Expected Facts: ${(c.expected_facts || []).join(" | ") || "N/A (Refusal case)"}`));
    drawer.appendChild(el("p", null, `Agent Answer: ${jr.agent_answer || "N/A"}`));
    drawer.appendChild(el("p", "help-text", `Tools Used: ${(jr.agent_used_tools || []).join(", ") || "None"} | Retrieved Docs: ${(jr.retrieved_doc_ids || []).join(", ") || "None"}`));
    const checksWrap = el("div", "actions-row");
    (jr.deterministic_checks || []).forEach((chk) => {
      checksWrap.appendChild(
        el("span", `badge ${chk.passed ? "badge-pass" : "badge-fail"}`, `${chk.check_name}: ${chk.passed ? "PASS" : "FAIL"}`)
      );
    });
    drawer.appendChild(checksWrap);
    closeBtn.focus();
  }

  function closeCaseDetail() {
    const drawer = document.getElementById("case-detail-drawer");
    drawer.classList.add("hidden");
    if (lastInspectBtn && typeof lastInspectBtn.focus === "function") lastInspectBtn.focus();
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      const drawer = document.getElementById("case-detail-drawer");
      if (drawer && !drawer.classList.contains("hidden")) {
        e.preventDefault();
        closeCaseDetail();
      }
    }
  });

  document.getElementById("case-filter-select").addEventListener("change", () => {
    if (state.currentRun) renderEvalCases(state.currentRun.eval_cases || [], state.currentRun.judge_results || []);
  });

  // Upload unseen documents (with client + server extension & size guard)
  const ALLOWED_EXTS = [".pdf", ".csv", ".txt", ".md", ".markdown"];
  const MAX_FILE_BYTES = 10 * 1024 * 1024;
  document.getElementById("custom-files").addEventListener("change", async (e) => {
    const files = e.target.files;
    const statusEl = document.getElementById("upload-status");
    statusEl.classList.remove("error-text");
    if (!files || !files.length) return;
    const fd = new FormData();
    for (const f of files) {
      const lower = (f.name || "").toLowerCase();
      if (!ALLOWED_EXTS.some((ext) => lower.endsWith(ext))) {
        statusEl.classList.add("error-text");
        statusEl.textContent = `Rejected '${f.name}': only PDF, CSV, TXT, MD files are supported.`;
        return;
      }
      if (f.size === 0 || f.size > MAX_FILE_BYTES) {
        statusEl.classList.add("error-text");
        statusEl.textContent = `Rejected '${f.name}': file is empty or exceeds 10 MB limit.`;
        return;
      }
      fd.append("files", f);
    }
    statusEl.textContent = "Uploading corpus files...";
    try {
      const res = await api("/api/uploads", { method: "POST", body: fd });
      state.uploadedPreset = res.upload_id;
      statusEl.textContent = `Uploaded ${res.files.length} file(s): ${res.files.join(", ")}`;
      setGuide("Step 2: Your custom files are ready! Update the One-Paragraph Assistant Brief below, then click 'Build & Verify Agent'.");
    } catch (err) {
      statusEl.classList.add("error-text");
      statusEl.textContent = `Upload failed: ${err.message}`;
    }
  });

  // Launch new factory run
  document.getElementById("launch-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("launch-btn");
    btn.disabled = true;
    btn.textContent = "Building & Verifying...";
    setStatus("Starting factory pipeline...");

    const payload = {
      brief_text: document.getElementById("brief-input").value,
      source_preset: state.uploadedPreset || document.getElementById("preset-select").value,
      run_name: document.getElementById("run-name-input").value,
      max_iterations: parseInt(document.getElementById("max-iter-input").value || "3", 10),
      max_tokens: parseInt(document.getElementById("max-tokens-input").value || "500000", 10),
      use_tournament: document.getElementById("tournament-check").checked,
      pause_at_checkpoint: document.getElementById("checkpoint-check").checked,
    };

    try {
      const started = await api("/api/runs/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      setStatus(`Factory run '${started.run_id}' ${started.status}...`);
      document.getElementById("kpi-status").textContent = String(started.status || "RUNNING").toUpperCase();
      document.getElementById("kpi-score").textContent = "--";
      document.getElementById("kpi-cases").textContent = "0";
      document.getElementById("kpi-tokens").textContent = "--";
      renderPipelineDag({});
      pollRun(started.run_id);
    } catch (err) {
      setStatus(`Launch failed: ${err.message}`);
      btn.disabled = false;
      btn.textContent = "Build & Verify Agent";
    }
  });

  function populateCheckpointFields(reqs) {
    document.getElementById("ckpt-scope").value = reqs.scope || "";
    document.getElementById("ckpt-audience").value = reqs.audience || "";
    document.getElementById("ckpt-must-answer").value = (reqs.must_answer_topics || []).join(", ");
    document.getElementById("ckpt-tone").value = reqs.tone || "";
    document.getElementById("ckpt-refuse").value = "";
    const qList = document.getElementById("ckpt-questions-list");
    clear(qList);
    (reqs.clarifying_questions || []).forEach((q, idx) => {
      const wrap = el("div", "field");
      const qInputId = `ckpt-q-${idx}`;
      const lbl = el("label", null, `Q${idx + 1}: ${q.question}`);
      lbl.setAttribute("for", qInputId);
      const inp = el("input");
      inp.type = "text";
      inp.id = qInputId;
      inp.dataset.qid = q.question_id || `q_${idx}`;
      inp.placeholder = q.assumption_if_unanswered ? `Default assumption: ${q.assumption_if_unanswered}` : "Provide clarification (optional)";
      if (q.answer) inp.value = q.answer;
      wrap.appendChild(lbl);
      wrap.appendChild(inp);
      qList.appendChild(wrap);
    });
  }

  function resetLaunchButton() {
    const btn = document.getElementById("launch-btn");
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Build & Verify Agent";
    }
  }

  function pollRun(runId) {
    if (state.pollTimer) clearInterval(state.pollTimer);
    state.pollingRunId = runId;
    let ckptInitializedFor = null;
    let errCount = 0;
    setGuide("Step 3: Live pipeline build running. Wait for stages in Pipeline DAG to finish (~2–4 min on live LLMs for Max Iters = 1).");
    state.pollTimer = setInterval(async () => {
      try {
        const st = await api(`/api/runs/${encodeURIComponent(runId)}/status`);
        errCount = 0;
        const elapsedTxt = st.elapsed_seconds != null ? ` (${Math.round(st.elapsed_seconds)}s elapsed)` : "";
        if (st.status === "queued" || st.status === "running" || st.status === "in_progress") {
          document.getElementById("kpi-status").textContent = String(st.status).toUpperCase();
          document.getElementById("run-mode-badge").textContent = st.current_stage || st.status;
          if (!st.checkpoint_pending) {
            setStatus(`Factory run '${runId}' ${st.status} — Stage: ${(st.current_stage || "starting").toUpperCase()}${elapsedTxt}...`);
          }
          if (st.stages) renderPipelineDag(st.stages);
        }
        const drawer = document.getElementById("checkpoint-drawer");
        if (st.checkpoint_pending && st.checkpoint_payload) {
          drawer.classList.remove("hidden");
          const reqs = st.checkpoint_payload.requirements || {};
          document.getElementById("checkpoint-summary").textContent =
            `Must-Answer: ${(reqs.must_answer_topics || []).join(", ")} | Unsupported Flagged: ${(reqs.unsupported_requirements || []).length}`;
          if (ckptInitializedFor !== runId) {
            ckptInitializedFor = runId;
            populateCheckpointFields(reqs);
            document.getElementById("ckpt-tone").focus();
          }
          state.pendingCheckpointRun = runId;
          setStatus(`Run '${runId}' paused at Human Checkpoint awaiting approval.`);
          setGuide("Action Required: Review the Human Checkpoint questions & boundaries on the right, then click 'Approve & Continue' or 'Save Edits & Continue'.");
        } else {
          drawer.classList.add("hidden");
        }

        if (st.status && st.status !== "running" && st.status !== "in_progress" && st.status !== "queued") {
          clearInterval(state.pollTimer);
          state.pollTimer = null;
          state.pollingRunId = null;
          await loadRuns(st.status === "failed" ? state.currentRunId : runId);
          await loadProviderHealth(false);
          resetLaunchButton();
          setStatus(st.error ? `Run '${runId}' stopped (${st.status}): ${st.error}` : `Run '${runId}' completed with status: ${st.status}`);
          setGuide(
            st.error
              ? "Build stopped with an error. Check the status message above, adjust your brief/settings, and try again."
              : "Build complete! Click Tab 2 (Groundability & Tools), Tab 3 (Evals & Critic Loop), Tab 4 (Honest Report), or Tab 5 to chat live."
          );
        }
      } catch (err) {
        errCount += 1;
        const msg = String((err && err.message) || err || "");
        if (msg.startsWith("404:") || errCount >= 4) {
          clearInterval(state.pollTimer);
          state.pollTimer = null;
          state.pollingRunId = null;
          resetLaunchButton();
          setStatus(`Build '${runId}' status lost (${msg || "connection interrupted"}). If Render restarted during a long run, retry with Max Optimizer Iters = 1.`);
          setGuide("Previous build connection was lost (e.g. server restart). Click 'Refresh Runs' or retry with Max Optimizer Iters = 1.");
        }
      }
    }, 800);
  }

  async function sendCheckpoint(action) {
    const runId = state.pendingCheckpointRun;
    if (!runId) return;
    const tone = document.getElementById("ckpt-tone").value.trim() || null;
    const scope = document.getElementById("ckpt-scope").value.trim() || null;
    const audience = document.getElementById("ckpt-audience").value.trim() || null;
    const mustRaw = document.getElementById("ckpt-must-answer").value.trim();
    const mustAnswerTopics = mustRaw ? mustRaw.split(",").map((s) => s.trim()).filter(Boolean) : null;
    const refuseRaw = document.getElementById("ckpt-refuse").value.trim();
    const addRefuse = refuseRaw ? refuseRaw.split(",").map((s) => s.trim()).filter(Boolean) : [];
    const clarifyingAnswers = {};
    document.querySelectorAll("#ckpt-questions-list input[data-qid]").forEach((inp) => {
      if (inp.value.trim()) clarifyingAnswers[inp.dataset.qid] = inp.value.trim();
    });
    await api(`/api/runs/${encodeURIComponent(runId)}/checkpoint`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action,
        tone,
        scope,
        audience,
        must_answer_topics: mustAnswerTopics,
        clarifying_answers: clarifyingAnswers,
        add_must_refuse: addRefuse,
      }),
    });
    document.getElementById("checkpoint-drawer").classList.add("hidden");
    setStatus(`Checkpoint '${action}' submitted for '${runId}'. Resuming pipeline...`);
  }

  document.getElementById("ckpt-approve-btn").addEventListener("click", () => sendCheckpoint("approve"));
  document.getElementById("ckpt-edit-btn").addEventListener("click", () => sendCheckpoint("edit"));
  document.getElementById("ckpt-abort-btn").addEventListener("click", () => sendCheckpoint("abort"));

  // Chat Runner
  function renderQuickPrompts(cases) {
    const wrap = document.getElementById("quick-prompts");
    clear(wrap);
    cases.slice(0, 4).forEach((c) => {
      const btn = el("button", "btn btn-secondary btn-sm", c.question.slice(0, 48) + (c.question.length > 48 ? "..." : ""));
      btn.type = "button";
      btn.addEventListener("click", () => { document.getElementById("chat-input").value = c.question; });
      wrap.appendChild(btn);
    });
  }

  document.getElementById("chat-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.currentRunId) return;
    const input = document.getElementById("chat-input");
    const sendBtn = document.getElementById("chat-send-btn");
    const q = input.value.trim();
    if (!q) return;
    input.value = "";
    sendBtn.disabled = true;
    sendBtn.textContent = "Sending...";

    const hist = document.getElementById("chat-history");
    const uMsg = el("div", "chat-msg user");
    uMsg.appendChild(el("strong", null, "You: "));
    uMsg.appendChild(el("span", null, q));
    hist.appendChild(uMsg);

    try {
      const resp = await api("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ run_id: state.currentRunId, question: q }),
      });
      const aMsg = el("div", "chat-msg agent");
      aMsg.appendChild(el("strong", null, `Agent [${resp.status || "ANSWERED"}]: `));
      aMsg.appendChild(el("div", null, resp.answer));
      if (resp.used_tools && resp.used_tools.length) {
        aMsg.appendChild(el("div", "help-text", `Tools Executed: ${resp.used_tools.join(", ")}`));
      }
      if (resp.citations && resp.citations.length) {
        const citRow = el("div");
        resp.citations.forEach((c) => {
          citRow.appendChild(
            el("span", "citation-chip", `${c.document_id} (p.${c.page ?? "-"} row=${c.row ?? "-"})`)
          );
        });
        aMsg.appendChild(citRow);
      }
      if (resp.abstained && resp.abstention_reason) {
        aMsg.appendChild(el("div", "help-text", `Abstained: ${resp.abstention_reason}`));
      }
      hist.appendChild(aMsg);
      hist.scrollTop = hist.scrollHeight;
    } catch (err) {
      hist.appendChild(el("div", "chat-msg agent", `Error: ${err.message}`));
    } finally {
      sendBtn.disabled = false;
      sendBtn.textContent = "Send";
    }
  });

  // Real artifact downloads
  function wireDownload(btnId, artifactName) {
    const btn = document.getElementById(btnId);
    if (!btn) return;
    btn.addEventListener("click", () => {
      if (!state.currentRunId) return;
      const a = document.createElement("a");
      a.href = `/api/runs/${encodeURIComponent(state.currentRunId)}/download/${encodeURIComponent(artifactName)}`;
      a.download = artifactName;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setStatus(`Downloaded ${artifactName} for '${state.currentRunId}'.`);
    });
  }
  wireDownload("dl-agent-btn", "agent_definition.json");
  wireDownload("dl-reqs-btn", "requirements.json");
  wireDownload("dl-evals-btn", "eval_dataset.json");
  wireDownload("dl-scorecard-btn", "scorecard.json");
  wireDownload("dl-report-btn", "final_report.md");

  // Regression Mode (async job polling prevents HTTP proxy timeouts)
  document.getElementById("run-regress-btn").addEventListener("click", async () => {
    if (!state.currentRunId) return;
    const regBtn = document.getElementById("run-regress-btn");
    const regBox = document.getElementById("regression-results");
    regBtn.disabled = true;
    clear(regBox);
    setStatus("Running SHA-256 corpus regression check...");
    try {
      const started = await api("/api/regress/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prev_run_id: state.currentRunId, new_docs_preset: "hr_policy_modified" }),
      });
      let job = started;
      while (job.status === "queued" || job.status === "running") {
        await new Promise((r) => setTimeout(r, 800));
        job = await api(`/api/regress/${encodeURIComponent(started.job_id)}/status`);
      }
      if (job.status === "failed") throw new Error(job.error || "Regression failed");
      renderRegression(job.result);
      setStatus("Corpus regression check complete.");
    } catch (err) {
      regBox.appendChild(el("div", "item-box", `Regression failed: ${err.message}`));
      setStatus(`Regression failed: ${err.message}`);
    } finally {
      regBtn.disabled = false;
    }
  });

  function renderRegression(res) {
    const box = document.getElementById("regression-results");
    clear(box);
    box.appendChild(el("div", "item-box", `Corpus Diff — Added: ${(res.corpus_diff.added || []).join(", ") || "none"} | Modified: ${(res.corpus_diff.modified || []).join(", ") || "none"}`));
    const countsTxt = Object.entries(res.summary_counts || {}).map(([k, v]) => `${k}: ${v}`).join(" | ");
    box.appendChild(el("div", "item-box", `Transitions — ${countsTxt}`));
  }

  // Baseline Comparison
  async function loadBaseline() {
    const wrap = document.getElementById("baseline-comparison-view");
    clear(wrap);
    try {
      const data = await api("/api/baseline");
      if (data.markdown) {
        renderSafeMarkdown(wrap, data.markdown);
      } else {
        wrap.appendChild(el("p", "help-text", "Baseline comparison will appear after Demo A & Human Baseline benchmark runs."));
      }
    } catch (_) {
      wrap.appendChild(el("p", "help-text", "Baseline comparison unavailable."));
    }
  }

  init();
})();
