"""Evaluate visible records using explicit package policies."""
import calendar
import re
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from itertools import groupby, permutations
from statistics import median

from .catalog import INDEX

LOCAL = {"month_end", "rounding", "tiers", "exclusive", "checksum", "grammar"}


def wrong(case, header, grouped):
    """Determine whether a cited package violates its stated policy."""
    match case["code"]:
        case "duplicate":
            return any(row["ref"] == header["ref"] for row in grouped["registration"])
        case "orphan":
            return header["desk"] not in {row["number"] for row in grouped["desk"]}
        case "cycle":
            pending = [header["recipient"]]
            seen = set()
            while pending:
                current = pending.pop()
                if current == header["sender"]:
                    return True
                if current not in seen:
                    seen.add(current)
                    pending.extend(r["target"] for r in grouped["link"] if r["source"] == current)
            return False
        case "route":
            distances = {header["origin"]: 0}
            for _ in grouped["leg"]:
                for leg in grouped["leg"]:
                    start, end = leg["start"], leg["end"]
                    if start in distances:
                        distances[end] = min(distances.get(end, float("inf")), distances[start] + leg["minutes"])
            return distances.get(header["destination"], float("inf")) > header["budget"]
        case "separation":
            duties = defaultdict(set)
            for r in grouped["duty"]:
                duties[r["person"]].add(r["duty"])
            return any({"requester", "reviewer"} <= assigned for assigned in duties.values())
        case "matching":
            shifts = grouped["shift"]
            people = {p for r in shifts for p in r["candidates"]}
            return not any(all(p in shift["candidates"] for p, shift in zip(plan, shifts))
                           for plan in permutations(people, len(shifts)))
        case "coverage":
            needed = set(range(header["first"], header["last"] + 1))
            for period in grouped["period"]:
                needed.difference_update(range(period["start"], period["end"] + 1))
            return bool(needed)
        case "capacity":
            changes = Counter()
            for reservation in grouped["reservation"]:
                changes[reservation["start"]] += 1
                changes[reservation["end"]] -= 1
            used = 0
            for day in sorted(changes):
                used += changes[day]
                if used > header["seats"]:
                    return True
            return False
        case "handover":
            closing, = grouped["closing"]
            return header["opening"] - closing["amount"] != sum(r["amount"] for r in grouped["adjustment"])
        case "transition":
            states = [r["state"] for r in sorted(grouped["event"], key=lambda r: r["step"])]
            allowed = {"draft": {"filed"}, "filed": {"paid", "returned"}, "returned": {"draft"}}
            return states[0] != "draft" or any(y not in allowed.get(x, ()) for x, y in zip(states, states[1:]))
        case "precedence":
            days = {r["name"]: r["day"] for r in grouped["task"]}
            return any(days[r["first"]] >= days[r["second"]] for r in grouped["prerequisite"])
        case "business":
            holidays = {r["day"] for r in grouped["holiday"]}
            days = range(header["notice"] + 1, header["filed"] + 1)
            return sum(day % 7 < 5 and day not in holidays for day in days) > 3
        case "month_end":
            start = date.fromisoformat(header["start"])
            year = start.year + int(start.month == 12)
            month = start.month % 12 + 1
            return date(year, month, calendar.monthrange(year, month)[1]).isoformat() != header["due"]
        case "rounding":
            tax = Decimal(header["base"]) * header["rate"] / 100
            return tax.quantize(Decimal("1"), rounding=ROUND_HALF_UP) != header["cents"]
        case "tiers":
            width, units = header["block"], header["units"]
            due = units + min(width, units) + min(width * 2, units)
            return due != header["charge"]
        case "share":
            amounts = Counter()
            for holding in grouped["holding"]:
                amounts[holding["owner"]] += holding["units"]
            return 2 * max(amounts.values()) > amounts.total()
        case "rolling":
            spends = grouped["spend"]
            return any(sum(r["credits"] for r in spends if start <= r["day"] < start + 3) > header["cap"]
                       for start in {s["day"] for s in spends})
        case "overdraft":
            balance = header["opening"]
            for r in sorted(grouped["movement"], key=lambda r: r["step"]):
                balance += r["amount"]
                if balance < 0:
                    return True
            return False
        case "asof":
            prices = {r["effective"]: r["cents"] for r in grouped["price"] if r["effective"] <= header["day"]}
            return not prices or prices[max(prices)] != header["cents"]
        case "weighted":
            votes = grouped["ballot"]
            return sum((r["score"] - header["score"]) * r["votes"] for r in votes) != 0
        case "median":
            return median(r["score"] for r in grouped["response"]) != header["score"]
        case "remainder":
            quotas = grouped["quota"]
            weights = sum(r["weight"] for r in quotas)
            shares = {r["account"]: Fraction(header["budget"] * r["weight"], weights) for r in quotas}
            extra = header["budget"] - sum(map(int, shares.values()))
            winners = sorted(shares, key=lambda k: (-(shares[k] % 1), k))[:extra]
            return any(r["awarded"] != int(shares[r["account"]]) + int(r["account"] in winners) for r in quotas)
        case "conservation":
            return (sum(r["amount"] for r in grouped["send"]) - header["fee"]
                    != sum(r["amount"] for r in grouped["receipt"]))
        case "exclusive":
            return header["receipt"] == header["declaration"]
        case "quorum":
            return len({r["person"] for r in grouped["vote"] if r["yes"]}) < 2
        case "checksum":
            total = sum(i * int(value) for i, value in enumerate(header["digits"], start=1))
            return total % 10 != header["check"]
        case "grammar":
            value = header["mailbox"]
            return re.fullmatch(r"[A-Z]{2}-[0-9]{3}", value) is None or value.endswith("000")
        case "streak":
            calls = sorted(grouped["call"], key=lambda r: r["step"])
            return any(missed and len(list(run)) >= 3 for missed, run in groupby(calls, key=lambda r: r["missed"]))
        case "override":
            actions = {(r["scope"], r["action"]) for r in grouped["directive"]}
            for option in [("person", "deny"), ("person", "allow"), ("team", "deny"), ("team", "allow")]:
                if option in actions:
                    return header["permitted"] != (option[1] == "allow")
            return header["permitted"]
        case "revision":
            ordered = sorted(grouped["version"], key=lambda r: r["number"])
            return any(r["number"] != i or r["previous"] != (i - 1 or None) for i, r in enumerate(ordered, 1))
        case "closure":
            required = {header["root"]}
            for _ in grouped["task"]:
                required.update(edge["child"] for edge in grouped["requires"] if edge["parent"] in required)
            complete = {t["task"] for t in grouped["task"] if t["done"]}
            return not required <= complete
        case "changes":
            before, = grouped["before"]
            after, = grouped["after"]
            changed = before["values"].items() - after["values"].items()
            return set(header["fields"]) != {key for key, value in changed}
        case "multiset":
            return Counter(r["item"] for r in grouped["ordered"]) != Counter(r["item"] for r in grouped["shipped"])
        case "inheritance":
            folders = {r["number"]: r for r in grouped["directory"]}
            current = header["selected"]
            for _ in folders:
                if current is None:
                    return header["declared"] != header["default"]
                parent = folders[current]
                if parent["retention"] is not None:
                    return header["declared"] != parent["retention"]
                current = parent["parent"]
            return header["declared"] != header["default"]
        case "split":
            orders = defaultdict(list)
            for row in grouped["order"]:
                orders[row["day"], row["vendor"]].append(row["amount"])
            return not header["joint_review"] and any(len(values) > 1 and sum(values) > header["limit"]
                                                      for values in orders.values())
        case "conversion":
            amount = header["local"]
            for rate in sorted(grouped["rate"], key=lambda r: r["step"]):
                amount = amount * rate["numerator"] // rate["denominator"]
            return amount != header["destination"]
        case _:
            raise ValueError(case["code"])


def review(case, local_only=False):
    _, kind, policy = INDEX[case["code"]]
    if policy != case["policy"] or kind != case["cite"]:
        raise ValueError("Policy differs from catalog")
    if local_only and case["code"] not in LOCAL:
        return None
    grouped = defaultdict(list)
    for r in case["rows"]:
        if r["entity"] == case["subject"]:
            grouped[r["kind"]].append(r)
    target, = grouped[kind]
    return target["id"] if wrong(case, target, grouped) else None
