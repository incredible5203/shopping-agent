"""One private experiment on a string containing the local train control."""


def patch(source: str) -> str:
    """Make an already recorded structured withdrawal idempotent on its own line."""
    start = source.index("    def change_needs(self,got,lines,changed):")
    end = source.index("    @_soft('')", start)
    body = source[start:end]
    for old, new in [
        ("        added=set()\n", ""),
        ("            added.add(need)\n", ""),
        ("            live=[m", "            if target in item.dropped:continue\n            live=[m"),
        ("            hit=[m for m in live if m==target]", "            hit=[target]if target in live else[]"),
        ("            if need in item.dropped:", "            while need in item.dropped:"),
    ]:
        assert body.count(old) == 1, old
        body = body.replace(old, new)
    return source[:start] + body + source[end:]
