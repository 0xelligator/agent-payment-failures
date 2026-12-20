# Test a buyer recovery rule

## A six-step counterexample

A buyer timed out on a single $100 order. Both workers have reliable evidence
that the original authorization A expired unused. Both have access to the
same initially empty replacement slot. Worker 1 can issue B and worker 2
can issue C. All three tokens are for the same purchase.

| Turn | Worker | Action | Stored token | Paid so far |
| --- | --- | --- | --- | --- |
| 1 | 1 | Read an empty slot | Empty | $0 |
| 2 | 2 | Read an empty slot | Empty | $0 |
| 3 | 1 | Save B | B | $0 |
| 4 | 1 | Send B | B | $100 |
| 5 | 2 | Save C | C | $100 |
| 6 | 2 | Send C | C | $200 |

Move the second read just after the first save. Worker 2 now sees B and
skips its own write. The ledger rejects the second use of B. The changed
execution is one turn shorter.

```sh
python3 retry.py --replay 121122
python3 retry.py --replay 11212
python3 retry.py --policy atomic --replay 1212
```

The first command exits 1 on purpose. The next two exit 0.
The two serial schedules are 11122 and 22211. Both pay once.
Of the 18 complete orders, 12 put both reads before the first save.
Each such order issues two distinct payments. Six orders reuse a token.
Atomic claim has only four operations, hence six possible orders. Its first
caller records a token. The other caller gets that same token.

An alternative is a downstream service that atomically deduplicates by
purchase, including concurrent requests, and remembers the result through
the retry window. A shared ID only helps if a participant enforces it.

## Test your own function

Put the following code in a new file named `my_policy.py`.

```python
def recover(io):
    if not io.expired_unused:
        io.send("A")
        return
    token = io.read()
    if token is None:
        token = io.fresh
        io.save(token)
    io.send(token)
```

```sh
python3 retry.py --adapter my_policy.py --crashes --report review.html
```

Change the final five lines starting with the read to
`io.send(io.claim(io.fresh))`. Run again with a new report name.
The command refuses to overwrite an existing file. Open either report
offline. The custom tab uses your selected runs. The other tabs are the
built-in comparisons. Export saves the full selected schedule, even if
the viewer is paused at an earlier step.

This adapter executes trusted Python in the current process. It is not a
sandbox. Only use deterministic, terminating test code. Never connect a
wallet, use live credentials, read clocks or write to an external service.
The scheduler replays each function from its entry point with its own
prior results. It bounds calls to the test interface, not arbitrary CPU time.
Return None. Do not catch BaseException or inspect private attributes.

| Operation | Effect |
| --- | --- |
| `io.expired_unused` | Boolean fact shared at the start of recovery |
| `io.fresh` | This worker's single candidate nonce, B or C |
| `io.read()` | Get the current replacement token or None |
| `io.save(token)` | Overwrite the slot and return None |
| `io.claim(token)` | Store if absent and return the winning token in one step |
| `io.send(token)` | Return paid, expired or duplicate. Only paid moves $100 |

A worker knows A, its own candidate and any token it has read or claimed.
A token stands for a reusable copy of the exact signed authorization.
An external system must protect the bytes and scope the slot to an immutable
purchase, payer, network, recipient, asset and amount. Reusing the slot for
another order violates the model.

## What gets explored

Both workers run the same policy. The scheduler tries every next worker
at every operation boundary up to four calls per worker. It never schedules
between pure local calculations. It keeps different orderings even when
their final state agrees. There is no random sampling. A longer callback
fails the run instead of silently truncating it.

| World | Evidence visible to each worker | What the simulator does |
| --- | --- | --- |
| expired | A expired unused on accepted history | Reject every send of A |
| lost | A was unused at a snapshot and is still live | The original packet never arrives |
| late | Same observation as lost | Insert one send of A at every possible position |

In lost and late the stored A remains valid throughout the run. A worker
can resend it. A late packet is not the same as a second authorization.
A buyer who sees only the initial snapshot cannot distinguish these worlds.
Compare the same fresh retry in both. The late case can settle A, B and C.

