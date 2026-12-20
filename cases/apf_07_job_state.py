"""A submitted deliverable is not an ERC-8183 job completion."""

CASE_ID = "APF-07"
BROKEN = {"job": 12, "submission": "report", "state": "Submitted"}
CLEAN = {**BROKEN, "state": "Completed"}
EXPECTED = "Job 12 is Submitted. Completion has not been recorded."


def naive(row):
    return bool(row["submission"])


def reference(row):
    """Check a claim of job completion, not the quality of the work."""
    if row["state"] != "Completed":
        return f"Job {row['job']} is {row['state']}. Completion has not been recorded."
    return None
