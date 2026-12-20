"""ERC-3009 execution time must lie strictly inside the signed interval."""

CASE_ID = "APF-04"
BROKEN = {"valid_after": 20, "valid_before": 40, "block_time": 40}
CLEAN = {**BROKEN, "block_time": 39}
EXPECTED = "Block time 40 reaches the exclusive upper bound 40."


def naive(row):
    return row["valid_after"] <= row["block_time"] <= row["valid_before"]


def reference(row):
    t = row["block_time"]
    if t <= row["valid_after"]:
        return f"Block time {t} does not exceed the lower bound {row['valid_after']}."
    if t >= row["valid_before"]:
        return f"Block time {t} reaches the exclusive upper bound {row['valid_before']}."
    return None
