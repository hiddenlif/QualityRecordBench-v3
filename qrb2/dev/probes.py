"""Paired perturbations on development cases, plus a small reliability diagnostic."""
from collections import Counter, defaultdict

from qrb2.grade import score, valid, pairs
from .checker import FIELDS, check
from .data import level


def variants(case):
    rows = case["rows"]
    subject = case["subject"]
    head, kind, flag, unit, limit, allowed, _, _, _, control, trigger, _, _ = FIELDS[case["family"]]
    header = next(r for r in rows if r["kind"] == head and r["entity"] == subject)
    imported = dict(header, entity=1001, id="imported")
    ignored = dict(entity=subject, kind=kind, id="excluded", **{unit: 10000, flag: False})
    exempt = dict(entity=subject, kind=control, id="optional", status="pending", **{trigger: False})
    yield "reverse", dict(case, rows=rows[::-1])
    yield "extra_entity", dict(case, rows=[imported] + rows)
    yield "excluded_detail", dict(case, rows=[ignored] + rows)

    # Model a corrected total plus one exempt pending control.
    total = sum(r[unit] for r in rows if r["kind"] == kind and r["entity"] == subject and r[flag])
    exact = [dict(r, **{limit: total}) if r is header else r for r in rows]
    yield "threshold_tie", dict(case, rows=exact)
    yield "pending_exemption", dict(case, rows=[exempt] + exact)
    breach = total + (1 if 1 in allowed else -1)
    yield "one_unit_breach", dict(case, rows=[dict(r, **{limit: breach}) if r is header else r for r in rows])


def canonical(response):
    return response["decision"], frozenset(pairs(response))


def stress(packs, method):
    counts = defaultdict(Counter)
    for case, key in packs:
        previous = method(case)
        for name, variant in variants(case):
            expected = check(variant)
            current = method(variant)
            if name in ("threshold_tie", "one_unit_breach"):
                codes = {item["code"] for item in key["findings"]}
                code = next(iter(case["rules"]))
                codes.discard(code)
                if name == "one_unit_breach":
                    codes.add(code)
                if codes != {item["code"] for item in expected["findings"]}:
                    raise ValueError("Unexpected boundary behavior")
            elif canonical(expected) != canonical(key):
                raise ValueError(f"Changed reference under {name}")
            counts[name].update(n=1, exact=score(expected, current)["exact"], valid=int(valid(current)),
                                changed=int(canonical(current) != canonical(previous)))
            if name == "threshold_tie":
                previous, key = current, expected
    return dict(counts)


def calibration(packs, method):
    # Fit on seven families, predict exact-match frequency for the eighth.
    outcomes = [(c["family"], level(c), score(key, method(c))["exact"]) for c, key in packs]
    bins = {}
    for difficulty in ["short", "filtered", "mixed", "dense"]:
        subset = [(family, y) for family, group, y in outcomes if group == difficulty]
        hits = Counter()
        for family, y in subset:
            hits[family] += y
        total = sum(hits.values())
        errors = []
        for family, y in subset:
            p = (total - hits[family]) / (len(subset) - 32)
            errors.append((p - y) ** 2)
        bins[difficulty] = dict(n=len(subset), exact=total, brier=sum(errors) / len(subset))
    return dict(by_level=bins, brier=sum(b["brier"] for b in bins.values()) / len(bins))
