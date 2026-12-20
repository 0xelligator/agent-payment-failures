"""Two teams reserve more than one transfer can cover."""

from collections import Counter

CASE_ID = "APF-09"
# A credit key identifies one transfer, even across team exports.
BROKEN = {"funds": {"P": 100}, "teams": {"red": {"P": 65}, "blue": {"P": 55}}}
CLEAN = {**BROKEN, "teams": {"red": {"P": 65}, "blue": {"P": 35}}}
EXPECTED = "Teams allocated 120 to P with 100 available. Excess 20."


def naive(row):
    return all(n <= row["funds"][key]
               for team in row["teams"].values() for key, n in team.items())


def reference(row):
    used = Counter()
    for team in row["teams"].values():
        used.update(team)
    for key, total in used.items():
        limit = row["funds"][key]
        if total > limit:
            return f"Teams allocated {total} to {key} with {limit} available. Excess {total - limit}."
    return None