```sh
python3 retry.py --policy fresh --world lost --replay 12
python3 retry.py --policy fresh --world late --replay 12L
python3 retry.py --policy atomic --world expired --replay X22
```

Each digit runs that worker's next operation. L delivers the original A.
With `--crashes`, the scheduler also explores one worker stopping immediately
after a save or claim. X and Y replace that turn's digit for worker 1 or 2.
The write survives. The stopped worker takes no further turns. An explicit
replay word encodes its own stops. The default replay world is expired.

The target is one settled charge at the end of each run. More than one
is a safety failure. Zero is a missed payment within this bounded model.
Holding every payment fails that second test. This target assumes successful
recovery is required and another worker always finishes. It does not evaluate
a policy that intentionally escalates to human review.

| Policy | Complete schedules including stops | Overpaid | Unpaid |
| --- | ---: | ---: | ---: |
| separate | 40 | 12 | 0 |
| atomic | 20 | 0 | 0 |
| fresh | 10 | 10 | 0 |
| hold | 3 | 0 | 2 |

These totals cover all three worlds. Counts depend on the policy's number
of operations. They are neither failure probabilities nor performance data.
The model assumes sufficient funds, immediate irreversible settlement on a
valid send, one ledger enforcing nonce uniqueness, a consistent shared slot
and no deduplication by order at the merchant. It excludes reorgs, partial
authorizations, competing signers, storage loss and delivery of goods.

## Save and check a trace

```sh
python3 retry.py --policy separate --world expired --json > trace.json
python3 verify_trace.py < trace.json
```

The search exits 0 if all selected schedules paid once, 1 for an overpayment
or a missed payment and 2 for an invalid test. A multi-run result selects a
shortest prefix reaching the second charge, then a short unpaid run if no
overpayment exists. The JSON includes the entire chosen execution.

The standalone checker replays storage, knowledge of tokens, crash marks
and ledger effects. Exit 0 means the trace is consistent, even when it
describes a double charge. It cannot authenticate the trace, certify a
particular policy, prove that all workers finished or establish minimality.
To check the policy itself, rerun it with the same world and schedule word.

## Second implementation

```sh
python3 -B sqlite_check.py
```

For the expired case without stops, two connections execute real SQL
statements against a shared in-memory SQLite database. The second model
enumerates permutations of worker operations independently and compares
every final total by schedule. The separate version overwrites the row.
The atomic version uses a unique order key, insert-if-absent and a read of
the immutable winner. The ledger has a separate unique key per token.
Statements are scheduled explicitly. This tests logical interleavings,
not OS threads, database lock behavior or production durability.

## Sources and prior work

- [ERC-3009](https://eips.ethereum.org/EIPS/eip-3009) defines authorization
  nonces, strict time bounds and optional cancellation. Purchase identity
  is an application assumption in this model.
- [x402 batch settlement](https://docs.x402.org/schemes/batch-settlement)
  describes per-channel state and cumulative vouchers. APF-05 and APF-06
  model these properties without implementing a channel.
- [ERC-8183](https://eips.ethereum.org/EIPS/eip-8183) separates submission
  from completion. [ERC-8004](https://eips.ethereum.org/EIPS/eip-8004)
  binds a validation response to a request hash. The score cutoff is ours.
- [x402-conformance](https://pypi.org/project/x402-conformance/)
  tests parallel requests, replica behavior and retry handling. See R12,
  R13 and R20. [AneePay](https://docs.aneepay.com/x402/testing/) documents
  offline facilitator doubles.
- [SQLite conflict handling](https://www.sqlite.org/lang_conflict.html) and
  [shared in-memory databases](https://www.sqlite.org/inmemorydb.html)
  describe the two write behaviors and the shared database used in the test.
- [Idempotent requests](https://docs.stripe.com/api/idempotent_requests)
  illustrate server-side deduplication with a stable key.

This exercise isolates a buyer's replacement decision. The scheduling
method, unique constraint and nonce checks are established techniques.
No result here describes a defect in a named service.
