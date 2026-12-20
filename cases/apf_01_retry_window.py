"""A timeout does not close an outstanding payment authorization."""

CASE_ID = "APF-01"
BROKEN = {"matched": False, "unused": True, "observed_at": 95, "valid_before": 100}
CLEAN = {**BROKEN, "observed_at": 100}
EXPECTED = "Unused at 95, but use remains possible before 100."


def naive(row):
    """Allow a fresh x402 payment if the search found no transfer."""
    return not row["matched"]


def reference(row):
    """Require an unused state at or after expiry on the accepted history."""
    if row["matched"] or not row["unused"]:
        return "The first authorization is not known to be unused."
    at, end = row["observed_at"], row["valid_before"]
    if at < end:
        return f"Unused at {at}, but use remains possible before {end}."
    return None
