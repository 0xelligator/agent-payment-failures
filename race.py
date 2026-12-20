"""Enumerate bounded, deterministic interleavings of two buyer callbacks."""

from dataclasses import dataclass, replace
from typing import NamedTuple

WORLDS = ("expired", "lost", "late")
LIMIT = 4


class Step(NamedTuple):
    actor: str
    op: str
    token: str | None
    result: str | None


@dataclass(frozen=True)
class State:
    world: str
    path: str = ""
    steps: tuple = ()
    slot: str | None = None
    charges: tuple = ()


class Pause(BaseException):
    """Stop the callback at its next unexecuted operation."""


class Buyer:
    """Replay only the caller's own observations. Input policies must be pure."""

    def __init__(self, worker, world, history):
        self.fresh = {"1": "B", "2": "C"}[worker]
        self.expired_unused = world == "expired"
        self._history = iter(history)
        self._known = {"A", self.fresh}

    def _call(self, op, token=None):
        if op != "read" and (type(token) is not str or token not in self._known):
            raise ValueError("unknown authorization")
        step = next(self._history, None)
        if step is None:
            raise Pause(op, token)
        if (op, token) != (step.op, step.token):
            raise ValueError("policy changed the recorded prefix")
        if op in ("read", "claim") and step.result:
            self._known.add(step.result)
        return step.result

    def read(self):
        return self._call("read")

    def save(self, token):
        return self._call("save", token)

    def claim(self, token):
        return self._call("claim", token)

    def send(self, token):
        return self._call("send", token)


def pending(policy, state, worker):
    history = [s for s in state.steps if s.actor == worker]
    buyer = Buyer(worker, state.world, history)
    try:
        if policy(buyer) is not None:
            raise ValueError("policy must return None")
    except Pause as pause:
        if len(history) >= LIMIT:
            raise ValueError("operation limit exceeded")
        return pause.args
    if next(buyer._history, None) is not None:
        raise ValueError("policy stopped before the recorded prefix")
    return None


def move(state, actor, op, token, crash=False):
    slot, charges = state.slot, state.charges
    if op == "read":
        result = slot
    elif op == "save":
        slot, result = token, None
    elif op == "claim":
        slot = result = slot or token
    elif op == "send":
        if token == "A" and state.world == "expired":
            result = "expired"
        elif token in charges:
            result = "duplicate"
        else:
            result = "paid"
            charges += (token,)
    else:
        raise ValueError("unknown operation")
    mark = {"1": "X", "2": "Y"}[actor] if crash else actor
    step = Step(actor, op, token, result)
    return replace(state, path=state.path + mark, steps=state.steps + (step,),
                   slot=slot, charges=charges)


def successors(policy, state, crashes):
    for worker, stop in (("1", "X"), ("2", "Y")):
        if stop in state.path:
            continue
        action = pending(policy, state, worker)
        if action is None:
            continue
        yield move(state, worker, *action)
        if (crashes and action[0] in ("save", "claim")
                and not set("XY").intersection(state.path)):
            yield move(state, worker, *action, crash=True)
    if state.world == "late" and "L" not in state.path:
        yield move(state, "L", "send", "A")


def explore(policy, world, crashes=False):
    """Enumerate every complete scheduling word without merging histories."""
    if world not in WORLDS:
        raise ValueError("unknown world")
    todo = [State(world)]
    while todo:
        state = todo.pop()
        children = list(successors(policy, state, crashes))
        if children:
            todo.extend(reversed(children))
        else:
            yield state


def replay(policy, world, path):
    if world not in WORLDS:
        raise ValueError("unknown world")
    state = State(world)
    for mark in path:
        choices = {s.path[-1]: s for s in successors(policy, state, True)}
        if mark not in choices:
            raise ValueError("impossible schedule")
        state = choices[mark]
    if any(successors(policy, state, True)):
        raise ValueError("incomplete schedule")
    return state


def first_double(state):
    paid = [i for i, step in enumerate(state.steps, 1) if step.result == "paid"]
    return paid[1] if len(paid) > 1 else None


def example(states):
    """Prefer a shortest prefix to a second charge. Show unpaid runs next."""
    def rank(s):
        count = len(s.charges)
        return (0 if count > 1 else 1 if count == 0 else 2,
                first_double(s) or len(s.steps), len(s.steps), s.path)
    return min(states, key=rank)
