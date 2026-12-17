"""Reproduce the v25 cleanup and factor the tested working copy into independent arms."""
from hashlib import sha256
from pathlib import Path
import ast
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3"


def fingerprint(data):
    return dict(sha256=sha256(data).hexdigest(), bytes=len(data), room=899999-len(data))


def splice(old, new):
    # The choice parser and the evidence check are the only two independent choice edits.
    for left, right in (("read_process", "keep_messages"), ("offer_choices", "choice_conflict")):
        first = "    def " + left + "("
        stop = "    def " + right + "("
        old_start = "    def choice_steps(" if left == "read_process" and "    def choice_steps(" in old else first
        new_start = "    def choice_steps(" if left == "read_process" and "    def choice_steps(" in new else first
        assert old.count(old_start) == new.count(new_start) == new.count(stop) == old.count(stop) == 1
        old = old[:old.index(old_start)] + new[new.index(new_start):new.index(stop)] + old[old.index(stop):]
    return old


def signatures(raw):
    return [(fn.name, ast.dump(fn.args), ast.dump(fn.returns) if fn.returns else None)
            for fn in ast.walk(ast.parse(raw)) if isinstance(fn, ast.FunctionDef)]


def stage(target, candidate):
    target.mkdir(parents=True, exist_ok=True)
    lib = runpy.run_path(str(HERE.parent / "v25-plan/space-Codex.py"))
    raw = lib["original"]
    first, annotations = lib["lib"]["local_types"](raw)
    first, groups = lib["grouping"](first)
    edited, cleanup = runpy.run_path(str(HERE / "cleanup.py"))["build"](first)
    assert lib["shape"](lib["check"](raw)) == lib["shape"](lib["check"](edited))
    assert signatures(raw) == signatures(edited)
    combo = candidate.read_bytes()
    assert fingerprint(combo)["sha256"] == PIN
    a, b = edited.decode(), combo.decode()
    choices, local = splice(a, b), splice(b, a)
    assert splice(local, choices) == b and splice(choices, local) == a
    # Keep only final-step handoff visible. Return the original checkout and edit feedback.
    reminder = "        if self.held_call:\n            return text + ' Resolve the hold before retrying.'\n"
    reply = "            if self.held_call:\n                return 'Not sent: ' + self.held_call"
    assert local.count(reminder) == local.count(reply) == 1
    handoff = local.replace(reminder, "").replace(reply, "            if self.checkout_blocked:\n"
        "                return 'The checkout was held without using a step: ' + self.checkout_blocked")
    arms = {}
    for key, data in dict(base=raw, clean=edited, p1only=choices.encode(), localonly=local.encode(),
                          handoff=handoff.encode(), combo=combo).items():
        assert len(data) < 900000
        with (target / (key + ".py")).open("xb") as f:
            f.write(data)
        arms[key] = fingerprint(data)
    return dict(arms=arms, annotations=annotations, groups=groups, cleanup=cleanup,
                identical_executable_shape=True, identical_signatures=len(signatures(raw)))


if __name__ == "__main__":
    print(json.dumps(stage(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
