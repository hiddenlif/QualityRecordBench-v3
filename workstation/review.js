/* Reads practice cases and compares a review with its reference. No DOM access. */
(function (root) {
  "use strict";

  const DECISIONS = ["READY", "HOLD", "REVIEW"];

  const isObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
  const isLabel = (v) =>
    (typeof v === "string" && v.trim() !== "") || (typeof v === "number" && Number.isFinite(v));
  const pairKey = (f) => JSON.stringify([f.code, f.evidence_id]);

  function need(condition, message) {
    if (!condition) throw new Error(message);
  }

  function readReference(value, codes, ids) {
    need(isObject(value), "the reference is missing");
    need(DECISIONS.includes(value.decision), "the reference decision must be READY, HOLD or REVIEW");
    need(Array.isArray(value.findings), "the reference findings must be a list");
    const seen = new Set();
    const findings = value.findings.map((item) => {
      need(isObject(item) && isLabel(item.code) && isLabel(item.evidence_id),
        "a reference finding needs a code and an evidence_id");
      const finding = { code: String(item.code), evidence_id: String(item.evidence_id) };
      need(codes.has(finding.code), "the reference uses an unknown rule, " + finding.code);
      need(ids.has(finding.evidence_id), "the reference cites an unknown record, " + finding.evidence_id);
      need(!seen.has(pairKey(finding)), "the reference repeats a finding");
      seen.add(pairKey(finding));
      return finding;
    });
    return { decision: value.decision, findings };
  }

  function readCase(entry) {
    need(isObject(entry) && isObject(entry.case), "the case is missing");
    const source = entry.case;
    need(isLabel(source.case_id), "case_id is missing");
    need(isLabel(source.family), "family is missing");
    need(isLabel(source.subject), "subject is missing");
    need(isObject(source.rules) && Object.keys(source.rules).length > 0, "rules are missing");
    need(Array.isArray(source.rows), "rows must be a list");

    const rules = Object.entries(source.rules).map(([code, text]) => {
      need(typeof text === "string" && text.trim() !== "", "rule " + code + " has no text");
      // Improve the practice display without editing any benchmark prompt.
      let label = text.replace(/^Flag a ([aeiou])/i, "Flag an $1");
      if (!label.includes(" precedes ")) label = label.replace(" Days are integers.", "");
      return { code, text: label };
    });

    const ids = new Set();
    const rows = source.rows.map((row, i) => {
      need(isObject(row), "row " + (i + 1) + " is not a record");
      need(isLabel(row.id), "row " + (i + 1) + " has no id");
      need(isLabel(row.entity), "row " + (i + 1) + " has no entity");
      need(isLabel(row.kind), "row " + (i + 1) + " has no kind");
      const id = String(row.id);
      need(!ids.has(id), "record ID " + id + " appears twice");
      ids.add(id);
      return {
        id,
        entity: String(row.entity),
        kind: String(row.kind),
        fields: Object.entries(row).filter(([name]) => !["id", "entity", "kind"].includes(name))
      };
    });

    return {
      id: String(source.case_id),
      family: String(source.family),
      subject: String(source.subject),
      rules,
      rows,
      reference: readReference(entry.reference, new Set(rules.map((r) => r.code)), ids)
    };
  }

  /* Valid entries become cases. Each invalid entry becomes a readable problem. */
  function load(source) {
    const cases = [];
    const problems = [];
    const seen = new Set();
    source.forEach((entry, i) => {
      try {
        const item = readCase(entry);
        need(!seen.has(item.id), "case_id " + item.id + " appears twice");
        seen.add(item.id);
        cases.push(item);
      } catch (error) {
        problems.push("Entry " + (i + 1) + ": " + error.message + ".");
      }
    });
    return { cases, problems };
  }

  /* Exact match requires the same decision and the same set of (code, evidence_id) pairs. */
  function score(reference, answer) {
    const submitted = new Map(answer.findings.map((f) => [pairKey(f), f]));
    const expected = new Map(reference.findings.map((f) => [pairKey(f), f]));
    const matched = [...submitted.values()].filter((f) => expected.has(pairKey(f)));
    const missed = [...expected.values()].filter((f) => !submitted.has(pairKey(f)));
    const different = [];
    const unsupported = [];

    for (const finding of submitted.values()) {
      if (expected.has(pairKey(finding))) continue;
      const at = missed.findIndex((f) => f.code === finding.code);
      if (at === -1) {
        unsupported.push(finding);
      } else {
        const [target] = missed.splice(at, 1);
        different.push({
          code: finding.code,
          submitted_evidence_id: finding.evidence_id,
          reference_evidence_id: target.evidence_id
        });
      }
    }

    const decisionMatch = answer.decision === reference.decision;
    const findingsMatch = different.length + unsupported.length + missed.length === 0;
    return {
      decisionMatch,
      findingsMatch,
      exactMatch: decisionMatch && findingsMatch,
      matched,
      different,
      unsupported,
      missed
    };
  }

  root.QRBReview = Object.freeze({ load, score });
})(window);
