/* Practice workspace. All case content reaches the page through text nodes. */
(function () {
  "use strict";

  const SVG = "http://www.w3.org/2000/svg";
  const $ = (id) => document.getElementById(id);

  function el(tag, props, ...children) {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(props || {})) {
      if (name === "onclick") node.addEventListener("click", value);
      else if (value !== null && value !== undefined) node.setAttribute(name, value);
    }
    node.append(...children.filter((c) => c !== null && c !== undefined));
    return node;
  }

  const plural = (n, word) => n + " " + word + (n === 1 ? "" : "s");
  const show = (value) => (typeof value === "string" ? value
    : value === undefined ? "undefined" : JSON.stringify(value));
  const familyName = (value) => {
    const text = value.replace(/[_-]+/g, " ");
    return text.charAt(0).toUpperCase() + text.slice(1);
  };
  const copyFindings = (list) => list.map((f) => ({ code: f.code, evidence_id: f.evidence_id }));

  /* ---------- Appearance ---------- */

  const darkQuery = window.matchMedia("(prefers-color-scheme: dark)");
  const isDark = () => {
    const chosen = document.documentElement.dataset.theme;
    return chosen ? chosen === "dark" : darkQuery.matches;
  };
  const labelTheme = () => {
    $("toggle-theme").textContent = isDark() ? "Light mode" : "Dark mode";
  };
  $("toggle-theme").addEventListener("click", () => {
    document.documentElement.dataset.theme = isDark() ? "light" : "dark";
    labelTheme();
  });
  darkQuery.addEventListener("change", labelTheme);
  labelTheme();

  $("print").addEventListener("click", () => window.print());
  $("open-guide").addEventListener("click", () => $("guide").showModal());
  document.querySelectorAll("dialog [data-close]").forEach((button) => {
    button.addEventListener("click", () => button.closest("dialog").close());
  });

  /* ---------- Loading ---------- */

  function stop(title, text, problems) {
    $("problem-title").textContent = title;
    $("problem-text").textContent = text;
    $("problem-list").replaceChildren(...problems.map((p) => el("li", {}, p)));
    $("problem").hidden = false;
    for (const id of ["export", "open-reset", "print"]) $(id).disabled = true;
    document.querySelectorAll(".skip").forEach((link) => { link.hidden = true; });
  }

  const source = window.PRACTICE;
  if (source === undefined) {
    stop("Practice cases did not load",
      "Place practice.js in the same folder as this page, then reload. The file must assign a list of cases to window.PRACTICE.", []);
    return;
  }
  if (!Array.isArray(source)) {
    stop("Practice cases could not be read",
      "practice.js loaded, but window.PRACTICE is not a list. Each item needs a case and a reference.", []);
    return;
  }
  if (source.length === 0) {
    stop("No practice cases yet",
      "practice.js loaded with an empty list. Add at least one case, then reload.", []);
    return;
  }
  const { cases, problems } = window.QRBReview.load(source);
  if (cases.length === 0) {
    stop("Practice cases could not be read",
      "Every entry in practice.js has a problem. Correct the entries below, then reload.", problems);
    return;
  }
  if (problems.length > 0) {
    $("skipped-title").textContent =
      (problems.length === 1 ? "1 entry was" : problems.length + " entries were") + " skipped in practice.js";
    $("skipped-list").replaceChildren(...problems.map((p) => el("li", {}, p)));
    $("skipped").hidden = false;
  }

  /* ---------- State ---------- */

  const newWork = () => ({ decision: null, findings: [], history: [], attempts: [], submitted: false });
  let work = cases.map(newWork);
  let index = 0;
  let pending = { code: null, evidence: null, origin: null };
  let lastCited = null;
  let ruleNodes = new Map();
  let recordNodes = new Map();

  const current = () => cases[index];
  const draft = () => work[index];
  const lastAttempt = (item) => item.attempts[item.attempts.length - 1];
  const hasDraft = (item) => !item.submitted && (item.decision !== null || item.findings.length > 0);

  let announceTimer = 0;
  function announce(text) {
    window.clearTimeout(announceTimer);
    $("live").textContent = "";
    announceTimer = window.setTimeout(() => { $("live").textContent = text; }, 40);
  }

  function clearPending() {
    pending = { code: null, evidence: null, origin: null };
  }

  function change(update) {
    const item = draft();
    item.history.push({ decision: item.decision, findings: copyFindings(item.findings) });
    update(item);
    $("submit-error").hidden = true;
  }

  /* ---------- Selections ---------- */

  function choose(part, value, origin) {
    if (draft().submitted) return;
    lastCited = null;
    if (pending[part] === value) {
      clearPending();
      announce("Citation cancelled.");
    } else {
      pending[part] = value;
      pending.origin = origin;
      if (pending.code !== null && pending.evidence !== null) {
        cite(pending.code, pending.evidence);
        clearPending();
      } else {
        announce(pendingText());
      }
    }
    sync();
  }

  function pendingText() {
    return pending.code !== null
      ? "Citing " + pending.code + ". Choose a record ID."
      : pending.evidence + " selected. Choose the rule it supports.";
  }

  function cite(code, evidence) {
    const before = draft().findings.find((f) => f.code === code);
    if (before && before.evidence_id === evidence) {
      announce(code + " already cites " + evidence + ".");
      return;
    }
    const text = before
      ? code + " now cites " + evidence + " in place of " + before.evidence_id + "."
      : code + " cites " + evidence + ".";
    change((item) => {
      const order = current().rules.map((r) => r.code);
      item.findings = item.findings.filter((f) => f.code !== code)
        .concat({ code, evidence_id: evidence })
        .sort((a, b) => order.indexOf(a.code) - order.indexOf(b.code));
    });
    lastCited = { code, text };
    announce(text);
  }

  function undo() {
    const item = draft();
    if (item.submitted || item.history.length === 0) return;
    const before = item.history.pop();
    item.decision = before.decision;
    item.findings = before.findings;
    lastCited = null;
    clearPending();
    $("submit-error").hidden = true;
    announce("Last change undone. " + plural(item.findings.length, "finding") + " listed.");
    sync();
  }

  function submit() {
    const item = draft();
    if (item.submitted) return;
    if (item.decision === null) {
      $("submit-error").textContent = "Choose READY, HOLD or REVIEW before you submit.";
      $("submit-error").hidden = false;
      document.querySelector("#decisions input").focus();
      return;
    }
    const answer = { decision: item.decision, findings: copyFindings(item.findings) };
    item.attempts.push({
      submittedAt: new Date().toISOString(),
      referenceSeen: item.attempts.length > 0,
      answer,
      result: window.QRBReview.score(current().reference, answer)
    });
    item.submitted = true;
    item.history = [];
    lastCited = null;
    clearPending();
    sync();
    $("result-title").focus({ preventScroll: true });
    $("result-title").scrollIntoView({ block: "nearest" });
  }

  function tryAgain() {
    const item = draft();
    item.submitted = false;
    item.decision = null;
    item.findings = [];
    item.history = [];
    sync();
    $("review-title").focus();
    announce("New attempt started. The first attempt still sets the session score.");
  }

  /* ---------- Case view ---------- */

  function selectCase(next) {
    index = next;
    lastCited = null;
    clearPending();
    $("submit-error").hidden = true;

    const item = current();
    $("case-title").textContent = familyName(item.family) + ", subject " + item.subject;
    $("case-meta").replaceChildren(
      el("span", {}, item.id),
      el("span", {}, "Case " + (index + 1) + " of " + cases.length),
      el("span", {}, plural(item.rows.length, "record"))
    );
    $("rules-lead").textContent = "Check only records whose entity is " + item.subject + ".";

    ruleNodes = new Map();
    $("rule-list").replaceChildren(...item.rules.map((rule) => {
      const button = el("button", { type: "button", class: "tab" });
      button.addEventListener("click", () => choose("code", rule.code, button));
      const node = el("li", { class: "rule" },
        el("h3", { class: "code" }, rule.code),
        el("p", {}, rule.text),
        button);
      ruleNodes.set(rule.code, { node, button });
      return node;
    }));

    recordNodes = new Map();
    $("record-list").replaceChildren(...item.rows.map((row) => {
      const button = el("button", { type: "button", class: "record-id" }, row.id);
      button.addEventListener("click", () => choose("evidence", row.id, button));
      const notes = el("div", { class: "record-notes" });
      const node = el("li", { class: "record", "aria-label": "Record " + row.id },
        button,
        el("div", { class: "record-source" },
          el("span", { class: "record-kind" }, row.kind),
          el("span", { class: "record-entity" }, "entity " + row.entity)),
        el("dl", { class: "fields" }, ...row.fields.map(([name, value]) =>
          el("div", {}, el("dt", {}, name),
            el("dd", { class: value === null ? "is-null" : null }, show(value))))),
        notes);
      const text = [row.id, row.kind, "entity", row.entity,
        ...row.fields.map(([name, value]) => name + " " + show(value))].join(" ").toLowerCase();
      recordNodes.set(row.id, { node, button, notes, row, text });
      return node;
    }));

    const options = (label, values) => [el("option", { value: "" }, label),
      ...[...new Set(values)].map((value) => el("option", { value }, value))];
    $("filter-kind").replaceChildren(...options("All kinds", item.rows.map((r) => r.kind)));
    $("filter-entity").replaceChildren(...options("All entities", item.rows.map((r) => r.entity)));
    $("filters").hidden = item.rows.length === 0;
    resetFilters();
    sync();

    const strip = $("case-strip");
    const active = strip.children[index];
    strip.scrollTo({ left: active.offsetLeft - (strip.clientWidth - active.offsetWidth) / 2 });
  }

  function step(offset, button, other) {
    const next = index + offset;
    if (next < 0 || next >= cases.length) return;
    selectCase(next);
    if (button.disabled) other.focus();
    announce($("case-title").textContent);
  }

  /* ---------- Filters ---------- */

  function resetFilters() {
    $("filter-text").value = "";
    $("filter-kind").value = "";
    $("filter-entity").value = "";
    applyFilters();
  }

  function applyFilters() {
    const words = $("filter-text").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const kind = $("filter-kind").value;
    const entity = $("filter-entity").value;
    let visible = 0;
    for (const { node, row, text } of recordNodes.values()) {
      const match = words.every((word) => text.includes(word))
        && (kind === "" || row.kind === kind)
        && (entity === "" || row.entity === entity);
      node.hidden = !match;
      if (match) visible += 1;
    }
    const total = recordNodes.size;
    const filtered = words.length > 0 || kind !== "" || entity !== "";
    $("record-count").textContent = filtered
      ? visible + " of " + total + " shown" : plural(total, "record");
    $("filter-clear").setAttribute("aria-disabled", String(!filtered));
    $("records-empty").hidden = visible > 0;
    $("records-empty-text").textContent = total === 0
      ? "This case has no source records." : "No records match these filters.";
    $("records-empty-clear").hidden = total === 0;
    drawThreads();
  }

  /* Bring a cited record into view, clearing filters that hide it. */
  function locate(id) {
    const target = recordNodes.get(id);
    if (!target) return;
    if (target.node.hidden) resetFilters();
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    target.node.setAttribute("tabindex", "-1");
    target.node.addEventListener("blur", () => target.node.removeAttribute("tabindex"), { once: true });
    target.node.focus({ preventScroll: true });
    target.node.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" });
  }

  const citation = (id) => el("button", {
    type: "button", class: "cite", "aria-label": id + ", show source record", onclick: () => locate(id)
  }, id);

  /* ---------- Rendering ---------- */

  /* Links between rules and records. After submission they include the reference. */
  function links() {
    const item = draft();
    if (!item.submitted) {
      return item.findings.map((f) => ({ code: f.code, id: f.evidence_id, kind: "yours" }));
    }
    const result = lastAttempt(item).result;
    return [
      ...result.matched.map((f) => ({ code: f.code, id: f.evidence_id, kind: "matched" })),
      ...result.different.map((f) => ({ code: f.code, id: f.reference_evidence_id, kind: "reference" })),
      ...result.missed.map((f) => ({ code: f.code, id: f.evidence_id, kind: "reference" })),
      ...result.different.map((f) => ({ code: f.code, id: f.submitted_evidence_id, kind: "off" })),
      ...result.unsupported.map((f) => ({ code: f.code, id: f.evidence_id, kind: "off" }))
    ];
  }

  const LINK_TEXT = {
    yours: "Cited for ",
    matched: "You and the reference cite this for ",
    reference: "Reference cites this for ",
    off: "You cited this for "
  };

  function sync() {
    const item = draft();
    const all = links();

    [...$("case-strip").children].forEach((node, i) => {
      const button = node.firstElementChild;
      if (i === index) button.setAttribute("aria-current", "true");
      else button.removeAttribute("aria-current");
      button.querySelector(".case-state").textContent = caseState(work[i]);
    });
    $("previous").disabled = index === 0;
    $("next").disabled = index === cases.length - 1;

    for (const [code, { node, button }] of ruleNodes) {
      const cited = all.filter((l) => l.code === code);
      const armed = pending.code === code;
      const own = item.findings.find((f) => f.code === code);
      const label = armed ? "Choose a record"
        : item.submitted ? (cited.length ? "Cited" : "No citation")
          : own ? own.evidence_id + " cited" : "Cite record";
      button.textContent = label;
      button.setAttribute("aria-label", label + " for " + code);
      button.setAttribute("aria-pressed", String(armed));
      button.disabled = item.submitted;
      node.classList.toggle("is-armed", armed);
      node.classList.toggle("is-cited", cited.length > 0);
    }

    for (const [id, { node, button, notes }] of recordNodes) {
      const cited = all.filter((l) => l.id === id);
      const armed = pending.evidence === id;
      button.setAttribute("aria-label", id + (item.submitted ? "" : ", use as evidence"));
      button.setAttribute("aria-pressed", String(armed));
      button.disabled = item.submitted;
      node.classList.toggle("is-armed", armed);
      node.classList.toggle("is-cited", cited.length > 0);
      node.classList.toggle("is-off", cited.length > 0 && cited.every((l) => l.kind === "off"));
      notes.replaceChildren(...cited.map((l) =>
        el("p", { class: l.kind === "off" ? "is-off" : null }, LINK_TEXT[l.kind],
          el("span", { class: "code" }, l.code))));
    }

    $("records-title").closest("section").classList.toggle("is-choosing", pending.code !== null);
    $("rules-title").closest("section").classList.toggle("is-choosing", pending.evidence !== null);

    syncForm(item);
    syncBar();
    syncScore();
    drawThreads();
  }

  function caseState(item) {
    if (item.submitted) {
      const { exactMatch, decisionMatch } = lastAttempt(item).result;
      return exactMatch ? "Exact match" : decisionMatch ? "Decision only" : "Decision differs";
    }
    return hasDraft(item) ? "Draft" : "Open";
  }

  function syncForm(item) {
    $("review-form").hidden = item.submitted;
    $("result").hidden = !item.submitted;
    $("review-title").hidden = item.submitted;
    if (item.submitted) {
      renderResult(lastAttempt(item));
      return;
    }
    $("result").replaceChildren();

    document.querySelectorAll("#decisions input").forEach((input) => {
      input.checked = input.value === item.decision;
    });
    $("findings-empty").hidden = item.findings.length > 0;
    $("finding-list").replaceChildren(...item.findings.map((f) =>
      el("li", { class: "finding" },
        el("span", { class: "code" }, f.code),
        citation(f.evidence_id),
        el("button", {
          type: "button", class: "button quiet remove",
          "aria-label": "Remove " + f.code + " citing " + f.evidence_id,
          onclick: () => {
            change((d) => { d.findings = d.findings.filter((x) => x.code !== f.code); });
            lastCited = null;
            sync();
            $("undo").focus({ preventScroll: true });
            announce(f.code + " removed.");
          }
        }, "Remove"))));

    const hint = item.decision === "READY" && item.findings.length > 0
      ? "READY goes with an empty findings list."
      : (item.decision === "HOLD" || item.decision === "REVIEW") && item.findings.length === 0
        ? item.decision + " needs at least one finding for an exact match." : "";
    $("hint").textContent = hint;
    $("hint").hidden = hint === "";
    $("undo").setAttribute("aria-disabled", String(item.history.length === 0));
    $("reset-case").setAttribute("aria-disabled", String(!hasDraft(item)));
  }

  function syncBar() {
    const choosing = pending.code !== null || pending.evidence !== null;
    $("bar").hidden = !choosing && lastCited === null;
    $("bar").classList.toggle("is-done", !choosing);
    document.body.classList.toggle("has-bar", !$("bar").hidden);
    $("bar-text").textContent = choosing ? pendingText() : lastCited ? lastCited.text : "";
    $("bar-undo").hidden = choosing;
    $("bar-close").textContent = choosing ? "Cancel" : "Dismiss";
  }

  function totals() {
    const first = work.filter((w) => w.attempts.length > 0).map((w) => w.attempts[0].result);
    return {
      submitted: first.length,
      decision: first.filter((r) => r.decisionMatch).length,
      exact: first.filter((r) => r.exactMatch).length
    };
  }

  function syncScore() {
    const t = totals();
    $("session-score").textContent = t.submitted === 0 ? "No cases submitted yet"
      : "Practice score, first attempts: decision " + t.decision + "/" + t.submitted
        + ", exact " + t.exact + "/" + t.submitted;
  }

  /* ---------- Result ---------- */

  function renderResult(attempt) {
    const { answer, result } = attempt;
    const reference = current().reference;
    const ruleText = new Map(current().rules.map((r) => [r.code, r.text]));
    const rowById = new Map(current().rows.map((r) => [r.id, r]));

    const title = result.exactMatch ? "Exact match"
      : result.decisionMatch ? "Decision match only" : "The decision differs";

    const exactText = result.exactMatch
      ? "The decision and every cited pair agree with the reference."
      : result.findingsMatch
        ? "The findings agree with the reference. An exact match also needs the same decision."
        : result.decisionMatch
          ? "The decision agrees. The cited pairs differ as shown below."
          : "The decision and the cited pairs both differ.";

    const outcome = (name, match, ...text) => el("div", { class: match ? "is-match" : "is-miss" },
      el("dt", {}, name),
      el("dd", {}, el("b", {}, match ? "Match" : "No match"), el("span", {}, ...text)));

    const difference = (label, code, sources, note) => el("li", { class: "difference" },
      el("p", { class: "difference-label" }, label),
      el("p", { class: "code" }, code),
      el("p", { class: "difference-rule" }, ruleText.get(code)),
      el("p", { class: "difference-sources" }, ...sources.map(([name, id]) =>
        el("span", {}, name + " ", citation(id)))),
      note ? el("p", { class: "difference-note" }, note) : null);

    const outside = (id) => {
      const row = rowById.get(id);
      return row && row.entity !== current().subject
        ? id + " belongs to entity " + row.entity + ". This case covers entity " + current().subject + "." : "";
    };

    const differences = [
      ...result.different.map((f) => difference("Different record", f.code,
        [["You cited", f.submitted_evidence_id], ["Reference cites", f.reference_evidence_id]],
        outside(f.submitted_evidence_id))),
      ...result.unsupported.map((f) => difference("Unsupported finding", f.code,
        [["You cited", f.evidence_id]],
        outside(f.evidence_id) || "The reference does not list this rule for the case.")),
      ...result.missed.map((f) => difference("Missed finding", f.code,
        [["Reference cites", f.evidence_id]], ""))
    ];

    const matched = result.matched.map((f) => el("li", { class: "finding" },
      el("span", { class: "code" }, f.code), citation(f.evidence_id)));

    const nodes = [
      el("h2", { id: "result-title", tabindex: "-1" }, title),
      el("p", { class: "result-basis" }, attempt.referenceSeen
        ? "Attempt " + draft().attempts.length + ". Later attempts stay out of the session score."
        : "Practice score for your first attempt."),
      el("dl", { class: "outcomes" },
        outcome("Decision", result.decisionMatch,
          "You chose " + answer.decision + ". The reference is " + reference.decision + "."),
        outcome("Exact match", result.exactMatch, exactText))
    ];
    if (differences.length > 0) {
      nodes.push(el("h3", {}, "Differences"), el("ul", { class: "difference-list" }, ...differences));
    }
    if (matched.length > 0) {
      nodes.push(el("h3", {}, "Matching findings"), el("ul", { class: "finding-list" }, ...matched));
    }
    if (reference.findings.length === 0 && answer.findings.length === 0) {
      nodes.push(el("p", { class: "empty-note" }, "Your findings list and the reference list are both empty."));
    }

    const isLast = index === cases.length - 1;
    nodes.push(el("div", { class: "actions" },
      isLast ? null : el("button", {
        type: "button", class: "button primary", id: "result-next",
        onclick: () => {
          selectCase(index + 1);
          $("case-title").focus({ preventScroll: true });
          $("case-title").scrollIntoView({ block: "start" });
        }
      }, "Next case"),
      el("button", { type: "button", class: "button", id: "try-again", onclick: tryAgain }, "Try again")));

    $("result").replaceChildren(...nodes);
  }

  /* ---------- Citation threads ---------- */

  function drawThreads() {
    const svg = $("threads");
    svg.replaceChildren();
    if (window.getComputedStyle(svg).display === "none") return;
    const box = $("workspace").getBoundingClientRect();
    links().forEach((link, i) => {
      const rule = ruleNodes.get(link.code);
      const record = recordNodes.get(link.id);
      if (!rule || !record || record.node.hidden) return;
      const from = rule.button.getBoundingClientRect();
      const to = record.node.getBoundingClientRect();
      const x1 = from.right - box.left;
      const y1 = from.top + from.height / 2 - box.top;
      const x2 = to.left - box.left - 6;
      const y2 = to.top + to.height / 2 - box.top;
      const lane = x1 + 8 + (i % 4) * 7;
      const r = Math.min(8, Math.abs(y2 - y1) / 2);
      const down = y2 >= y1 ? 1 : -1;
      const d = ["M", x1, y1, "H", lane - r, "Q", lane, y1, lane, y1 + r * down,
        "V", y2 - r * down, "Q", lane, y2, lane + r, y2, "H", x2].join(" ");
      const group = document.createElementNS(SVG, "g");
      group.setAttribute("class", "thread is-" + link.kind);
      const path = document.createElementNS(SVG, "path");
      path.setAttribute("d", d);
      const dot = document.createElementNS(SVG, "circle");
      dot.setAttribute("cx", x2);
      dot.setAttribute("cy", y2);
      dot.setAttribute("r", 4);
      group.append(path, dot);
      svg.append(group);
    });
  }

  /* ---------- Export ---------- */

  function sessionData() {
    const t = totals();
    return {
      format: "quality-record-bench.practice-session",
      version: 1,
      practice_only: true,
      exported_at: new Date().toISOString(),
      practice_score: {
        basis: "first attempt per submitted case",
        cases_available: cases.length,
        cases_submitted: t.submitted,
        decision_matches: t.decision,
        exact_matches: t.exact
      },
      cases: cases.map((item, i) => ({
        case_id: item.id,
        family: item.family,
        draft: hasDraft(work[i])
          ? { decision: work[i].decision, findings: copyFindings(work[i].findings) } : null,
        attempts: work[i].attempts.map((a, n) => ({
          attempt: n + 1,
          submitted_at: a.submittedAt,
          reference_seen_before: a.referenceSeen,
          decision: a.answer.decision,
          findings: copyFindings(a.answer.findings),
          decision_match: a.result.decisionMatch,
          exact_match: a.result.exactMatch,
          differences: {
            different_record: a.result.different.map((f) => ({ ...f })),
            unsupported: copyFindings(a.result.unsupported),
            missed: copyFindings(a.result.missed)
          },
          reference: {
            decision: item.reference.decision,
            findings: copyFindings(item.reference.findings)
          }
        }))
      }))
    };
  }

  function exportSession() {
    const blob = new Blob([JSON.stringify(sessionData(), null, 2) + "\n"], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = el("a", { href: url, download: "qrb-practice-session.json" });
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 10000);
    announce("Session export created.");
  }

  /* ---------- Events ---------- */

  $("case-strip").replaceChildren(...cases.map((item, i) => el("li", {},
    el("button", { type: "button", class: "case-tab", onclick: () => selectCase(i) },
      el("span", { class: "case-number" }, String(i + 1)),
      el("span", { class: "case-family" }, familyName(item.family)),
      el("span", { class: "case-state" })))));

  $("previous").addEventListener("click", () => step(-1, $("previous"), $("next")));
  $("next").addEventListener("click", () => step(1, $("next"), $("previous")));

  $("decisions").addEventListener("change", (event) => {
    const value = event.target.value;
    lastCited = null;
    change((item) => { item.decision = value; });
    sync();
  });
  $("submit").addEventListener("click", submit);
  $("undo").addEventListener("click", undo);
  $("reset-case").addEventListener("click", () => {
    if (!hasDraft(draft())) return;
    change((item) => { item.decision = null; item.findings = []; });
    lastCited = null;
    clearPending();
    sync();
    announce("Case reset. Undo restores your selections.");
  });

  $("filter-text").addEventListener("input", applyFilters);
  $("filter-kind").addEventListener("change", applyFilters);
  $("filter-entity").addEventListener("change", applyFilters);
  $("filter-clear").addEventListener("click", resetFilters);
  $("records-empty-clear").addEventListener("click", () => {
    resetFilters();
    $("filter-text").focus();
  });

  function cancelPending() {
    const origin = pending.origin;
    clearPending();
    lastCited = null;
    sync();
    if (origin && origin.isConnected) origin.focus({ preventScroll: true });
  }
  $("bar-close").addEventListener("click", () => {
    if (lastCited) pending.origin = ruleNodes.get(lastCited.code).button;
    cancelPending();
  });
  $("bar-undo").addEventListener("click", () => {
    const button = ruleNodes.get(lastCited.code).button;
    undo();
    button.focus({ preventScroll: true });
  });

  $("export").addEventListener("click", exportSession);
  $("open-reset").addEventListener("click", () => $("reset-dialog").showModal());
  $("confirm-reset").addEventListener("click", () => {
    $("reset-dialog").close();
    work = cases.map(newWork);
    selectCase(0);
    $("case-title").focus();
    announce("Session reset.");
  });

  function arrowKeys(list, selector) {
    list.addEventListener("keydown", (event) => {
      const moves = { ArrowDown: 1, ArrowUp: -1 };
      if (!(event.key in moves) || !event.target.matches(selector)) return;
      const buttons = [...list.querySelectorAll(selector)].filter((b) => !b.closest("li").hidden);
      const next = buttons[buttons.indexOf(event.target) + moves[event.key]];
      event.preventDefault();
      if (next) next.focus();
    });
  }
  arrowKeys($("rule-list"), ".tab");
  arrowKeys($("record-list"), ".record-id");

  document.addEventListener("keydown", (event) => {
    if (document.querySelector("dialog[open]")) return;
    const typing = event.target instanceof Element && event.target.matches("input[type=search], select");
    if (event.key === "Escape" && !typing && (pending.code !== null || pending.evidence !== null)) {
      cancelPending();
      announce("Citation cancelled.");
    } else if ((event.ctrlKey || event.metaKey) && !event.shiftKey && !event.altKey
      && event.key.toLowerCase() === "z" && !typing) {
      event.preventDefault();
      undo();
    }
  });

  $("app").hidden = false;
  selectCase(0);
  new ResizeObserver(drawThreads).observe($("workspace"));
})();
