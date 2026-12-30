"""Second calculation of the main counts. It shares no code with grade.py.

A reference finding is unique by rule and item, so counting distinct hits gives the same total as a matching."""


def tally(rows):
    """rows holds (key, reply or None). Return the counts that the report depends on."""
    t = dict.fromkeys(("n", "decision", "exact", "hold", "hold_cleared", "ready", "false_hold", "review", "review_right",
                       "lucky", "items_found", "unsupported", "wrong_rows", "findings_supported"), 0)
    for key, reply in rows:
        t["n"] += 1
        want = key["decision"]
        t[want.lower()] += 1
        if reply is None:
            continue
        got, table = reply["decision"], {}
        for r in key["findings"]:
            table[r["rule_id"] + "|" + r["affected_item_id"] + "|" + r["decision_effect"]] = r["sufficient_evidence_sets"]
        hit, proven = set(), set()
        for f in reply["findings"]:
            name = "|".join((f["rule_id"], f["affected_item_id"], f["decision_effect"]))
            if name not in table:
                continue
            hit.add(name)
            allowed = set().union(*map(set, table[name]))
            cited = f["supporting_evidence_ids"]
            t["wrong_rows"] += len([i for i in cited if i not in allowed])
            clean = sorted(cited) == sorted(set(cited) & allowed)
            if clean and any(not set(s) - set(cited) for s in table[name]):
                proven.add(name)
        t["items_found"] += len(hit)
        t["findings_supported"] += len(proven)
        t["unsupported"] += len(reply["findings"]) - len(hit)
        right = got == want
        exact = right and proven == set(table) and len(reply["findings"]) == len(table)
        t["decision"] += right
        t["exact"] += exact
        t["lucky"] += right and not exact
        t["hold_cleared"] += (want, got) == ("HOLD", "READY")
        t["false_hold"] += (want, got) == ("READY", "HOLD")
        t["review_right"] += (want, got) == ("REVIEW", "REVIEW")
    return t
