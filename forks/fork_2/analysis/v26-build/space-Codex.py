"""Reproduce the v26 space check from private/oro. Only disposable sources are written."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
MATRIX = runpy.run_path(str(HERE.parent / "v26-plan/matrix-Codex.py"))
PIN = MATRIX["PIN"]

# Each extraction reads current state, including reassignment during request parsing.
# The separate adapter calls proven_basket on objects without the Loom superclass.
LOOKUPS = [
    ("role", "self.roles.get(", "self.role(", 177, "    def tool_fields(",
     """    def role(self, name):
        return self.roles.get(name)

"""),
    ("numbered", "enumerate(self.items, 1)", "self.numbered()", 42, "    def has_budget(",
     """    def numbered(self):
        return enumerate(self.items, 1)

"""),
    ("item_numbers", "range(1, len(self.items) + 1)", "self.item_numbers()", 31, "    def has_budget(",
     """    def item_numbers(self):
        return range(1, len(self.items) + 1)

"""),
    ("pick_mode", "self.brief.get('pick')", "self.pick_mode", 30, "    def has_budget(",
     """    @property
    def pick_mode(self):
        return self.brief.get('pick')

"""),
    ("_observation", "reply.get('observation')", "_observation(reply)", 53, "class Runtime:",
     """def _observation(reply):
    return reply.get('observation')

"""),
    ("has_budget", "isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool)",
     "self.has_budget()", 4, "", "")
]


def build(source: str):
    report = {}
    for name, old, new, count, anchor, helper in LOOKUPS:
        start = source.index("    def per_item_budget(" if name == "has_budget" else "class Runtime:")
        stop = source.index("    def proven_basket(")
        end = source.index("    def cart_basket(", stop)
        before, left, adapter, right = source[:start], source[start:stop], source[stop:end], source[end:]
        assert left.count(old) + right.count(old) == count, name
        if helper:
            assert new not in source and source.count(anchor) == 1, name
        updated = before + left.replace(old, new) + adapter + right.replace(old, new)
        if helper:
            updated = updated.replace(anchor, helper + anchor)
        report[name] = dict(sites=count, saved=len(source.encode()) - len(updated.encode()))
        source = updated
    return source, report


def candidate(source: str) -> str:
    """Apply to the cleaned v25 text returned by matrix-Codex.py clean()."""
    return build(source)[0]


def prove(original, revised):
    additions = {name for name, *_, helper in LOOKUPS if helper}
    signatures = MATRIX["SIGNATURES"]
    expected = signatures(original)
    assert [row for row in signatures(revised) if row[0] not in additions] == expected
    # Compare every original function, including formatted prompt expressions.
    def formatted(src):
        return [ast.dump(t) for t in ast.walk(ast.parse(src)) if isinstance(t, ast.JoinedStr)]
    prompts = formatted(original)
    assert formatted(revised) == prompts
    expanded = revised
    for name, old, new, count, anchor, helper in LOOKUPS:
        if helper:
            assert expanded.count(helper) == 1
            expanded = expanded.replace(helper, "")
            assert expanded.count(new) == count
            expanded = expanded.replace(new, old)
    # The helper for the last group already exists. Inline only its new uses.
    _, old, new, count, _, _ = LOOKUPS[-1]
    result = []
    replaced = 0
    for left, right in zip(original.splitlines(True), expanded.splitlines(True), strict=True):
        if left != right:
            assert new not in left and right.count(new) == 1
            right = right.replace(new, old)
            replaced += 1
        result.append(right)
    assert replaced == count and "".join(result) == original
    return dict(inverse_exact=True, existing_signatures=len(expected), formatted_strings_equal=len(prompts))


def live_probe(path):
    mod, _ = MATRIX["OWN"]["FIXTURE"]["load"](str(path))
    obj = mod.Loom.__new__(mod.Loom)
    obj.roles, obj.brief, obj.items = {}, {}, []
    assert obj.role("cart") is None and obj.pick_mode is None
    assert not list(obj.numbered()) and not list(obj.item_numbers())
    obj.roles, obj.brief, obj.items = {"cart": "first"}, {"pick": "least"}, ["a", "b"]
    assert obj.role("cart") == "first" and obj.pick_mode == "least"
    numbered, numbers = obj.numbered(), obj.item_numbers()
    obj.items.append("c")
    assert list(numbers) == [1, 2] and list(numbered) == [(1, "a"), (2, "b"), (3, "c")]
    obj.roles["cart"], obj.brief["pick"], obj.items = "second", "most", ["x"]
    assert obj.role("cart") == "second" and obj.pick_mode == "most"
    assert list(obj.numbered()) == [(1, "x")] and list(obj.item_numbers()) == [1]
    assert mod._observation({}) is None
    for value in (None, False, True, 0, 7.5, "12", {}, ["x"]):
        assert mod._observation({"observation": value}) is value
        obj.budget = value
        assert obj.has_budget() == (isinstance(value, (int, float)) and not isinstance(value, bool))
    return dict(reassigned_state=True, mutated_state=True, iterator_and_range_semantics=True,
                observation_and_budget_values=8)


def compare(path, previous):
    checks = {}
    base = MATRIX["BUILD"]
    for script, file, args in [("duties.py", "duties-Codex.json", ["--records", previous]),
                               ("local_tests.py", "local-holds-Codex.json", [])]:
        expected = json.loads((base / file).read_bytes())
        got = json.loads(subprocess.check_output([sys.executable, "-IB", base / script, path, *args]))
        assert got.pop("source") == sha256(path.read_bytes()).hexdigest() and expected.pop("source") == PIN
        assert got == expected
        checks[script] = dict(exact_v25_output=True, passed=got["passed"])
    for script in ("v22_basket.py", "v23_choice.py"):
        out = subprocess.check_output([sys.executable, "-IB", FORK / "checks" / script, path], text=True)
        passed = sum(s.startswith(("ok ", "PASS ")) for s in out.splitlines())
        assert passed
        checks[script] = dict(passed=passed)
    return checks


def study(previous):
    raw = (FORK / "agent_v25.py").read_bytes()
    assert sha256(raw).hexdigest() == PIN
    base = MATRIX["clean"](raw.decode())
    revised, savings = build(base)
    data = revised.encode()
    assert len(data) < 900000 and len(base.encode()) - len(data) == sum(r["saved"] for r in savings.values())
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "space.py"
        path.write_bytes(data)
        return dict(frozen=PIN, cleaned_bytes=len(base.encode()), bytes=len(data), room=899999-len(data),
                    delta=len(data) - len(base.encode()), sha256=sha256(data).hexdigest(), groups=savings,
                    proof=prove(base, revised), live=live_probe(path), checks=compare(path, previous))


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2))
