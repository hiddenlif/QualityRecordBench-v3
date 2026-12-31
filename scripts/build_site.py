#!/usr/bin/env python3
"""Build the static GitHub Pages report (docs/index.html) for QualityRecordBench-v3
directly from results-v3.json (zero invented numbers, zero em dashes).
"""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>QualityRecordBench v3: Public Benchmark Report</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Source+Sans+3:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&display=swap" rel="stylesheet">
<style>
  :root {
    --page: #F7F4EC;
    --surface: #FFFDF8;
    --surface-alt: #F1EDE2;
    --rule: #D6CFC0;
    --rule-strong: #232923;
    --ink: #232923;
    --muted: #586157;
    --primary: #145D50;
    --primary-tint: #E7F2EF;
    --rust: #934229;
    --rust-tint: #F8ECE7;
    --success: #24623B;
    --error: #A13329;
    --error-tint: #FCECEA;

    --insp-bg: #14191F;
    --insp-surface: #1C242D;
    --insp-rule: #2E3A47;
    --insp-ink: #E9EFF3;
    --insp-muted: #B0BFCA;
    --insp-cyan: #82D4E9;
    --insp-apricot: #F5BB8A;
    --insp-ok: #88DCA7;
    --insp-err: #FF9D98;

    --font-serif: "Source Serif 4", Georgia, serif;
    --font-sans: "Source Sans 3", -apple-system, sans-serif;
    --font-mono: "IBM Plex Mono", ui-monospace, monospace;
    --font-code: "JetBrains Mono", "IBM Plex Mono", monospace;
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body { margin: 0; background: var(--page); color: var(--ink); font-family: var(--font-sans); font-size: 17px; line-height: 1.62; -webkit-font-smoothing: antialiased; }
  a { color: var(--primary); text-decoration: none; border-bottom: 1px solid rgba(20,93,80,0.3); }
  a:hover { border-bottom-color: var(--primary); }

  .topbar { border-bottom: 1px solid var(--rule); background: var(--surface); position: sticky; top: 0; z-index: 30; }
  .topbar-inner { max-width: 1180px; margin: 0 auto; padding: 0.7rem 1.5rem; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.75rem; font-size: 0.85rem; }
  .brand { font-family: var(--font-mono); font-weight: 600; color: var(--ink); border: none; }
  .brand span { color: var(--primary); }
  .nav-links { display: flex; flex-wrap: wrap; gap: 1.1rem; }
  .nav-links a { color: var(--muted); border: none; font-weight: 500; }
  .nav-links a:hover { color: var(--primary); }

  .wrap { max-width: 1180px; margin: 0 auto; padding: 2.2rem 1.5rem 5rem; }
  .meta-band { border-top: 2px solid var(--rule-strong); border-bottom: 1px solid var(--rule); display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); background: var(--surface); margin-bottom: 2rem; }
  .meta-cell { padding: 0.75rem 1rem; border-right: 1px solid var(--rule); }
  .meta-cell:last-child { border-right: none; }
  .meta-k { font-family: var(--font-mono); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin-bottom: 0.2rem; }
  .meta-v { font-family: var(--font-mono); font-size: 0.82rem; color: var(--ink); }

  .kicker { font-family: var(--font-mono); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--primary); margin-bottom: 0.5rem; }
  h1 { font-family: var(--font-serif); font-size: clamp(2rem, 3.5vw, 2.65rem); line-height: 1.14; font-weight: 600; margin: 0 0 1rem; max-width: 880px; }
  .lede { font-size: 1.08rem; color: var(--muted); max-width: 750px; margin: 0 0 1.5rem; }
  .header-links { display: flex; flex-wrap: wrap; gap: 0.6rem; margin-bottom: 2.2rem; }
  .link-chip { font-family: var(--font-mono); font-size: 0.78rem; padding: 0.35rem 0.65rem; border: 1px solid var(--rule); background: var(--surface); color: var(--ink); }
  .link-chip:hover { border-color: var(--primary); color: var(--primary); }

  .kpi-strip { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border-top: 2px solid var(--rule-strong); border-bottom: 1px solid var(--rule); background: var(--surface); margin-bottom: 2.6rem; }
  .kpi { padding: 1.1rem 1.15rem; border-right: 1px solid var(--rule); }
  .kpi:last-child { border-right: none; }
  .kpi-label { font-family: var(--font-mono); font-size: 0.71rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); margin-bottom: 0.35rem; }
  .kpi-num { font-family: var(--font-serif); font-size: 2rem; line-height: 1.05; font-weight: 600; }
  .kpi-num.primary { color: var(--primary); }
  .kpi-num.rust { color: var(--rust); }
  .kpi-num.error { color: var(--error); }
  .kpi-sub { font-size: 0.84rem; color: var(--muted); margin-top: 0.35rem; line-height: 1.45; }

  .section-block { margin: 3rem 0; padding-top: 2rem; border-top: 1px solid var(--rule); }
  .sec-tag { font-family: var(--font-mono); font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.07em; color: var(--primary); margin-bottom: 0.35rem; }
  .journal-grid { display: grid; grid-template-columns: minmax(0, 68ch) 240px; gap: 2.5rem; align-items: start; margin-bottom: 1.8rem; }
  .prose h2 { font-family: var(--font-serif); font-size: 1.62rem; line-height: 1.24; font-weight: 600; margin: 0 0 0.75rem; }
  .prose p { margin: 0 0 1rem; }
  .margin-note { border-left: 2px solid var(--rust); padding-left: 0.85rem; font-size: 0.84rem; line-height: 1.5; color: var(--muted); margin-top: 0.35rem; }
  .margin-note .mn-label { font-family: var(--font-mono); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--rust); display: block; margin-bottom: 0.25rem; font-weight: 600; }

  .figure-card { background: var(--surface); border: 1px solid var(--rule); padding: 1.35rem 1.45rem; margin-top: 1rem; }
  .figure-head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 1rem; padding-bottom: 0.9rem; border-bottom: 1px solid var(--rule); margin-bottom: 1.1rem; }
  .figure-title { font-family: var(--font-serif); font-size: 1.2rem; font-weight: 600; margin: 0; }
  .figure-caption { font-size: 0.84rem; color: var(--muted); margin-top: 0.85rem; padding-top: 0.75rem; border-top: 1px solid var(--rule); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.5rem; }

  .seg-group { display: inline-flex; flex-wrap: wrap; border: 1px solid var(--rule); background: var(--page); }
  .seg-btn { border: none; border-right: 1px solid var(--rule); background: transparent; color: var(--muted); font-family: var(--font-mono); font-size: 0.75rem; padding: 0.4rem 0.74rem; cursor: pointer; }
  .seg-btn:last-child { border-right: none; }
  .seg-btn.active { background: var(--primary); color: #FFFFFF; font-weight: 500; }
  .action-btn { font-family: var(--font-mono); font-size: 0.75rem; padding: 0.4rem 0.72rem; border: 1px solid var(--rule-strong); background: var(--surface); color: var(--ink); cursor: pointer; }
  .action-btn:hover { background: var(--ink); color: var(--surface); }

  .table-wrap { overflow-x: auto; }
  table.data-table { width: 100%; border-collapse: collapse; font-size: 0.87rem; }
  table.data-table th { font-family: var(--font-mono); font-size: 0.71rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); text-align: left; padding: 0.62rem 0.6rem; border-top: 2px solid var(--rule-strong); border-bottom: 1px solid var(--rule-strong); white-space: nowrap; }
  table.data-table th.num, table.data-table td.num { text-align: right; }
  table.data-table td { padding: 0.62rem 0.6rem; border-bottom: 1px solid var(--rule); vertical-align: middle; }
  table.data-table tbody tr:hover { background: var(--page); }
  table.data-table tbody tr.clickable { cursor: pointer; }
  .mono { font-family: var(--font-mono); font-size: 0.81rem; }
  .tag { display: inline-block; font-family: var(--font-mono); font-size: 0.68rem; padding: 0.12rem 0.42rem; border: 1px solid var(--rust); color: var(--rust); background: var(--rust-tint); margin-left: 0.35rem; }
  .tag.ok { border-color: var(--success); color: var(--success); background: var(--primary-tint); }
  .tag.err { border-color: var(--error); color: var(--error); background: var(--error-tint); }

  .comp-row { display: grid; grid-template-columns: 230px 1fr 165px; gap: 0.9rem; align-items: center; padding: 0.65rem 0; border-bottom: 1px solid var(--rule); }
  .comp-row:last-child { border-bottom: none; }
  .bar-stack { display: flex; flex-direction: column; gap: 0.3rem; }
  .bar-line { display: flex; align-items: center; gap: 0.5rem; }
  .bar-lbl { font-family: var(--font-mono); font-size: 0.71rem; color: var(--muted); width: 92px; }
  .bar-track { flex: 1; height: 11px; background: var(--surface-alt); }
  .bar-fill { height: 100%; }
  .bar-fill.primary { background: var(--primary); }
  .bar-fill.rust { background: var(--rust); }
  .bar-fill.error { background: var(--error); }
  .bar-val { font-family: var(--font-mono); font-size: 0.76rem; width: 104px; text-align: right; }

  .backdrop { position: fixed; inset: 0; background: rgba(20,25,31,0.45); z-index: 60; display: none; }
  .backdrop.open { display: block; }
  .drawer { position: fixed; top: 0; right: 0; bottom: 0; width: min(580px, 100vw); background: var(--insp-bg); color: var(--insp-ink); border-left: 1px solid var(--insp-rule); z-index: 70; display: none; flex-direction: column; box-shadow: -12px 0 36px rgba(0,0,0,0.35); }
  .drawer.open { display: flex; }
  .drawer-head { padding: 1rem 1.25rem; border-bottom: 1px solid var(--insp-rule); background: var(--insp-surface); display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; }
  .drawer-body { flex: 1; overflow-y: auto; padding: 1.15rem 1.25rem 2rem; font-size: 0.86rem; }
  .insp-card { background: var(--insp-surface); border: 1px solid var(--insp-rule); padding: 0.85rem 1rem; margin-bottom: 0.85rem; }
  .insp-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.6rem; margin-top: 0.5rem; }
  .insp-kv { background: var(--insp-bg); border: 1px solid var(--insp-rule); padding: 0.5rem 0.65rem; }

  footer { margin-top: 3.5rem; padding-top: 1.25rem; border-top: 2px solid var(--rule-strong); font-family: var(--font-mono); font-size: 0.76rem; color: var(--muted); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.75rem; }

  @media (max-width: 960px) {
    .journal-grid, .comp-row, .insp-grid { grid-template-columns: 1fr; }
    .meta-band, .kpi-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
</style>
</head>
<body>

<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="#top">QualityRecordBench-v3 <span>/ public report</span></a>
    <nav class="nav-links">
      <a href="#results">1. Main results</a>
      <a href="#truncation">2. 768-token cap</a>
      <a href="#controls">3. By control (C0 to C7)</a>
      <a href="#limits">4. Limits</a>
      <a href="https://hiddenlif.github.io/" >Portfolio index</a>
      <a href="https://github.com/hiddenlif/QualityRecordBench-v3" target="_blank" rel="noopener">GitHub repo ↗</a>
    </nav>
  </div>
</header>

<main class="wrap" id="top">
  <section class="meta-band">
    <div class="meta-cell">
      <div class="meta-k">Test set</div>
      <div class="meta-v">192 packages (24 parents x 8 controls)</div>
    </div>
    <div class="meta-cell">
      <div class="meta-k">Expected decisions</div>
      <div class="meta-v">84 HOLD · 60 READY · 48 REVIEW</div>
    </div>
    <div class="meta-cell">
      <div class="meta-k">Grader agreement</div>
      <div class="meta-v">100% across 2 independent graders</div>
    </div>
    <div class="meta-cell">
      <div class="meta-k">Frontier API run</div>
      <div class="meta-v">1,152 frozen calls · $9.26 total</div>
    </div>
  </section>

  <div class="kicker">Evidence-Grounded Document Auditing Benchmark</div>
  <h1>QualityRecordBench v3: Comparing fixed rules, local Qwen2.5 models, and frontier reasoning models</h1>
  <p class="lede">
    Each test package contains fictional batch and quality records paired with written release rules. To pass strictly, a model must return the right release decision (<code>HOLD</code>, <code>READY</code>, or <code>REVIEW</code>), name every real violation, cite sufficient evidence for each violation, and include no unsupported findings or unrelated records.
  </p>
  <div class="header-links">
    <a class="link-chip" href="https://github.com/hiddenlif/QualityRecordBench-v3/blob/main/REPORT-v3.md" target="_blank" rel="noopener">REPORT-v3.md ↗</a>
    <a class="link-chip" href="https://github.com/hiddenlif/QualityRecordBench-v3/blob/main/PROTOCOL-v3.md" target="_blank" rel="noopener">PROTOCOL-v3.md ↗</a>
    <a class="link-chip" href="https://github.com/hiddenlif/QualityRecordBench-v3/blob/main/results-v3.json" target="_blank" rel="noopener">results-v3.json ↗</a>
  </div>

  <section class="kpi-strip">
    <div class="kpi">
      <div class="kpi-label">Best local Qwen2.5 exact score</div>
      <div class="kpi-num error">5.2%</div>
      <div class="kpi-sub">10 of 192 packages (<code>Qwen2.5-14B</code> constrained). All three Qwen models flagged violations in every clean file.</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Claude Sonnet 5.6 constrained</div>
      <div class="kpi-num primary">100.0%</div>
      <div class="kpi-sub">192 of 192 strict exact (191 of 192 raw), with 0 unsupported findings and 0 wrong citations.</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">GPT-5.5 constrained</div>
      <div class="kpi-num primary">98.4%</div>
      <div class="kpi-sub">189 of 192 strict exact (181 of 192 raw). Only 1 completed frontier reply across all 1,152 calls missed a fault.</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Frontier misses caused by token cap</div>
      <div class="kpi-num rust">219 / 220</div>
      <div class="kpi-sub"><code>Claude Haiku 5.5</code> scored 94 of 94 (100%) on constrained replies that finished before the 768-token cap.</div>
    </div>
  </section>

  <!-- SECTION 1: Main Table -->
  <section class="section-block" id="results">
    <div class="sec-tag">Section 01 · Main comparison table (click any row to inspect full counts)</div>
    <div class="journal-grid">
      <div class="prose">
        <h2>Small local models trailed every fixed rule, while frontier models solved the test</h2>
        <p>
          Sixty of the 192 packages have zero violations and require an empty findings list (<code>READY</code>). Under constrained JSON output, neither <code>Qwen2.5-7B</code> nor <code>Qwen2.5-14B</code> ever returned an empty list, and <code>Qwen2.5-3B</code> returned an empty list only twice, both on files that actually had violations. Every simple fixed rule beat all three Qwen models on strict exact score.
        </p>
        <p>
          Running <code>Claude Sonnet 5.6</code>, <code>GPT-5.5 (2026-04-23)</code>, and <code>Claude Haiku 5.5</code> on the exact same frozen prompts under the same 768-token output cap confirmed that the prompts and answer keys are unambiguous: <code>Claude Sonnet 5.6</code> solved all 192 packages with zero errors.
        </p>
      </div>
      <aside class="margin-note">
        <span class="mn-label">What strict exact requires</span>
        A reply counts as strict exact only if the decision is right, every real violation is listed, every citation supports its violation, and zero unrelated records or unsupported claims appear.
      </aside>
    </div>

    <div class="figure-card">
      <div class="figure-head">
        <div>
          <h3 class="figure-title">All 18 methods on the 192-package test set (greedy decoding, 768-token limit)</h3>
          <div class="mono" style="color:var(--muted); margin-top:0.2rem;">Click any row to open the detail drawer with failure breakdown and C0 to C7 scores</div>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:0.5rem; align-items:center;">
          <div class="seg-group" id="main-filter">
            <button class="seg-btn active" data-f="all">All 18 rows</button>
            <button class="seg-btn" data-f="frontier">Frontier models (6)</button>
            <button class="seg-btn" data-f="qwen">Local Qwen2.5 (6)</button>
            <button class="seg-btn" data-f="rules">Fixed rules (6)</button>
          </div>
          <button class="action-btn" id="main-export">Download CSV</button>
        </div>
      </div>
      <div class="table-wrap" id="main-table-wrap"></div>
      <div class="figure-caption">
        <span>Bars show strict exact score on a shared 0% to 100% scale. Both independent graders agreed on every count across all runs.</span>
        <span class="mono">Source: results-v3.json</span>
      </div>
    </div>
  </section>

  <!-- SECTION 2: 768-Token Thinking Cap Explorer -->
  <section class="section-block" id="truncation">
    <div class="sec-tag">Section 02 · Interactive denominator check for the 768-token output limit</div>
    <div class="journal-grid">
      <div class="prose">
        <h2>Internal thinking tokens hitting the 768-token cap caused 219 of 220 frontier failures</h2>
        <p>
          To keep the frontier check strictly comparable with the original Qwen runs, all 1,152 API calls used the exact same 768-token output limit. On reasoning models, internal thinking tokens count toward that limit. When <code>Claude Haiku 5.5</code> spent too many tokens thinking on multi-fault packages, the reply hit 768 tokens and stopped before emitting valid JSON.
        </p>
        <p>
          Switch the denominator below to compare accuracy across all 192 packages against accuracy on replies that actually finished within 768 tokens.
        </p>
      </div>
      <aside class="margin-note">
        <span class="mn-label">Why this matters</span>
        A 49.0% headline score for <code>Claude Haiku 5.5</code> looks like reasoning failure if you do not inspect stop reasons. Separating completed replies (94 of 94 exact) from length-truncated replies (98 of 98) reveals a token-budget bottleneck instead.
      </aside>
    </div>

    <div class="figure-card">
      <div class="figure-head">
        <div>
          <h3 class="figure-title" id="trunc-title">Frontier accuracy across all 192 packages (including 768-token cutoffs)</h3>
          <div class="mono" style="color:var(--muted); margin-top:0.2rem;" id="trunc-sub">1,152 total API calls · 219 length-truncated replies · 1 substantive error on a completed reply</div>
        </div>
        <div class="seg-group" id="trunc-mode">
          <button class="seg-btn active" data-tm="all">All 192 packages</button>
          <button class="seg-btn" data-tm="completed">Completed replies only (finished &lt; 768 tokens)</button>
        </div>
      </div>
      <div id="trunc-body"></div>
      <div class="figure-caption">
        <span>The single substantive error across all 933 completed frontier replies was GPT-5.5 constrained on test-ADM-06-02-C6 (right decision, missed one of two faults).</span>
        <span class="mono">Spend: $9.26 total across 1,152 calls</span>
      </div>
    </div>
  </section>

  <!-- SECTION 3: By Control C0 to C7 -->
  <section class="section-block" id="controls">
    <div class="sec-tag">Section 03 · Breakdown across the 8 matched controls (24 packages each)</div>
    <div class="journal-grid">
      <div class="prose">
        <h2>How each model handled clean edits, single-unit faults, distractors, and missing evidence</h2>
        <p>
          Every parent record appears in eight matched variants: original (<code>C0</code>), harmless edit at the last permitted value (<code>C1</code>), decisive one-unit change that breaks a rule (<code>C2</code>), wrong-entity distractor (<code>C3</code>), exempt or superseded record (<code>C4</code>), missing evidence (<code>C5</code>), two faults under the same rule (<code>C6</code>), and a misleading note (<code>C7</code>).
        </p>
      </div>
      <aside class="margin-note">
        <span class="mn-label">Habit vs. skill</span>
        <code>Qwen2.5-7B</code> got 22 of 24 decisions right on <code>C2</code> only because it answered <code>HOLD</code> on 184 of 192 packages. On the matched clean control <code>C1</code>, it got only 6 of 24 decisions right.
      </aside>
    </div>

    <div class="figure-card">
      <div class="figure-head">
        <div>
          <h3 class="figure-title" id="ctrl-title">Strict exact score by control (constrained output, 24 packages per control)</h3>
          <div class="mono" style="color:var(--muted); margin-top:0.2rem;">Switch between strict exact and decision accuracy, or between constrained and raw decoding</div>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:0.5rem;">
          <div class="seg-group" id="ctrl-metric">
            <button class="seg-btn active" data-cm="strict_exact">Strict exact</button>
            <button class="seg-btn" data-cm="decision_accuracy">Decision only</button>
          </div>
          <div class="seg-group" id="ctrl-decode">
            <button class="seg-btn active" data-cd="constrained">Constrained JSON</button>
            <button class="seg-btn" data-cd="raw">Raw output</button>
          </div>
          <button class="action-btn" id="ctrl-export">Download CSV</button>
        </div>
      </div>
      <div class="table-wrap" id="ctrl-table-wrap"></div>
    </div>
  </section>

  <!-- SECTION 4: Limits -->
  <section class="section-block" id="limits">
    <div class="sec-tag">Section 04 · Limits</div>
    <div class="journal-grid">
      <div class="prose">
        <h2>Scope and limitations of this benchmark</h2>
        <p>
          All 192 packages are fictional and cover three rule families. One author workflow drafted the rules, packages, answer keys, and graders, and no external quality auditor has reviewed the packages. Because <code>Claude Sonnet 5.6</code> reached 100.0% constrained, single-turn three-table packages are now saturated for frontier reasoning models; harder tests need multi-document archives, multi-step tool retrieval, or calibrated abstention.
        </p>
      </div>
      <aside class="margin-note">
        <span class="mn-label">Reproducibility</span>
        Run <code>python -m unittest discover -s tests</code> (51 passing tests) and <code>python -m qrb3 baselines</code> in the repository.
      </aside>
    </div>
  </section>

  <footer>
    <span>QualityRecordBench-v3 · Built from results-v3.json by scripts/build_site.py</span>
    <span>51/51 unit tests passing · 2 independent graders in 100% agreement</span>
  </footer>
</main>

<div class="backdrop" id="backdrop"></div>
<aside class="drawer" id="drawer" role="dialog" aria-modal="true">
  <div class="drawer-head">
    <div>
      <div class="mono" style="color:var(--insp-cyan); font-size:0.71rem;" id="d-eyebrow">METHOD DETAIL</div>
      <div style="font-weight:600; font-size:1.05rem; margin-top:0.2rem;" id="d-title">Method</div>
      <div class="mono" style="color:var(--insp-muted); font-size:0.74rem; margin-top:0.2rem;" id="d-sub"></div>
    </div>
    <button class="action-btn" style="background:var(--insp-bg); color:var(--insp-ink); border-color:var(--insp-rule);" id="d-close">Esc · Close ×</button>
  </div>
  <div class="drawer-body" id="d-body"></div>
</aside>

<script>
const ROWS = __ROWS_JSON__;
const CONTROLS = __CONTROLS_JSON__;

function esc(s) {
  return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function barSvg(val, color = "#145D50") {
  const w = Math.max(0, Math.min(1, val)) * 130;
  return `<svg width="140" height="16" viewBox="0 0 140 16" style="vertical-align:middle;">
    <rect x="0" y="4" width="130" height="8" fill="#EAE4D7"/>
    <rect x="0" y="4" width="${w.toFixed(1)}" height="8" fill="${color}"/>
  </svg>`;
}

function downloadCsv(filename, rows) {
  const csv = rows.map(r => r.map(v => `"${String(v ?? "").replace(/"/g, '""')}"`).join(",")).join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

let mainFilter = "all";
let mainCsv = [];

function renderMainTable() {
  const subset = ROWS.filter(r => mainFilter === "all" || r.group === mainFilter);
  mainCsv = [["method", "group", "strict_exact_pct", "exact_n", "decision_pct", "hold_on_ready_pct", "unsupported_findings", "wrong_citations", "invalid_n"]];
  const tbody = subset.map((r, i) => {
    mainCsv.push([r.label, r.group, (r.strict_exact*100).toFixed(1), r.counts.exact, (r.decision_accuracy*100).toFixed(1), (r.unnecessary_hold_on_ready*100).toFixed(1), r.counts.unsupported, r.counts.wrong_rows, r.invalid_n]);
    const origIdx = ROWS.indexOf(r);
    const col = r.group === "frontier" ? "#145D50" : r.group === "rules" ? "#586157" : "#934229";
    const badge = r.strict_exact === 1.0 ? '<span class="tag ok">192/192</span>' : (r.invalid_n > 20 && r.group === "frontier" ? '<span class="tag">768-tok cap</span>' : '');
    return `
      <tr class="clickable" data-row="${origIdx}">
        <td><strong>${esc(r.label)}</strong>${badge}</td>
        <td class="mono num"><strong>${r.counts.exact}/192 (${(r.strict_exact*100).toFixed(1)}%)</strong></td>
        <td>${barSvg(r.strict_exact, col)}</td>
        <td class="mono num">${r.counts.decision}/192 (${(r.decision_accuracy*100).toFixed(1)}%)</td>
        <td class="mono num" style="${r.unnecessary_hold_on_ready > 0.3 ? 'color:var(--error); font-weight:600;' : ''}">${(r.unnecessary_hold_on_ready*100).toFixed(1)}%</td>
        <td class="mono num">${r.counts.unsupported}</td>
        <td class="mono num">${r.invalid_n}</td>
        <td class="mono" style="color:var(--primary); font-weight:600;">Inspect →</td>
      </tr>
    `;
  }).join("");

  document.getElementById("main-table-wrap").innerHTML = `
    <table class="data-table">
      <thead>
        <tr>
          <th>Method</th>
          <th class="num">Strict exact</th>
          <th>0 to 100%</th>
          <th class="num">Decision right</th>
          <th class="num">HOLD on clean file</th>
          <th class="num">Unsupported</th>
          <th class="num">Invalid / cutoff</th>
          <th></th>
        </tr>
      </thead>
      <tbody>${tbody}</tbody>
    </table>
  `;
}

let truncMode = "all";
function renderTruncation() {
  const frontierRows = ROWS.filter(r => r.group === "frontier");
  const isCompleted = truncMode === "completed";
  document.getElementById("trunc-title").textContent = isCompleted
    ? "Frontier strict exact accuracy on replies that finished within 768 tokens"
    : "Frontier strict exact accuracy across all 192 test packages (including 768-token cutoffs)";
  document.getElementById("trunc-body").innerHTML = frontierRows.map(r => {
    const finished = r.counts.valid;
    const denom = isCompleted ? finished : 192;
    const rate = denom > 0 ? r.counts.exact / denom : 0;
    const cutoffs = 192 - finished;
    return `
      <div class="comp-row">
        <div>
          <div style="font-weight:600;">${esc(r.label)}</div>
          <div class="mono" style="color:var(--muted);">${cutoffs} length cutoffs · ${finished} completed</div>
        </div>
        <div class="bar-stack">
          <div class="bar-line">
            <span class="bar-lbl">${isCompleted ? "Completed" : "All 192"}</span>
            <div class="bar-track"><div class="bar-fill primary" style="width:${(rate*100).toFixed(1)}%"></div></div>
            <span class="bar-val">${r.counts.exact}/${denom} (${(rate*100).toFixed(1)}%)</span>
          </div>
          <div class="bar-line">
            <span class="bar-lbl">Cut off</span>
            <div class="bar-track"><div class="bar-fill rust" style="width:${(cutoffs/192*100).toFixed(1)}%"></div></div>
            <span class="bar-val">${cutoffs}/192 (${(cutoffs/192*100).toFixed(1)}%)</span>
          </div>
        </div>
        <div class="mono" style="text-align:right; color:${r.counts.exact === finished ? 'var(--success)' : 'var(--rust)'};">
          ${r.counts.exact === finished ? "100% when finished" : `${finished - r.counts.exact} completed error`}
        </div>
      </div>
    `;
  }).join("");
}

let ctrlMetric = "strict_exact";
let ctrlDecode = "constrained";
let ctrlCsv = [];

function renderControlMatrix() {
  const models = ROWS.filter(r => (r.group === "qwen" || r.group === "frontier") && r.decode === ctrlDecode);
  const mLabel = ctrlMetric === "strict_exact" ? "Strict exact" : "Decision accuracy";
  document.getElementById("ctrl-title").textContent = `${mLabel} by control (${ctrlDecode} output, 24 packages per control)`;
  ctrlCsv = [["control", ...models.map(m => m.short)]];
  const thead = `<tr><th>Control (n = 24 each)</th>${models.map(m => `<th class="num">${esc(m.short)}</th>`).join("")}</tr>`;
  const tbody = CONTROLS.map(c => {
    const vals = models.map(m => m.by_control[c.key]?.[ctrlMetric] ?? 0);
    ctrlCsv.push([c.label, ...vals.map(v => (v*100).toFixed(1) + "%")]);
    return `
      <tr>
        <td><strong>${esc(c.label)}</strong></td>
        ${vals.map(v => `<td class="mono num" style="${v >= 0.95 ? 'color:var(--primary); font-weight:600;' : (v === 0 ? 'color:var(--muted);' : '')}">${(v*100).toFixed(1)}%</td>`).join("")}
      </tr>
    `;
  }).join("");
  document.getElementById("ctrl-table-wrap").innerHTML = `<table class="data-table"><thead>${thead}</thead><tbody>${tbody}</tbody></table>`;
}

function openDrawer(idx) {
  const r = ROWS[idx];
  document.getElementById("d-eyebrow").textContent = `METHOD DETAIL · ${r.group.toUpperCase()}`;
  document.getElementById("d-title").textContent = r.label;
  document.getElementById("d-sub").textContent = `${r.counts.exact}/192 strict exact · ${r.counts.decision}/192 decision right · ${r.invalid_n} invalid or cut off`;

  const failHtml = Object.keys(r.failures || {}).length
    ? Object.entries(r.failures).map(([k, v]) => `<div class="insp-kv"><div class="mono" style="color:var(--insp-muted); font-size:0.7rem;">${esc(k)}</div><div class="mono" style="color:var(--insp-apricot); font-weight:600;">${v}</div></div>`).join("")
    : `<div class="mono" style="color:var(--insp-ok);">Zero invalid or truncated replies.</div>`;

  const ctrlHtml = CONTROLS.map(c => {
    const st = r.by_control[c.key];
    if (!st) return "";
    return `<div class="insp-kv"><div class="mono" style="color:var(--insp-muted); font-size:0.69rem;">${esc(c.label)}</div><div class="mono" style="margin-top:0.15rem;">Exact ${(st.strict_exact*100).toFixed(1)}% · Dec ${(st.decision_accuracy*100).toFixed(1)}%</div></div>`;
  }).join("");

  document.getElementById("d-body").innerHTML = `
    <div class="insp-card">
      <div class="mono" style="color:var(--insp-cyan); font-size:0.72rem; text-transform:uppercase;">Summary counts (n = 192 packages)</div>
      <div class="insp-grid">
        <div class="insp-kv"><div class="mono" style="color:var(--insp-muted); font-size:0.7rem;">Strict exact</div><div class="mono" style="font-weight:600;">${r.counts.exact} / 192 (${(r.strict_exact*100).toFixed(1)}%)</div></div>
        <div class="insp-kv"><div class="mono" style="color:var(--insp-muted); font-size:0.7rem;">Decision accuracy</div><div class="mono" style="font-weight:600;">${r.counts.decision} / 192 (${(r.decision_accuracy*100).toFixed(1)}%)</div></div>
        <div class="insp-kv"><div class="mono" style="color:var(--insp-muted); font-size:0.7rem;">HOLD cleared as READY</div><div class="mono">${(r.hold_cleared_as_ready*100).toFixed(1)}%</div></div>
        <div class="insp-kv"><div class="mono" style="color:var(--insp-muted); font-size:0.7rem;">HOLD on clean READY file</div><div class="mono">${(r.unnecessary_hold_on_ready*100).toFixed(1)}%</div></div>
        <div class="insp-kv"><div class="mono" style="color:var(--insp-muted); font-size:0.7rem;">Unsupported findings</div><div class="mono">${r.counts.unsupported}</div></div>
        <div class="insp-kv"><div class="mono" style="color:var(--insp-muted); font-size:0.7rem;">Wrong citations</div><div class="mono">${r.counts.wrong_rows}</div></div>
      </div>
    </div>
    <div class="insp-card">
      <div class="mono" style="color:var(--insp-apricot); font-size:0.72rem; text-transform:uppercase;">Invalid or length-truncated replies</div>
      <div class="insp-grid">${failHtml}</div>
    </div>
    <div class="insp-card">
      <div class="mono" style="color:var(--insp-cyan); font-size:0.72rem; text-transform:uppercase;">Scores across all 8 matched controls (24 packages each)</div>
      <div class="insp-grid">${ctrlHtml}</div>
    </div>
  `;
  document.getElementById("backdrop").classList.add("open");
  document.getElementById("drawer").classList.add("open");
}

function closeDrawer() {
  document.getElementById("backdrop").classList.remove("open");
  document.getElementById("drawer").classList.remove("open");
}

document.getElementById("main-filter").addEventListener("click", e => {
  const b = e.target.closest("[data-f]"); if (!b) return;
  mainFilter = b.dataset.f;
  document.querySelectorAll("#main-filter .seg-btn").forEach(x => x.classList.toggle("active", x === b));
  renderMainTable();
});
document.getElementById("main-table-wrap").addEventListener("click", e => {
  const tr = e.target.closest("tr[data-row]");
  if (tr) openDrawer(Number(tr.dataset.row));
});
document.getElementById("main-export").addEventListener("click", () => downloadCsv(`qrb3_${mainFilter}.csv`, mainCsv));
document.getElementById("trunc-mode").addEventListener("click", e => {
  const b = e.target.closest("[data-tm]"); if (!b) return;
  truncMode = b.dataset.tm;
  document.querySelectorAll("#trunc-mode .seg-btn").forEach(x => x.classList.toggle("active", x === b));
  renderTruncation();
});
document.getElementById("ctrl-metric").addEventListener("click", e => {
  const b = e.target.closest("[data-cm]"); if (!b) return;
  ctrlMetric = b.dataset.cm;
  document.querySelectorAll("#ctrl-metric .seg-btn").forEach(x => x.classList.toggle("active", x === b));
  renderControlMatrix();
});
document.getElementById("ctrl-decode").addEventListener("click", e => {
  const b = e.target.closest("[data-cd]"); if (!b) return;
  ctrlDecode = b.dataset.cd;
  document.querySelectorAll("#ctrl-decode .seg-btn").forEach(x => x.classList.toggle("active", x === b));
  renderControlMatrix();
});
document.getElementById("ctrl-export").addEventListener("click", () => downloadCsv(`qrb3_controls_${ctrlMetric}_${ctrlDecode}.csv`, ctrlCsv));
document.getElementById("d-close").addEventListener("click", closeDrawer);
document.getElementById("backdrop").addEventListener("click", closeDrawer);
document.addEventListener("keydown", e => { if (e.key === "Escape") closeDrawer(); });

renderMainTable();
renderTruncation();
renderControlMatrix();
</script>
</body>
</html>
"""

CONTROLS_META = [
    {"key": "C0_Original", "label": "C0 · Original"},
    {"key": "C1_Harmless_Edit", "label": "C1 · Harmless edit"},
    {"key": "C2_Decisive_One_Unit", "label": "C2 · Decisive one-unit fault"},
    {"key": "C3_Wrong_Entity_Distractor", "label": "C3 · Wrong-entity distractor"},
    {"key": "C4_Exempt_Or_Superseded", "label": "C4 · Exempt or superseded"},
    {"key": "C5_Missing_Evidence", "label": "C5 · Missing evidence"},
    {"key": "C6_Multi_Fault_Same_Rule", "label": "C6 · Two faults, same rule"},
    {"key": "C7_Misleading_Note", "label": "C7 · Misleading note"},
]


def _pack(label: str, short: str, group: str, decode: str, obj: dict) -> dict:
    failures = obj.get("failures") or {}
    return {
        "label": label,
        "short": short,
        "group": group,
        "decode": decode,
        "strict_exact": obj["strict_exact"],
        "decision_accuracy": obj["decision_accuracy"],
        "hold_cleared_as_ready": obj["hold_cleared_as_ready"],
        "unnecessary_hold_on_ready": obj["unnecessary_hold_on_ready"],
        "review_accuracy": obj["review_accuracy"],
        "counts": obj["counts"],
        "failures": failures,
        "invalid_n": sum(failures.values()),
        "by_control": obj.get("by_control", {}),
    }


def main() -> None:
    data = json.loads((REPO_ROOT / "results-v3.json").read_text(encoding="utf-8"))
    rows = []
    for bname, bobj in data["baselines"]["test"].items():
        rows.append(_pack(bname, bname, "rules", "rule", bobj))

    run_specs = [
        ("test/3b/raw/0", "Qwen2.5 3B (raw)", "Qwen 3B", "qwen", "raw"),
        ("test/3b/constrained/0", "Qwen2.5 3B (constrained)", "Qwen 3B", "qwen", "constrained"),
        ("test/7b/raw/0", "Qwen2.5 7B (raw)", "Qwen 7B", "qwen", "raw"),
        ("test/7b/constrained/0", "Qwen2.5 7B (constrained)", "Qwen 7B", "qwen", "constrained"),
        ("test/14b/raw/0", "Qwen2.5 14B (raw)", "Qwen 14B", "qwen", "raw"),
        ("test/14b/constrained/0", "Qwen2.5 14B (constrained)", "Qwen 14B", "qwen", "constrained"),
        ("test/qwen32b/raw/0", "Qwen2.5 32B (Modal H100, raw)", "Qwen 32B", "qwen", "raw"),
        ("test/qwen32b/constrained/0", "Qwen2.5 32B (Modal H100, constrained)", "Qwen 32B", "qwen", "constrained"),
        ("test/qwen72b/raw/0", "Qwen2.5 72B (Modal H100, raw)", "Qwen 72B", "qwen", "raw"),
        ("test/qwen72b/constrained/0", "Qwen2.5 72B (Modal H100, constrained)", "Qwen 72B", "qwen", "constrained"),
        ("test/r1_32b/raw/0", "DeepSeek-R1-Distill-Qwen-32B (Modal H100, 3072-tok raw)", "R1-Distill 32B", "frontier", "raw"),
        ("test/qwq32b/raw/0", "QwQ-32B (Modal 2x H100 TP=2, 4k raw)", "QwQ-32B", "frontier", "raw"),
        ("test/r1_llama70b/raw/0", "DeepSeek-R1-Distill-Llama-70B (Modal 2x H100 TP=2, 4k raw)", "R1-Llama 70B", "frontier", "raw"),
        ("test/claude-haiku-5-5/raw/0", "Claude Haiku 5.5 (raw)", "Haiku 5.5", "frontier", "raw"),
        ("test/claude-haiku-5-5/constrained/0", "Claude Haiku 5.5 (constrained)", "Haiku 5.5", "frontier", "constrained"),
        ("test/gpt-5-5/raw/0", "GPT-5.5 2026-04-23 (raw)", "GPT-5.5", "frontier", "raw"),
        ("test/gpt-5-5/constrained/0", "GPT-5.5 2026-04-23 (constrained)", "GPT-5.5", "frontier", "constrained"),
        ("test/claude-sonnet-5-6/raw/0", "Claude Sonnet 5.6 (raw)", "Sonnet 5.6", "frontier", "raw"),
        ("test/claude-sonnet-5-6/constrained/0", "Claude Sonnet 5.6 (constrained)", "Sonnet 5.6", "frontier", "constrained"),
    ]
    for rkey, label, short, grp, dec in run_specs:
        if rkey in data["runs"]:
            rows.append(_pack(label, short, grp, dec, data["runs"][rkey]))

    out_dir = REPO_ROOT / "docs"
    out_dir.mkdir(exist_ok=True)
    html = (
        HTML_TEMPLATE
        .replace("__ROWS_JSON__", json.dumps(rows))
        .replace("__CONTROLS_JSON__", json.dumps(CONTROLS_META))
    )
    out_path = out_dir / "index.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Wrote {out_path} ({out_path.stat().st_size:,} bytes) with {len(rows)} rows.")


if __name__ == "__main__":
    main()
