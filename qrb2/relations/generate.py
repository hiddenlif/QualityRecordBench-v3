"""Construct policy-specific examples from controlled interventions."""
from random import Random

from .catalog import INDEX

STATES = ("clean", "boundary", "fault", "alternate")
SCENARIOS = 8


def records(code, n, variant):
    """Use explicit witnesses and counterexamples. No calls to the rule checker."""
    rows = []

    def add(kind, **values):
        rows.append(dict(kind=kind, **values))

    def choose(clean, boundary, fault, alternate):
        return (clean, boundary, fault, alternate)[variant]

    def sequence(kind, field, values):
        for i, value in enumerate(values, 1):
            add(kind, step=i, **{field: value})

    anchor = INDEX[code][1]
    a, b, c, d = [n + i for i in range(4)]
    match code:
        case "duplicate":
            for key in [a, b, c, *range(n + 4, n + 4 + n % 5)]:
                add("registration", ref=key)
            add(anchor, ref=choose(n + 20, d, b, c))
        case "orphan":
            for number in [a, b, d, *range(n + 4, n + 4 + n % 6)]:
                add("desk", number=number)
            add(anchor, desk=choose(a, d, c, n + 20))
        case "cycle":
            for source, target in [(a, b), (b, c), (a, d)]:
                add("link", source=source, target=target)
            add(anchor, sender=choose(c, c, b, c), recipient=choose(d, b + 6, a, a))
        case "route":
            for start, end, minutes in [(a, b, 3), (b, c, n), (a, c, n + 6), (c, d, 1)]:
                add("leg", start=start, end=end, minutes=minutes)
            add(anchor, origin=choose(a, a, a, d), destination=c, budget=choose(n + 8, n + 3, n + 2, n + 7))
        case "separation":
            for person, duty in [(a, "requester"), (b, "reviewer"), (c, "observer"),
                                 (choose(d, a, a, b), choose("reviewer", "observer", "reviewer", "requester"))]:
                add("duty", person=person, duty=duty)
            add(anchor)
        case "matching":
            choices = choose([[a], [b], [c]], [[a, b], [a], [b, c]], [[a], [a], [b, c]], [[a, b]] * 3)
            for shift, candidates in enumerate(choices):
                add("shift", shift=shift, candidates=candidates)
            add(anchor)
        case "coverage":
            for start, end in [(a, c), (choose(b, d, n + 4, d), choose(n + 8, n + 7, n + 7, n + 6))]:
                add("period", start=start, end=end)
            add(anchor, first=a, last=n + 7)
        case "capacity":
            for start, end in [(a, c), (choose(c, b, b, b), n + 6), (choose(n + 8, c, b, c), n + 9)]:
                add("reservation", start=start, end=end)
            add(anchor, seats=choose(2, 2, 2, 1))
        case "handover":
            add("closing", amount=n)
            add("adjustment", amount=5)
            add("adjustment", amount=choose(-2, -5, -2, -7))
            add(anchor, opening=choose(n + 3, n, n + 4, n + 5))
        case "transition":
            statuses = ["draft", "filed", "returned"] * (n % 3) + choose(["draft", "filed", "paid"], ["draft", "filed", "returned", "draft", "filed"],
                              ["draft", "paid"], ["draft", "filed", "paid", "draft"])
            sequence("event", "state", statuses)
            add(anchor, file=n)
        case "precedence":
            for task, day in [("open", a), ("read", b), ("sign", choose(d, c, b, a)), ("copy", a)]:
                add("task", name=task, day=day)
            add("prerequisite", first="open", second="read")
            add("prerequisite", first="read", second="sign")
            add(anchor)
        case "business":
            friday = 7 * n + 4
            add("holiday", day=friday + 3)
            add(anchor, notice=friday, filed=friday + choose(2, 6, 7, 10))
        case "month_end":
            year = 2020 + 4 * (n % 8)
            start, due = choose((f"{year}-03-12", f"{year}-04-30"), (f"{year}-01-31", f"{year}-02-29"),
                                (f"{year}-01-30", f"{year}-02-28"), (f"{year}-12-31", f"{year}-01-31"))
            add(anchor, start=start, due=due)
        case "rounding":
            add(anchor, base=10 * n + choose(1, 5, 5, 4), rate=10, cents=n + choose(0, 1, 0, 1))
        case "tiers":
            add(anchor, block=n, units=choose(n - 2, 2 * n, 2 * n + 1, n + 2),
                charge=choose(3 * n - 6, 5 * n, 5 * n + 2, 3 * n + 6))
        case "share":
            for owner, amount in [("A", n), ("A", choose(1, 2, 3, n)), ("B", n), ("C", 2)]:
                add("holding", owner=owner, units=amount)
            add(anchor)
        case "rolling":
            for day, amount in [(a, n), (choose(n + 4, c, c, a), 5), (n + 8, 2)]:
                add("spend", day=day, credits=amount)
            add(anchor, cap=n + choose(2, 5, 4, 3))
        case "overdraft":
            sequence("movement", "amount", [choose(-n + 1, -n, -n - 1, 1), choose(4, 1, 4, -n - 3), n])
            add(anchor, opening=n)
        case "asof":
            for day, price in [(a, 12), (c, 18), (n + 8, 24)]:
                add("price", effective=day, cents=price)
            add(anchor, day=choose(d, c, b, n - 1), cents=choose(18, 18, 18, 12))
        case "weighted":
            for votes, points in [(1, a), (choose(1, 3, 3, 1), n + 4)]:
                add("ballot", votes=votes, score=points)
            add(anchor, score=n + choose(2, 3, 2, 3))
        case "median":
            for value in choose([a, b, d], [a, a, c, n + 10], [a, b, n + 8], [a, b, d, n + 4]):
                add("response", score=value)
            add(anchor, score=n + choose(1, 1, 3, 1))
        case "remainder":
            weights = choose([1, 2, 1], [1, 1, 1], [1, 1, 1], [1, 2, 1])
            extras = choose([0, 1, 0], [1, 0, 0], [0, 0, 1], [1, 0, 0])
            for account, (weight, extra) in enumerate(zip(weights, extras), 1):
                add("quota", account=account, weight=weight, awarded=n * weight + extra)
            add(anchor, budget=n * sum(weights) + 1)
        case "conservation":
            add("send", amount=n)
            add("send", amount=8)
            add("receipt", amount=n - 1)
            add("receipt", amount=choose(7, 9, 8, 6))
            add(anchor, fee=choose(2, 0, 2, 0))
        case "exclusive":
            add(anchor, amount=n, receipt=choose(True, False, True, False),
                declaration=choose(False, True, True, False))
        case "quorum":
            for person, yes in choose([(a, True), (b, True), (c, True)], [(a, True), (a, True), (b, True)],
                                      [(a, True), (a, True), (b, False)], [(a, False), (b, False)]):
                add("vote", person=person, yes=yes)
            add(anchor)
        case "checksum":
            digits = str(n) + choose("74", "00", "74", "00")
            digit = (int(digits[0]) + 2 * int(digits[1]) + 3 * int(digits[2]) + 4 * int(digits[3])) % 10
            add(anchor, digits=digits, check=(digit + choose(0, 0, 1, 9)) % 10)
        case "grammar":
            prefix = "Z" + chr(65 + n % 26)
            add(anchor, mailbox=choose(f"AB-{n:03}", prefix + "-001", prefix + "-000", f"ab-{n:03}"))
        case "streak":
            flags = choose([1, 0, 1], [1, 1, 0, 1, 1], [0, 1, 1, 1], [1, 1, 1, 1, 0])
            sequence("call", "missed", [bool(f) for f in flags])
            add(anchor, desk=n)
        case "override":
            for scope, action in choose([("team", "allow")], [("team", "deny"), ("person", "allow")],
                                        [("person", "deny"), ("team", "allow")], []):
                add("directive", scope=scope, action=action)
            add(anchor, user=n, permitted=True)
        case "revision":
            for version, prior in choose([(1, None), (2, 1)], [(1, None)], [(1, None), (3, 2)], [(1, None), (2, 1), (3, 1)]):
                add("version", number=version, previous=prior)
            add(anchor, title=n)
        case "closure":
            for task, done in [(a, True), (b, True), (c, variant != 2), (d, False)]:
                add("task", task=task, done=done)
            for parent, child in [(a, b), (b, c), (choose(b, d, d, a), choose(c, a, b, d))]:
                add("requires", parent=parent, child=child)
            add(anchor, root=a)
        case "changes":
            add("before", values=dict(team=a, desk=b, site=c))
            add("after", values=dict(team=choose(d, a, d, d), desk=choose(b, b, c, b), site=c))
            add(anchor, fields=choose(["team"], [], ["team"], ["team", "site"]))
        case "multiset":
            for item in choose([a, b], [a, a, b], [a, a, b], [a, b]):
                add("ordered", item=item)
            for item in choose([b, a], [b, a, a], [a, b, b], [b, a, c]):
                add("shipped", item=item)
            add(anchor)
        case "inheritance":
            add("directory", number=a, parent=None, retention=choose(5, None, 5, None))
            add("directory", number=b, parent=a, retention=choose(None, None, 7, None))
            add("directory", number=c, parent=b, retention=None)
            add(anchor, selected=c, default=3, declared=choose(5, 3, 5, 7))
        case "split":
            add("order", day=a, vendor="V", amount=n)
            add("order", day=a, vendor=choose("W", "V", "V", "V"), amount=choose(n + 9, 5, 6, 4))
            if variant == 3:
                add("order", day=a, vendor="V", amount=2)
            add(anchor, limit=n + 5, joint_review=False)
        case "conversion":
            add("rate", step=1, numerator=3, denominator=2)
            add("rate", step=2, numerator=2, denominator=1)
            add(anchor, local=2 * n + choose(0, 1, 1, 0), destination=6 * n + choose(0, 2, 3, -1))
        case _:
            raise ValueError(code)
    return rows


def generate(seed=312507):
    rng = Random(seed)
    plans = [(code, n, variant) for code in INDEX for n in range(20, 20 + SCENARIOS) for variant in range(4)]
    rng.shuffle(plans)
    for serial, (code, n, variant) in enumerate(plans):
        group, anchor, policy = INDEX[code]
        subject, other = rng.sample(range(100, 999), 2)
        rows = [dict(r, entity=subject) for r in records(code, n, variant)]
        target, = [r for r in rows if r["kind"] == anchor]
        distractor = records(code, rng.randrange(30, 90), rng.randrange(4))
        rows.extend(dict(r, entity=other) for r in distractor)
        rng.shuffle(rows)
        for i, row in enumerate(rows):
            row["id"] = f"R{i+1}"
        case = dict(case_id=f"A{serial:04}", family=group, subject=subject, code=code,
                    policy=policy, cite=anchor, rows=rows)
        yield case, STATES[variant], target["id"] if variant >= 2 else None
