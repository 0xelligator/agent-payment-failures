![Elligator, Exhibit 003, Agent payment failures. Replay a retry race and ten synthetic cases.](assets/agent-payment-failures-banner.jpg)

# Agent payment failures

Two workers retry one $100 order. Both pass alone. Together they can pay $200.
Replay the race, test your recovery code and inspect ten payment failures offline.

![Two reads can issue two charges. An atomic claim keeps one token.](race.svg)

## Quickstart

```sh
python3 run_all.py
```

Python 3.10 or later. Standard library only, CPU only. No account or network
needed. The ten synthetic cases run in one command. PASS on a broken record
means the naive check missed the failure. DETECTED means the reference check
returned the expected reason. Both checks must accept the clean control.
Run `python3 run_all.py --json` for deterministic JSON output.

## Move one read. Change the bill.

Open [demo.html](demo.html) locally. Click **Run in sequence**, then
**Overlap the reads**. Click **Move one read** to switch between $100 and $200.
Finally, choose **Try atomic claim**. The file contains all
73 built-in traces, including worker stops. It opens without a server.

```sh
python3 run_all.py --demo
```

The original payment expired unused. Both workers read the same empty slot.
Each saves its own replacement. The ledger accepts both because the nonces
differ. A single atomic claim returns one winning token to both workers.

| Expired order, no worker stops | Complete schedules | Paid twice |
| --- | ---: | ---: |
| Separate read and save | 18 | 12 |
| Atomic claim | 6 | 0 |

These are exhaustive counts in a small model, not estimates of real risk.
Run `python3 -B sqlite_check.py` to compare the same 24 outcomes with two
SQLite connections and real uniqueness constraints.

## Test a retry rule

```sh
python3 retry.py --policy atomic --crashes
python3 retry.py --policy separate --replay 121122
```

The second command exits 1 and prints the counterexample. Each digit picks
the next worker. Try `11212` to see the second worker read after the save.
A run also fails if the order ends unpaid. See [the guide](GUIDE.md) for a
Python adapter, an offline report and a separate trace checker.
Only load trusted adapters. They execute local Python code.

## Catalog

| ID | Failure Mode | What Naive Check Says | What Actually Fails | Category |
| --- | --- | --- | --- | --- |
| APF-01 | Retry before expiry | No transfer found, retry | The first authorization can still settle | x402 |
| APF-02 | Second charge on retry | Both nonces are unique | One order owes 40 but pays 80 | x402 |
| APF-03 | Cancellation counted as payment | The nonce was consumed | Cancellation moved no funds | ERC-3009 |
| APF-04 | Inclusive expiry | The timestamp fits | Execution at the upper bound is too late | ERC-3009 |
| APF-05 | Cumulative credit reused | Credit fits the signed total | Only 30 of 100 remains after redeeming 70 | Batch channel |
| APF-06 | Old channel voucher | Signer and sequence pass | The signed channel differs from the open one | Batch channel |
| APF-07 | Premature job completion | A submission exists | The job is still Submitted | ERC-8183 |
| APF-08 | Validation for another request | The agent scored 96 | The score belongs to a different request | ERC-8004 |
| APF-09 | Shared credit overallocated | Both teams fit separately | They reserve 120 from one credit of 100 | Allocation |
| APF-10 | Pairwise coverage | Totals and all team pairs pass | Three claims need 150 from a pool of 100 | Allocation |

## Trust Assumptions

Experimental and unaudited. All ten cases and the retry model use synthetic vectors. None uses an archived proof.
The checks model application decisions. They do not authenticate signatures, prove chain
finality, establish delivery or test a deployed protocol.

| Component | Trust Anchor | Integrity Control |
| --- | --- | --- |
| Retry model (synthetic) | One durable slot per order and a one-use ledger | Check charges per order and compare the expired race with SQLite |
| APF-01, APF-02 (synthetic vectors) | One accepted history and a stable purchase ID | Compare observation time with expiry and settled amounts with the order total |
| APF-03, APF-04 (synthetic vectors) | A token with cancellation, scoped events and block time | Require use and transfer, then test strict time bounds in a separate case |
| APF-05, APF-06 (synthetic vectors) | Authenticated voucher fields and current channel state | Subtract prior redemption and check the channel binding |
| APF-07, APF-08 (synthetic vectors) | Accepted job state and a trusted validator for the selected agent | Require completion or the matching request hash for the relevant decision |
| APF-09, APF-10 (synthetic vectors) | Complete snapshot, stable credit IDs and accurate eligibility links | Sum fixed allocations or check every claim subset |

Amounts are nonnegative integers in one unit per case. Times are integer ticks.
The channel examples assume cumulative vouchers. The validation threshold is a
local policy. All identifiers and hashes are symbolic.

In APF-10, funds can be split. A, B and C can only use P. Their demand exceeds
P by 50. Paying A and B from P and D from Q leaves exactly 50 unpaid, so the
bound is tight. The control lets B use Q. That one link closes the gap without
adding funds. Applying the same change to real records would require evidence.

## Tests

```sh
python3 -B -m unittest discover -s tests -v
```

Run `python3 -B report.py` after changing the built-in policies to refresh the
embedded traces. [Model and sources](GUIDE.md) cover the limits of these checks.

---

Elligator / 0xelligator  
[WITNESS](https://github.com/0xelligator/witness) checks receipts against recorded transfers.  
[ONCE](https://github.com/0xelligator/once) checks whether claims can share a pool of funds.
