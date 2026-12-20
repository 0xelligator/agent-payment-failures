"""A voucher for a closed channel is presented to its replacement."""

CASE_ID = "APF-06"
BROKEN = {
    "open_channel": "second", "signed_channel": "first",
    "signer": "payer", "expected_signer": "payer", "sequence": 7, "last": 0,
}
CLEAN = {**BROKEN, "signed_channel": "second"}
EXPECTED = "Voucher binds channel first, but the open channel is second."


def naive(row):
    return row["signer"] == row["expected_signer"] and row["sequence"] > row["last"]


def reference(row):
    if not naive(row):
        return "Unexpected signer or stale sequence."
    signed, current = row["signed_channel"], row["open_channel"]
    if signed != current:
        return f"Voucher binds channel {signed}, but the open channel is {current}."
    return None
