"""The same agent has a positive ERC-8004 validation for a different request."""

CASE_ID = "APF-08"
# Symbolic request hashes. The local policy requires a score of at least 90.
BROKEN = {"agent": 8, "expected_agent": 8, "wanted": "h2", "validated": "h1", "score": 96}
CLEAN = {**BROKEN, "validated": "h2"}
EXPECTED = "Score 96 covers request h1. The purchase requires h2."


def naive(row):
    return row["agent"] == row["expected_agent"] and row["score"] >= 90


def reference(row):
    if not naive(row):
        return "Agent or score failed the local policy."
    if row["validated"] != row["wanted"]:
        return (f"Score {row['score']} covers request {row['validated']}. "
                f"The purchase requires {row['wanted']}.")
    return None
