"""A consumed ERC-3009 nonce is ambiguous on a token with cancellation."""

CASE_ID = "APF-03"
# Evidence is scoped to one token, authorizer and nonce.
BROKEN = {"consumed": True, "event": "AuthorizationCanceled", "transfer": False}
CLEAN = {**BROKEN, "event": "AuthorizationUsed", "transfer": True}
EXPECTED = "Cancellation consumed the nonce without a payment."


def naive(row):
    return row["consumed"]


def reference(row):
    if row["event"] == "AuthorizationCanceled" and not row["transfer"]:
        return "Cancellation consumed the nonce without a payment."
    if not (row["consumed"] and row["event"] == "AuthorizationUsed" and row["transfer"]):
        return "Use and a matching transfer are not both established."
    return None
