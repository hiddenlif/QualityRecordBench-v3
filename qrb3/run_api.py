"""Run QualityRecordBench v3 prompts against Anthropic or OpenAI frontier APIs.

Pure standard library (zero external SDK dependencies). Saves replies in the exact
JSONL format consumed by qrb3/analyze.py and qrb3/analyze_frontier.py, with atomic
line-by-line resume and a hard --max-spend-usd circuit breaker.

Example:
  python3 -m qrb3.run_api anthropic claude-sonnet-4-5 claude qrb3/data/test.prompts.jsonl runs/frontier \
      --schema qrb3/data/schema.json --modes raw constrained --max-spend-usd 5.0
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# Conservative per-million-token USD pricing table for live spend guarding (overridable via CLI)
DEFAULT_RATES_PER_M = {
    "anthropic": (3.0, 15.0),
    "openai": (2.5, 10.0),
}

OPENAI_STRICT_UNSUPPORTED = {"minItems", "maxItems", "maxLength", "minLength"}


def load_env_file(path: Path | None) -> None:
    """Optionally load KEY=VALUE pairs from a local gitignored .env file without overriding existing env."""
    if not path or not path.exists():
        return
    for raw in path.read_text(encoding="utf8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def sanitize_openai_strict_schema(obj):
    """Strip JSON Schema keywords rejected by OpenAI strict json_schema mode while keeping all types/enums/required."""
    if isinstance(obj, dict):
        return {k: sanitize_openai_strict_schema(v) for k, v in obj.items() if k not in OPENAI_STRICT_UNSUPPORTED}
    if isinstance(obj, list):
        return [sanitize_openai_strict_schema(x) for x in obj]
    return obj


def _http_post_json(url: str, headers: dict[str, str], body: dict, tries: int = 6, timeout: int = 120) -> dict:
    payload = json.dumps(body).encode("utf8")
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf8", errors="replace")[:400]
            if (e.code < 500 and e.code not in (429, 529)) or attempt == tries - 1:
                raise RuntimeError(f"HTTP {e.code} from {url}: {detail}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries - 1:
                raise
        time.sleep(min(30, 3 * (attempt + 1)))
    raise RuntimeError("Unreachable retry exhaustion")


def parse_openai_response(data: dict) -> dict:
    choice = data["choices"][0]
    msg = choice["message"]
    text = msg.get("content") or ""
    finish = choice.get("finish_reason") or "stop"
    usage = data.get("usage") or {}
    return {
        "text": text,
        "finish": finish,
        "tokens": int(usage.get("completion_tokens", 0)),
        "prompt_tokens": int(usage.get("prompt_tokens", 0)),
        "response_model": data.get("model", ""),
    }


def parse_anthropic_response(data: dict, constrained: bool) -> dict:
    blocks = data.get("content") or []
    text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
    if constrained and not text:
        for b in blocks:
            if b.get("type") == "tool_use" and b.get("name") == "submit_audit":
                text = json.dumps(b.get("input", {}), separators=(",", ":"))
                break
    stop_reason = data.get("stop_reason") or "end_turn"
    finish = "length" if stop_reason == "max_tokens" else "stop"
    usage = data.get("usage") or {}
    return {
        "text": text,
        "finish": finish,
        "tokens": int(usage.get("output_tokens", 0)),
        "prompt_tokens": int(usage.get("input_tokens", 0)),
        "response_model": data.get("model", ""),
    }


def _supports_temperature(provider: str, model: str) -> bool:
    m = model.lower()
    if provider == "anthropic" and any(tag in m for tag in ("-5", "sonnet-5", "opus-5", "haiku-5", "fable-5")):
        return False
    if provider == "openai" and (m.startswith(("o1", "o3", "o4", "gpt-5")) or "-o1" in m):
        return False
    return True


def call_provider(
    provider: str,
    model: str,
    prompt: str,
    mode: str,
    max_tokens: int,
    schema: dict | None,
    api_key: str,
    base_url: str | None = None,
) -> dict:
    if provider == "openai":
        url = (base_url or "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "qrb3-run-api/1",
        }
        body: dict = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_completion_tokens": max_tokens,
        }
        if _supports_temperature(provider, model):
            body["temperature"] = 0
        if mode == "constrained":
            assert schema is not None, "--schema is required for constrained mode"
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "qrb3_audit",
                    "strict": True,
                    "schema": sanitize_openai_strict_schema(schema),
                },
            }
        return parse_openai_response(_http_post_json(url, headers, body))

    if provider == "anthropic":
        url = (base_url or "https://api.anthropic.com/v1").rstrip("/") + "/messages"
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
            "User-Agent": "qrb3-run-api/1",
        }
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
        }
        if _supports_temperature(provider, model):
            body["temperature"] = 0
        if mode == "constrained":
            assert schema is not None, "--schema is required for constrained mode"
            body["output_config"] = {
                "format": {
                    "type": "json_schema",
                    "schema": sanitize_openai_strict_schema(schema),
                }
            }
        return parse_anthropic_response(_http_post_json(url, headers, body), constrained=(mode == "constrained"))

    raise ValueError(f"Unsupported provider: {provider}")


def estimate_cost_usd(prompt_tokens: int, completion_tokens: int, in_rate_per_m: float, out_rate_per_m: float) -> float:
    return (prompt_tokens * in_rate_per_m + completion_tokens * out_rate_per_m) / 1_000_000.0


def load_existing(path: Path) -> tuple[bool, set[tuple[str, int, str]], float]:
    has_meta = False
    done: set[tuple[str, int, str]] = set()
    spent = 0.0
    if not path.exists():
        return has_meta, done, spent
    for line in path.read_text(encoding="utf8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if "meta" in r:
            has_meta = True
            continue
        done.add((r["mode"], int(r["seed"]), r["id"]))
        spent += float(r.get("est_cost_usd", 0.0))
    return has_meta, done, spent


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("provider", choices=["anthropic", "openai"])
    ap.add_argument("model", help="Pinned model ID (e.g., claude-sonnet-4-5-20250929 or gpt-4.1-2025-04-14)")
    ap.add_argument("key", help="Short output key slug (e.g., claude, openai)")
    ap.add_argument("prompts", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--modes", nargs="+", default=["raw", "constrained"], choices=["raw", "constrained"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0])
    ap.add_argument("--schema", type=Path, default=Path("qrb3/data/schema.json"))
    ap.add_argument("--tokens", type=int, default=768)
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--max-spend-usd", type=float, default=5.0)
    ap.add_argument("--in-rate", type=float, default=None, help="Input USD per 1M tokens")
    ap.add_argument("--out-rate", type=float, default=None, help="Output USD per 1M tokens")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--env-file", type=Path, default=None)
    a = ap.parse_args(argv)

    load_env_file(a.env_file)
    env_var = "ANTHROPIC_API_KEY" if a.provider == "anthropic" else "OPENAI_API_KEY"
    api_key = os.environ.get(env_var, "").strip()
    if not api_key:
        raise SystemExit(f"ERROR: {env_var} is not set.")

    in_rate = a.in_rate if a.in_rate is not None else DEFAULT_RATES_PER_M[a.provider][0]
    out_rate = a.out_rate if a.out_rate is not None else DEFAULT_RATES_PER_M[a.provider][1]

    raw_bytes = a.prompts.read_bytes()
    rows = [json.loads(line) for line in raw_bytes.decode("utf8").splitlines() if line.strip()]
    schema = json.loads(a.schema.read_text(encoding="utf8")) if "constrained" in a.modes else None

    a.out.mkdir(parents=True, exist_ok=True)
    out_path = a.out / f"{a.prompts.stem}-{a.key}.jsonl"
    has_meta, done, spent_usd = load_existing(out_path)

    constraint_mech = "anthropic_output_config_json_schema" if a.provider == "anthropic" else "openai_strict_json_schema"
    lock = threading.Lock()
    budget_hit = threading.Event()
    observed_snapshot = {"model": ""}

    def _run_one(mode: str, seed: int, row: dict) -> dict | None:
        if budget_hit.is_set():
            return None
        res = call_provider(
            provider=a.provider,
            model=a.model,
            prompt=row["prompt"],
            mode=mode,
            max_tokens=a.tokens,
            schema=schema,
            api_key=api_key,
            base_url=a.base_url,
        )
        cost = estimate_cost_usd(res["prompt_tokens"], res["tokens"], in_rate, out_rate)
        return {
            "id": row["id"],
            "mode": mode,
            "seed": seed,
            "text": res["text"],
            "finish": res["finish"],
            "tokens": res["tokens"],
            "prompt_tokens": res["prompt_tokens"],
            "prompt_sha": hashlib.sha256(row["prompt"].encode("utf8")).hexdigest(),
            "response_model": res["response_model"],
            "est_cost_usd": round(cost, 6),
        }

    with out_path.open("a", encoding="utf8", newline="\n") as fout:
        if not has_meta:
            meta = {
                "model": a.model,
                "provider": a.provider,
                "constraint_mechanism": constraint_mech,
                "tokens": a.tokens,
                "prompts": hashlib.sha256(raw_bytes).hexdigest(),
                "modes": a.modes,
                "seeds": a.seeds,
                "route": "api",
                "max_spend_usd": a.max_spend_usd,
            }
            fout.write(json.dumps({"meta": meta}) + "\n")
            fout.flush()

        for mode in a.modes:
            for seed in a.seeds:
                pending = [r for r in rows if (mode, seed, r["id"]) not in done]
                if not pending:
                    print(f"[SKIP] {a.key} {mode} seed={seed}: all {len(rows)} rows already complete", flush=True)
                    continue
                t0 = time.time()
                completed = 0
                with ThreadPoolExecutor(max_workers=max(1, a.concurrency)) as pool:
                    futures = [pool.submit(_run_one, mode, seed, r) for r in pending]
                    for fut in as_completed(futures):
                        rec = fut.result()
                        if rec is None:
                            continue
                        with lock:
                            if not observed_snapshot["model"] and rec.get("response_model"):
                                observed_snapshot["model"] = rec["response_model"]
                            spent_usd += rec["est_cost_usd"]
                            fout.write(json.dumps(rec) + "\n")
                            fout.flush()
                            done.add((mode, seed, rec["id"]))
                            completed += 1
                            if spent_usd >= a.max_spend_usd:
                                budget_hit.set()
                print(
                    f"[DONE] {a.key} ({observed_snapshot['model'] or a.model}) {mode} seed={seed}: "
                    f"+{completed} rows ({len(done)} total), est_spend=${spent_usd:.3f}/${a.max_spend_usd:.2f}, "
                    f"{time.time() - t0:.1f}s",
                    flush=True,
                )
                if budget_hit.is_set():
                    print(f"[STOP] Spend cap reached (${spent_usd:.3f} >= ${a.max_spend_usd:.2f}).", flush=True)
                    return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
