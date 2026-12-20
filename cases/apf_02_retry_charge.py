"""Two independent authorizations can settle the same purchase twice."""

CASE_ID = "APF-02"
# Each tuple is one settled transfer for a purchase, nonce and amount.
BROKEN = {"due": {"order-1": 40}, "settled": (("order-1", "a", 40), ("order-1", "b", 40))}
CLEAN = {**BROKEN, "settled": BROKEN["settled"][:1]}
EXPECTED = "order-1 has 2 charges totaling 80 against 40 due."


def naive(row):
    nonces = [nonce for _, nonce, _ in row["settled"]]
    return len(set(nonces)) == len(nonces)


def reference(row):
    """In this store the purchase ID survives x402 retries."""
    for order, due in row["due"].items():
        charges = [v for key, _, v in row["settled"] if key == order]
        total = sum(charges)
        if total > due:
            return f"{order} has {len(charges)} charges totaling {total} against {due} due."
    return None
