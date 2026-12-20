"""Balanced books and feasible pairs can hide a joint funding gap."""

from itertools import combinations

CASE_ID = "APF-10"
# Each team supplies distinct claims. Each claim lists eligible credits.
BROKEN = {
    "funds": {"P": 100, "Q": 100},
    "teams": {"red": ("A",), "blue": ("B",), "green": ("C", "D")},
    "due": {"A": 50, "B": 50, "C": 50, "D": 50},
    "links": {"A": ("P",), "B": ("P",), "C": ("P",), "D": ("Q",)},
}
CLEAN = {**BROKEN, "links": {**BROKEN["links"], "B": ("P", "Q")}}
EXPECTED = "A,B,C need 150 but can reach only 100. Minimum gap 50."


def gap(row, claims):
    """Enumerate all cuts in this tiny divisible allocation problem."""
    best = (0, (), 0, 0)
    for size in range(1, len(claims) + 1):
        for group in combinations(claims, size):
            eligible = {key for i in group for key in row["links"][i]}
            capacity = sum(row["funds"][key] for key in eligible)
            demand = sum(row["due"][i] for i in group)
            if demand - capacity > best[0]:
                best = (demand - capacity, group, demand, capacity)
    return best


def naive(row):
    balanced = sum(row["funds"].values()) == sum(row["due"].values())
    pairs = combinations(row["teams"].values(), 2)
    return balanced and all(gap(row, a + b)[0] == 0 for a, b in pairs)


def reference(row):
    short, group, need, have = gap(row, tuple(row["due"]))
    if short:
        return (f"{','.join(group)} need {need} but can reach only {have}. "
                f"Minimum gap {short}.")
    return None
