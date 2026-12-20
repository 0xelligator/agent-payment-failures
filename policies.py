"""Small buyer policies. Each call to io is one scheduling point."""


def fresh(io):
    """Sign a different authorization after every timeout."""
    io.send(io.fresh)


def separate(io):
    """Replay A while live. After expiry, read and save in two steps."""
    if not io.expired_unused:
        io.send("A")
        return
    token = io.read()
    if token is None:
        token = io.fresh
        io.save(token)
    io.send(token)


def atomic(io):
    """Get the winning authorization before sending anything."""
    token = io.claim(io.fresh) if io.expired_unused else "A"
    io.send(token)


def hold(io):
    """A control that avoids duplicate charges by doing no work."""
    return


BUILTINS = {"separate": separate, "atomic": atomic, "fresh": fresh, "hold": hold}
