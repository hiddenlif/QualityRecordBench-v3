"""Unit tests for qrb3.run_api and qrb3.analyze_frontier (pure offline, zero API spend)."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from qrb3 import analyze, analyze_frontier, reference, run_api, serialize
from qrb3.__main__ import load


class TestQRB3FrontierAPI(unittest.TestCase):
    def test_sanitize_openai_strict_schema_preserves_structure(self):
        schema = json.loads(Path("qrb3/data/schema.json").read_text(encoding="utf8"))
        clean = run_api.sanitize_openai_strict_schema(schema)
        self.assertEqual(clean["additionalProperties"], False)
        self.assertEqual(clean["required"], ["decision", "findings"])
        self.assertNotIn("maxItems", clean["properties"]["findings"])
        item_props = clean["properties"]["findings"]["items"]["properties"]
        self.assertNotIn("maxLength", item_props["affected_item_id"])
        self.assertNotIn("minItems", item_props["supporting_evidence_ids"])
        self.assertEqual(item_props["decision_effect"]["enum"], ["REVIEW", "HOLD"])

    def test_parse_anthropic_constrained_and_raw(self):
        raw_resp = {
            "model": "claude-sonnet-4-5-20250929",
            "stop_reason": "end_turn",
            "content": [{"type": "text", "text": '{"decision":"READY","findings":[]}'}],
            "usage": {"input_tokens": 900, "output_tokens": 25},
        }
        p_raw = run_api.parse_anthropic_response(raw_resp, constrained=False)
        self.assertEqual(p_raw["finish"], "stop")
        self.assertEqual(p_raw["text"], '{"decision":"READY","findings":[]}')
        self.assertEqual(p_raw["response_model"], "claude-sonnet-4-5-20250929")

        tool_resp = {
            "model": "claude-sonnet-4-5-20250929",
            "stop_reason": "tool_use",
            "content": [{"type": "tool_use", "name": "submit_audit", "input": {"decision": "READY", "findings": []}}],
            "usage": {"input_tokens": 950, "output_tokens": 40},
        }
        p_con = run_api.parse_anthropic_response(tool_resp, constrained=True)
        self.assertEqual(p_con["finish"], "stop")
        self.assertEqual(json.loads(p_con["text"]), {"decision": "READY", "findings": []})

    def test_parse_openai_response(self):
        resp = {
            "model": "gpt-4.1-2025-04-14",
            "choices": [{"finish_reason": "length", "message": {"content": '{"decision":'}}],
            "usage": {"prompt_tokens": 800, "completion_tokens": 768},
        }
        p = run_api.parse_openai_response(resp)
        self.assertEqual(p["finish"], "length")
        self.assertEqual(p["tokens"], 768)
        self.assertEqual(p["response_model"], "gpt-4.1-2025-04-14")

    def test_frontier_analyzer_matches_oracle_dual_graders(self):
        rows = load("test")
        parents = sorted({r["parent_id"] for r in rows})
        samples = analyze.draws(parents)[:200]
        oracle_fn = reference.BASELINES["Full policy oracle"]
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "test.prompts-mock.jsonl"
            lines = [json.dumps({"meta": {"model": "mock-frontier", "route": "api"}})]
            for mode in ("raw", "constrained"):
                for r in rows:
                    prompt = serialize.prompt(r["package"])
                    ans = oracle_fn(r["package"])
                    lines.append(json.dumps({
                        "id": r["case_id"],
                        "mode": mode,
                        "seed": 0,
                        "text": json.dumps(ans),
                        "finish": "stop",
                        "tokens": 50,
                        "prompt_tokens": 800,
                        "prompt_sha": hashlib.sha256(prompt.encode("utf8")).hexdigest(),
                        "response_model": "mock-frontier-2026",
                        "est_cost_usd": 0.002,
                    }))
            p.write_text("\n".join(lines) + "\n", encoding="utf8")
            meta, runs_out, _ = analyze_frontier.score_frontier_file(rows, p, samples)
            self.assertEqual(runs_out["raw"]["strict_exact"], 1.0)
            self.assertEqual(runs_out["constrained"]["strict_exact"], 1.0)
            self.assertEqual(meta[0]["observed_snapshots"], ["mock-frontier-2026"])


if __name__ == "__main__":
    unittest.main()
