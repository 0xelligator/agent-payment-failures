"""Populate the standalone viewer from measured model traces."""

import json
from pathlib import Path

from policies import BUILTINS
from race import WORLDS, explore
from retry import record

TEMPLATE = Path(__file__).with_name("demo.html")
MARK = "const DATA = "


def dataset():
    return {name: [record(s) for w in WORLDS for s in explore(policy, w, True)]
            for name, policy in BUILTINS.items()}


def build(rows=None):
    data = dataset()
    if rows is not None:
        data = {"custom": [record(s) for s in rows], **data}
    html = TEMPLATE.read_text(encoding="ascii")
    before, previous = html.split(MARK)
    _, after = previous.split("\n", 1)
    payload = json.dumps(data, separators=(",", ":"), ensure_ascii=True)
    return before + MARK + payload.replace("<", r"\u003c") + ";\n" + after


def write(target, rows):
    content = build(rows)
    with target.open("x", encoding="ascii", newline="\n") as out:
        out.write(content)


if __name__ == "__main__":
    TEMPLATE.write_text(build(), encoding="ascii", newline="\n")
