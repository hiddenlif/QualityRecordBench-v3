"use strict";

const byId = id => document.getElementById(id);
const checkpoints = [
  "SmolLM2 1.7B", "Qwen2.5 1.5B", "Qwen2.5 3B",
  "Phi-3.5 Mini", "Mistral 7B v0.3", "Qwen2.5 7B"
];
const families = ["Approvals", "Inventory", "Invoices", "Orders", "Receipts", "Revisions", "Support", "Training"];
const levels = ["Short", "Filtered", "Mixed", "Dense"];
const runs = ["Greedy", "Seed 29", "Seed 71"];

function options(id, values, offset = 0) {
  values.forEach((text, index) => byId(id).append(new Option(text, String(index + offset))));
}

function selected(id, index) {
  return byId(id).value === "" || Number(byId(id).value) === index;
}

function element(tag, text, style) {
  const node = document.createElement(tag);
  if (style) node.className = style;
  if (text !== undefined) node.textContent = text;
  return node;
}

function measure(model, indices, run) {
  const [values, changes] = MEASUREMENTS[model];
  const n = indices.length * (indices[0] < 8 ? 4 : 8);
  const totals = Array(7).fill(0);
  const paired = runs.map(() => ({exact: 0, limit: 0}));
  const switches = indices[0] < 8 ? indices.reduce((acc, i) => acc + changes[i], 0) : null;
  for (const i of indices) {
    values[run][i].forEach((count, j) => totals[j] += count);
    values.forEach((records, draw) => {
      const row = records[i];
      paired[draw].exact += row[2];
      paired[draw].limit += row[6];
    });
  }
  const [valid, decision, exact, supported, unsupported, missed, limit] = totals;
  return {name: checkpoints[model], n, valid, decision, exact, supported, unsupported,
          missed, limit, paired, switches};
}

function graph({valid, decision, exact, n}) {
  const track = element("div", undefined, "track");
  track.setAttribute("aria-hidden", "true");
  for (const [count, style] of [[valid, "valid"], [decision, "decision"], [exact, "exact"]]) {
    const bar = element("span", undefined, style);
    bar.style.width = (100 * count / n) + "%";
    track.append(bar);
  }
  return track;
}

function rate(hits, required) {
  if (!required) return "—";
  return (100 * hits / required).toFixed(1) + "%";
}

function cell(text, note) {
  const value = element("span", text);
  value.append(element("small", note));
  return value;
}

function table(id, labels, rows) {
  const table = element("table");
  const header = table.createTHead().insertRow();
  const body = table.createTBody();
  labels.forEach(([name, style]) => {
    const th = element("th", name, style);
    th.scope = "col";
    header.append(th);
  });
  for (const [name, ...values] of rows) {
    const row = body.insertRow();
    const model = element("th", name);
    model.scope = "row";
    row.append(model);
    values.forEach((value, i) => {
      const td = row.insertCell();
      const [text, style] = labels[i+1];
      td.dataset.label = text;
      if (style) td.className = style;
      td.append(value);
    });
  }
  const target = byId(id);
  table.setAttribute("aria-labelledby", target.parentNode.querySelector("h2").id);
  target.replaceChildren(table);
}

function draw() {
  const run = Number(byId("run").value);
  const subset = byId("subset").value;
  const indices = subset === "" ? families.map((_, i) => i) : [Number(subset)];
  const results = checkpoints.flatMap((_, m) => selected("model", m) ? [measure(m, indices, run)] : []);
  const n = results[0].n;
  const best = Math.max(...results.map(r => r.exact));
  byId("maximum").replaceChildren(String(best), element("span", " / " + n));
  byId("max-label").textContent = results.length === 1 ? "Exact answers in view" : "Highest exact count in view";
  byId("scope").textContent = runs[run] + " · " + n + " packages per checkpoint. " +
    (n <= 8 ? "Small subset. A single answer shifts the rate by " + (100/n) + " percentage points." :
      "Each checkpoint uses the same selection.");
  byId("scale").textContent = "Counts out of " + n;
  table("chart", [["Checkpoint"], ["Share of packages", "visual"], ["Valid", "valid"],
    ["Decision", "decision"], ["Exact", "exact"], ["At cap"]], results.map(r =>
    [r.name, graph(r), r.valid, r.decision, r.exact, r.limit]));
  const zero = results.filter(r => r.valid === 0).map(r => r.name);
  const observed = zero.length ? " Zero valid responses for " + zero.join(", ") +
    ". Decision intent is unknown for those outputs." : "";
  byId("interpretation").textContent = "The bars overlap. Exact answers also count toward correct decisions and valid responses." + observed;

  table("citations", [["Checkpoint"], ["Precision"], ["Recall"], ["Supported"],
    ["Unsupported"], ["Missed"]], results.map(r => {
    const predicted = r.supported + r.unsupported;
    const required = r.supported + r.missed;
    return [r.name, cell(rate(r.supported, predicted), r.supported + "/" + predicted + " predicted"),
      cell(rate(r.supported, required), r.supported + "/" + required + " required"),
      r.supported, r.unsupported, r.missed];
  }));
  table("paired", [["Checkpoint"], ...runs.map((name, i) => [name, i === run ? "active" : ""]),
    ["Switches"]], results.map(r =>
    [r.name, ...r.paired.map(v => cell(v.exact + "/" + n, v.limit + " at cap")), r.switches ?? "By family only"]));
}

options("family", families);
options("level", levels, families.length);
options("model", checkpoints);
byId("filters").addEventListener("change", draw);
byId("reset").addEventListener("click", () => {
  document.querySelectorAll("select").forEach(input => input.selectedIndex = 0);
  draw();
});
function theme(dark) {
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  byId("theme").textContent = dark ? "Light mode" : "Dark mode";
}
theme(window.matchMedia("(prefers-color-scheme: dark)").matches);
byId("theme").addEventListener("click", () => theme(document.documentElement.dataset.theme !== "dark"));
draw();
