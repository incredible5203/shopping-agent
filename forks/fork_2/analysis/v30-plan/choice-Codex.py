"""Small independent edits to the v29 offer path. All inputs are disposable strings."""
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014"


def source():
    raw = (FORK / "agent_v29.py").read_bytes()
    assert sha256(raw).hexdigest() == PIN
    assert raw == (FORK / "agent.py").read_bytes() == (FORK / "dist/agent.py").read_bytes()
    return raw.decode()


def offer(text, change):
    start = text.index("    def offer_choices(")
    end = text.index("\n    def choice_conflict(", start)
    return text[:start] + change(text[start:end]) + text[end:]


def once(text, before, after):
    assert text.count(before) == 1
    return text.replace(before, after)


def spelling(text):
    def edit(part):
        assert part.count("_spelled(step)") == 4
        part = part.replace("_spelled(step)", "tokens")
        part = once(part, "            match = [", """            tokens = _spelled(step) if len(self.items)>1 else None
            match = [""")
        return once(part, "            fields = {}", """            if tokens is None and ids: tokens = _spelled(step)
            fields = {}""")
    return offer(text, edit)


def empty(text):
    anchor = "            ids = self.proven_candidates(n)\n"
    return offer(text, lambda p: once(p, anchor, anchor + "            if not ids: return False\n"))


def trial(text):
    result = spelling(empty(text))
    assert result == empty(spelling(text))
    return result


def unsafe(text):
    # Negative control. A missing set of offers must never discharge a choice.
    return offer(text, lambda p: once(p, "            if not fields: return False",
                                     "            if not fields: continue"))


def arms():
    base = source()
    return {f.__name__: f(base) for f in (spelling, empty, trial, unsafe)} | {"base":base}


if __name__ == "__main__":
    print(json.dumps({k:dict(bytes=len(v.encode()), sha256=sha256(v.encode()).hexdigest())
                      for k,v in arms().items()}, indent=1))
