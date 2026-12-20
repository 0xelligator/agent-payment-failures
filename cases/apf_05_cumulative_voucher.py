"""A cumulative batch voucher includes funds already redeemed."""

CASE_ID = "APF-05"
BROKEN = {"redeemed": 70, "signed_total": 100, "new_credit": 100}
CLEAN = {**BROKEN, "new_credit": 30}
EXPECTED = "Credited 100, but only 30 remains after redeeming 70."


def naive(row):
    return 0 < row["new_credit"] <= row["signed_total"]


def reference(row):
    paid, credit = row["redeemed"], row["new_credit"]
    remaining = max(0, row["signed_total"] - paid)
    if credit > remaining:
        return f"Credited {credit}, but only {remaining} remains after redeeming {paid}."
    return None
