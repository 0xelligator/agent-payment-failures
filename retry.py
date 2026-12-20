"""Test a local recovery function against the bounded two-worker model."""

import argparse
import json
import runpy
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from policies import BUILTINS
from race import WORLDS, example, explore, first_double, replay
from verify_trace import check


def record(s):
    data = dict(world=s.world, path=s.path, steps=[list(r) for r in s.steps],
                charges=list(s.charges))
    check(data)
    return data


def describe(s):
    print(f"Order $100   world={s.world}   schedule={s.path or 'empty'}")
    for n, (mark, row) in enumerate(zip(s.path, s.steps), 1):
        actor = "original" if mark == "L" else "worker " + row.actor
        result = row.result or ("empty" if row.op == "read" else "saved")
        extra = " then stop" if mark in "XY" else ""
        print(f" {n}   {actor:<9} {row.op:<6} {row.token or '-'}   {result}{extra}")
    print(f"Total ${100 * len(s.charges)}   paid tokens: {', '.join(s.charges) or 'none'}")


def demo():
    rows = list(explore(BUILTINS["separate"], "expired"))
    fixed = list(explore(BUILTINS["atomic"], "expired"))
    for s in rows + fixed:
        record(s)
    bad = example(rows)
    loss = sum(len(s.charges) > 1 for s in rows)
    describe(bad)
    print(f"\nSeparate read and save: {loss} double charges in {len(rows)} schedules.")
    print(f"Atomic claim: {sum(len(s.charges) == 1 for s in fixed)}/{len(fixed)} paid once.")
    print("Both serial runs paid once. These counts are not probabilities.")
    print("Open demo.html to change the order of events.")
    return int((len(rows), loss, len(fixed)) != (18, 12, 6)
               or any(len(s.charges) != 1 for s in fixed)
               or any(len(replay(BUILTINS['separate'], 'expired', p).charges) != 1
                      for p in ('11122', '22211')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--policy", choices=BUILTINS, default="separate")
    source.add_argument("--adapter", type=Path, help="trusted Python file defining recover(io)")
    parser.add_argument("--world", choices=WORLDS)
    parser.add_argument("--replay", metavar="WORD", help="one schedule, default world expired")
    parser.add_argument("--crashes", action="store_true", help="include one stop after storage")
    parser.add_argument("--json", action="store_true", help="emit one selected trace")
    parser.add_argument("--report", type=Path, help="write a new offline HTML comparison")
    args = parser.parse_args()
    policy = (runpy.run_path(str(args.adapter))["recover"] if args.adapter
              else BUILTINS[args.policy])
    if args.replay is not None:
        rows = [replay(policy, args.world or "expired", args.replay)]
    else:
        worlds = (args.world,) if args.world else WORLDS
        rows = [s for w in worlds for s in explore(policy, w, args.crashes)]
    for row in rows:
        record(row)
    if args.report:
        from report import write
        write(args.report, rows)
    witness = example(rows)
    if args.json:
        print(json.dumps(record(witness), separators=(",", ":")))
    else:
        describe(witness)
        doubles = sum(len(s.charges) > 1 for s in rows)
        unpaid = sum(not s.charges for s in rows)
        print(f"Schedules {len(rows)}   overpaid {doubles}   unpaid {unpaid}")
        if first_double(witness):
            print(f"Shortest prefix reaching two charges: {witness.path[:first_double(witness)]}")
    return int(any(len(s.charges) != 1 for s in rows))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(f"Test incomplete ({type(error).__name__}). Check policy, bounds and inputs.",
              file=sys.stderr)
        sys.exit(2)
