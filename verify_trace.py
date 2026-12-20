"""Check one synthetic witness without importing the scheduler or policy."""

import json
import sys


def require(condition):
    if not condition:
        raise ValueError("invalid trace")


def check(doc):
    require(set(doc) == {"world", "path", "steps", "charges"})
    world, path, steps = doc["world"], doc["path"], doc["steps"]
    require(world in ("lost", "late", "expired") and type(path) is str)
    require(isinstance(steps, list) and len(steps) == len(path) <= 9)
    require(path.count("L") == int(world == "late"))
    require(path.count("X") + path.count("Y") <= 1)
    allowed = {"1": {"A", "B"}, "2": {"A", "C"}, "L": {"A"}}
    remaining = {"1": 4, "2": 4, "L": 1}
    register, paid = None, []
    for mark, row in zip(path, steps):
        require(isinstance(row, list) and len(row) == 4)
        actor, op, token, result = row
        require(mark in "12XYL" and actor == {"X": "1", "Y": "2"}.get(mark, mark))
        require(remaining[actor] > 0)
        remaining[actor] -= 1
        if mark in "XY":
            require(op in ("save", "claim"))
            remaining[actor] = 0
        if actor == "L":
            require(op == "send")
        if op == "read":
            require(token is None and result == register)
        else:
            require(token in allowed[actor])
            if op == "save":
                require(result is None)
                register = token
            elif op == "claim":
                if register is None:
                    register = token
                require(result == register)
            else:
                require(op == "send")
                if world == "expired" and token == "A":
                    require(result == "expired")
                elif token in paid:
                    require(result == "duplicate")
                else:
                    require(result == "paid")
                    paid.append(token)
        if op in ("claim", "read") and result is not None:
            allowed[actor].add(result)
    require(paid == doc["charges"])
    return len(paid)


if __name__ == "__main__":
    try:
        count = check(json.load(sys.stdin))
    except (ValueError, KeyError, TypeError, RecursionError):
        print("INVALID TRACE")
        sys.exit(2)
    print(f"VALID TRACE   charges={count}   total={count * 100}   target=100")
