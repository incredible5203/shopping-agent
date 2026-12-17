"""Pin v26 and construct offline study arms. Run with a fresh scratch directory."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
FROZEN = FORK / "agent_v26.py"
PIN = "11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221"
SIG = runpy.run_path(str(HERE.parent / "v25-build/stages.py"))["signatures"]
ANCHOR = "def _codes(text: Any)"
GUARDS = {
    "numbers": {"_numeric": "(int, float)", "_integer": "int", "_scalar": "(str, int, float)"},
    "shapes": {"_is_dict": "dict", "_is_text": "str", "_is_list": "list"},
}
INSERT = "        trial = copy.copy(self)\n        trial.full = {**self.full,**dict(pairs)}\n"


def frozen():
    raw = FROZEN.read_bytes()
    assert len(raw) == 899988 and sha256(raw).hexdigest() == PIN
    assert json.loads(FROZEN.with_suffix(".json").read_bytes())["artifact"]["sha256"] == PIN
    return raw.decode()


def extract(source, group):
    # Match adjacent predicates on a local name only. Never collapse two lookups or
    # move an intervening operation. Check that edits land in executable expressions.
    tree = ast.parse(source)
    protected = set()
    functions = {}
    starts = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            for line in range(node.lineno, node.end_lineno+1):
                functions[line] = node.name
        if isinstance(node, ast.JoinedStr) or (isinstance(node, ast.FunctionDef) and
                node.name in ("think", "context", "call", "proven_basket", "compare_gap", "gap_state")):
            protected.update(range(node.lineno, node.end_lineno+1))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "isinstance":
            starts.add((node.lineno, node.col_offset))
    # Only an AND with both exact adjacent operands can be shortened. In
    # particular, a leading negation of the first call changes the semantics.
    if group == "numbers":
        starts = {(left.lineno, left.col_offset) for op in ast.walk(tree)
                  if isinstance(op, ast.BoolOp) and isinstance(op.op, ast.And)
                  for left, right in zip(op.values, op.values[1:])
                  if isinstance(left, ast.Call) and isinstance(right, ast.UnaryOp)
                  and isinstance(right.op, ast.Not) and isinstance(right.operand, ast.Call)
                  and (left.lineno, left.col_offset) in starts}
    source_lines = source.splitlines(keepends=True)
    lines = source_lines.copy()
    stats, helpers = {}, []
    for name, kind in GUARDS[group].items():
        assert not re.search(r"\b"+name+r"\(", source)
        body = "isinstance(value, "+kind+")"
        if group == "numbers":
            body += " and not isinstance(value, bool)"
        helper = f"def {name}(value):\n    return {body}\n\n"
        helpers.append(helper)
        original = lambda x: body.replace("value", x)
        pattern = re.compile(re.escape(body).replace("value", r"(\w+)", 1).replace("value", r"\1"))
        count = Counter()
        saved = -len(helper.encode())
        for i, line in enumerate(lines, 1):
            if i in protected:
                continue
            for match in reversed(list(pattern.finditer(line))):
                operand = match[1]
                before = source_lines[i-1]
                occurrence = line[:match.start()].count(match[0])
                offset = [m.start() for m in re.finditer(re.escape(match[0]), before)][occurrence]
                assert (i, len(before[:offset].encode())) in starts and operand.isidentifier()
                assert original(operand) == match[0]
                new = name+"("+operand+")"
                line = line[:match.start()]+new+line[match.end():]
                saved += len(match[0])-len(new)
                count[functions[i]] += 1
            lines[i-1] = line
        assert saved > 0
        stats[name] = dict(sites=sum(count.values()), saved=saved, callers=sorted(count))
    anchor = "def _is_dict(value)" if group == "numbers" and "def _is_dict(value)" in source else ANCHOR
    assert source.count(anchor) == 1
    revised = "".join(lines).replace(anchor, "".join(helpers)+anchor)
    reverse = revised.replace("".join(helpers)+anchor, anchor)
    for (name, kind), helper in zip(GUARDS[group].items(), helpers, strict=True):
        expr = helper.split("return ")[1].strip()
        reverse, sites = re.subn(r"\b"+re.escape(name)+r"\((\w+)\)", lambda m:expr.replace("value", m[1]), reverse)
        assert sites == stats[name]["sites"]
    assert reverse == source
    assert len(source.encode()) - len(revised.encode()) == sum(v["saved"] for v in stats.values())
    return revised, stats


def isolate(source, cache=True, trace=True, stale=False):
    assert source.count(INSERT) == 1
    add = ""
    if cache:
        add += "        trial.bindings = "+("getattr(self,'bindings',{}).copy()" if stale else "{}")+"\n"
    if trace:
        add += "        trial.trace = self.trace.copy()\n"
    return source.replace(INSERT, INSERT+add)


def snapshot(text):
    raw = text.encode()
    return dict(bytes=len(raw), sha256=sha256(raw).hexdigest(), room=899999-len(raw))


def cases(ns):
    class Count(int):
        pass
    class Label(str):
        pass
    class Bag(dict):
        pass
    class Pack(list):
        pass
    class DecimalPart(float):
        pass
    values = (True, False, None, 0, 1, -3, 0.0, -0.5, float("nan"), float("inf"),
              "", "2", {}, [], (), set(), Count(1), Label("c"), Bag(), Pack(), DecimalPart(3))
    specs = {"_numeric": (int, float), "_integer": int, "_scalar": (str,int,float),
             "_is_dict": dict, "_is_text": str, "_is_list": list}
    failures = Counter()
    for function, kinds in specs.items():
        for v in values:
            expected = isinstance(v, kinds) and not isinstance(v, bool)
            assert ns[function](v) is expected
            failures["allow_bool"] += (isinstance(v, kinds) != expected)
            failures["exact_type"] += ((type(v) in (kinds if isinstance(kinds, tuple) else (kinds,))) != expected)
    assert min(failures.values()) > 0
    return dict(values=len(values), comparisons=len(values)*len(specs), mismatches=0, unsafe_mismatches=failures)


def materialize(work):
    base = frozen()
    assert all((FORK / name).read_bytes() == base.encode() for name in ("agent.py", "dist/agent.py"))
    numeric, n = extract(base, "numbers")
    shapes, d = extract(base, "shapes")
    both, d2 = extract(numeric, "shapes")
    assert d == d2 and extract(shapes, "numbers")[0] == both
    sig = SIG(base)
    assert [row for row in SIG(both) if row[0] not in n|d] == sig
    def strings(s):
        return [ast.dump(t) for t in ast.walk(ast.parse(s)) if isinstance(t, ast.JoinedStr)]
    assert strings(base) == strings(both)
    arms = dict(numbers=numeric, shapes=shapes, combined=both, cache=isolate(base, trace=False),
                trace=isolate(base, cache=False), isolation=isolate(base), copied_cache=isolate(base, stale=True),
                blank_numeric=isolate(numeric), reserve=isolate(both),
                copied_only=isolate(base,trace=False,stale=True), selected=isolate(numeric,stale=True))
    work.mkdir(parents=True, exist_ok=True)
    for name, src in arms.items():
        path = work / (name+".py")
        assert not path.exists()
        path.write_text(src)
    # Use the repository's offline module loader to provide the local proxy stub.
    ns = runpy.run_path(str(HERE.parent / "v26-plan/matrix-Codex.py"))
    mod, _ = ns["OWN"]["FIXTURE"]["load"](str(work/"combined.py"))
    guards = cases(vars(mod))
    words = Counter(re.findall(r"\b\w+\b",base))
    funcs = [x for x in ast.walk(ast.parse(base)) if isinstance(x,ast.FunctionDef)]
    groups = Counter(tuple(ast.dump(stmt) for stmt in fn.body) for fn in funcs)
    return dict(control=snapshot(base), arms={k:snapshot(v) for k,v in arms.items()},
                scan=dict(functions=len(funcs), single_mention=sorted(f.name for f in funcs
                        if words[f.name]==1 and not f.name.startswith("__")),
                        identical_function_bodies=sum(n>1 for n in groups.values())),
                numbers=n, shapes=d, probes=guards, reverse_byte_exact=True, existing_signatures=len(sig),
                formatted_strings_equal=len(strings(base)), independent_order_equal=True)


if __name__ == "__main__":
    print(json.dumps(materialize(Path(sys.argv[1])), indent=2))
