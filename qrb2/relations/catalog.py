"""Fictional local policies. Each value gives a single citation kind and rule."""
POLICIES = {
    "identity": {
        "duplicate": ("submission", "The submitted reference must be absent from earlier registrations."),
        "orphan": ("booking", "The booking must name an existing desk by its number."),
        "cycle": ("referral", "Following directed referrals from recipient must never lead back to sender. Include existing links only."),
        "route": ("dispatch", "At least one directed route from origin to destination must fit the time budget. Add travel times along each path."),
        "separation": ("assignment", "No person can hold both requester and reviewer duties. Other duty combinations are allowed."),
        "matching": ("rota", "Each shift needs one listed candidate. A person can cover at most one shift. Test whether a complete assignment exists."),
    },
    "calendar": {
        "coverage": ("subscription", "Every integer day from first through last inclusive must have at least one service period. Overlap is allowed."),
        "capacity": ("room", "Concurrent reservations must never exceed seats. Each uses one seat on [start,end)."),
        "handover": ("handover", "The opening reading must equal the previous closing reading plus the sum of intervening adjustments."),
        "transition": ("history", "In step order allow only draft to filed, filed to paid, filed to returned, returned to draft. Start in draft. Any final state is allowed."),
        "precedence": ("agenda", "For every prerequisite pair the first listed task must have a strictly earlier day than the second. Ignore unrelated tasks."),
        "business": ("appeal", "Allow at most three workdays after notice through filing inclusive. Day zero is Monday. Skip Saturday, Sunday and listed holidays."),
    },
    "accounts": {
        "month_end": ("renewal", "Use the final calendar day of the month immediately after the start date. Dates use ISO format."),
        "rounding": ("tax", "Compute rate in percent on the entire integer base. Round once to integer cents, with halves rounded up."),
        "tiers": ("tariff", "Charge 3 credits per unit through the first block, then 2 per unit for the next block of equal size and 1 thereafter."),
        "share": ("portfolio", "After grouping holdings by owner, no owner may have more than half of the total units."),
        "rolling": ("expense", "Credits spent in any three consecutive integer days may not exceed the cap. Include repeated days."),
        "overdraft": ("account", "Apply signed movements in step order to opening funds. The balance must never be negative, even temporarily."),
    },
    "reconciliation": {
        "asof": ("purchase", "Use the price with the greatest effective day at or before the purchase day. Missing eligible prices fail."),
        "weighted": ("rating", "The declared score must equal the exact mean weighted by the number of votes for each score."),
        "median": ("survey", "Report the median response. For even counts take the arithmetic mean of the two central scores."),
        "remainder": ("allocation", "Divide the budget proportionally to weights. Floor each quota. Give leftover units to the largest fractional parts first, breaking ties by smaller account number."),
        "conservation": ("transfer", "Sending minus fee must equal received across all legs. Each send and receipt is positive."),
        "exclusive": ("claim", "Exactly one of original receipt or signed declaration must be supplied."),
    },
    "permissions": {
        "quorum": ("panel", "At least two distinct persons must vote yes. Count repeated yes votes from a person once."),
        "checksum": ("filing", "The check digit must equal the units digit of the sum of each decimal digit times its one-based position from the left."),
        "grammar": ("address", "A mailbox consists of two uppercase ASCII letters, a hyphen and three digits. Exclude the reserved suffix 000."),
        "streak": ("counter", "Three or more consecutive missed calls in step order require escalation."),
        "override": ("access", "An explicit personal denial overrides all grants. A personal grant overrides a team denial. Otherwise a team grant applies unless the team also denies. Default deny. Report the resulting permission accurately."),
        "revision": ("publication", "The version chain starts at 1. Each later version must name exactly its immediate predecessor and every earlier version must be present."),
    },
    "coordination": {
        "closure": ("project", "Every task reachable from the root via requires edges must be complete. Ignore tasks outside that dependency closure."),
        "changes": ("amendment", "The declared field set must contain every changed attribute between before and after, with no unchanged extras."),
        "multiset": ("shipment", "Each ordered item occurrence requires one shipped occurrence of the same item and vice versa. Multiplicity matters."),
        "inheritance": ("folder", "Walk from the selected folder toward its parents. The first explicit retention value wins. Fall back to the default if none is explicit."),
        "split": ("requisition", "Separate same-day purchases from the same vendor need joint review if their combined amount exceeds the limit. A single purchase is exempt."),
        "conversion": ("remittance", "Convert local cents to destination cents by applying both quoted rational rates in sequence. Truncate after each conversion."),
    },
}
INDEX = {code: (group, kind, text) for group, rules in POLICIES.items() for code, (kind, text) in rules.items()}
