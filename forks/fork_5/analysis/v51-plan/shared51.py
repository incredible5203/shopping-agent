"""Compare provisional shared-terminal policies on the team's pinned, pre-freeze v50 trial."""
import ast
from collections import Counter
import json
from pathlib import Path
import re
import sys
import tempfile
import types
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v50"))
import pin50 as pin

T = pin.planning()
ORIGINAL = "CNDRIVK"
BASE = T.trial(ORIGINAL)
PRELIMINARY = "7b9a2fa28b1185acde650820bd1cc182282b1c930f6d3ae2800867ea60ad28c5"
assert len(BASE.encode()) == 899665 and pin.digest(BASE.encode()) == PRELIMINARY
ARMS = "B X T A AG Q AQ AGQ N AD ADN M".split()
FINAL = "M"
MAPPING = r"""      for y,n in ((a,b),(b,a)):
          if (y in ('commit','buy','order','purchase','place','checkout','pay')
           and n in ('pass','skip','withdraw','none','decline','abstain','cancel')
           and brief.get('buy_args')=={k:y} and brief.get('refuse_args')=={k:n}
           and re.fullmatch('(?:finish|conclude|end|close)(?: order| task| session| visit)?|order selection',_words(name))
           and field.get('description','') in ('',y+' or '+n+'.',n+' or '+y+'.')
           and re.fullmatch(r'(?:finish|end|close) the (?:task|session|visit): '+y+' (?:orders the (?:basket|cart)|places the order), '+n+' ends without an order[.]?',' '.join(str(fn.get('description')).lower().split()))):
              self.recheck_due=True
              return k,y,n
"""
TRUST = """      for y,n in ((a,b),(b,a)):
          if y!=n and brief.get('buy_args')=={k:y} and brief.get('refuse_args')=={k:n}:
              self.recheck_due=True
              return k,y,n
"""
BLOCK = """      for t in self.tools:
          f=t['function']
          if not buy==leave==f['name'] and re.match('(?:finish|end|close) the (?:task|session|visit):',' '.join(str(f.get('description')).lower().split())):
              self.unassigned_end.add(f['name'])
"""


def layout(code):
    for first, last in (("class _Limits:", "class Runtime:"), ("class CatalogPages:", "class Catalog(")):
        i, j = code.index(first), code.index(last)
        code = code[:i] + re.sub("^        ", "      ", code[i:j], flags=re.M) + code[j:]
    return code


def trial(arm=FINAL):
    assert arm in ARMS
    if arm == "B":
        return BASE
    s = layout(BASE)
    if "A" in arm or "T" in arm:
        tag = "      if a.casefold() in ('pass','skip','abstain','decline','cancel','no_order'):"
        body = TRUST if arm == "T" else MAPPING
        if "G" in arm:
            body = T.sub(body, "self.recheck_due=True", "self.extended_end=self.recheck_due=True")
        s = T.sub(s, tag, body + tag)
    if "Q" in arm:
        tag = "      for name in self.schemas:\n          ends=self.roles.get('buy'),self.roles.get('refuse')"
        s = T.sub(s, tag, BLOCK + tag)
    if "N" in arm:
        tag = "      for name in self.schemas:\n          ends=self.roles.get('buy'),self.roles.get('refuse')"
        narrow = T.sub(BLOCK, "(?:task|session|visit):",
                       "(?:task|session|visit): .* (?:orders the (?:basket|cart)|places the order), [a-z]+ ends without an order")
        s = T.sub(s, tag, narrow + tag)
    if arm == "M":
        tag = "      for name in self.schemas:\n          ends=self.roles.get('buy'),self.roles.get('refuse')"
        narrow = T.sub(BLOCK, "(?:finish|end|close) the (?:task|session|visit):",
                       "(?:(?:finish|end|close) the (?:task|session|visit):|to finish,) [a-z]+ "
                       "(?:orders the (?:basket|cart)|(?:places|submits) the order)(?:,| or) [a-z]+ (?:ends without an order|leaves the store)\\b")
        s = T.sub(s, tag, T.sub(narrow, "re.match('", "re.match(r'") + tag)
    if "D" in arm:
        s = T.sub(s, "              self.recheck_due=True\n              return k,y,n",
                  "              self.hold_shared=self.recheck_due=True\n              return k,y,n")
        tag = "      if self.approval_barred() and (self.approval_due() or any("
        s = T.sub(s, tag, "      if getattr(self,'hold_shared',False):\n          return 'unverified shared purchase'\n" + tag)
        tag = "      tool=self.roles.get(job)\n      if not tool or tool in self.unassigned_end:"
        s = T.sub(s, tag, "      if job=='buy' and getattr(self,'hold_shared',False):return None\n" + tag)
    return s


def static():
    path = HERE.parent / "v20-plan/core20.py"
    node, = [f for f in ast.parse(path.read_bytes()).body if isinstance(f, ast.FunctionDef) and f.name == "bytecode"]
    scope = dict(types=types)
    exec(compile(ast.Module([node], type_ignores=[]), str(path), "exec"), scope)
    x = layout(BASE)
    assert ast.dump(ast.parse(BASE)) == ast.dump(ast.parse(x))
    units = scope["bytecode"](*(compile(s, "<agent>", "exec", dont_inherit=True) for s in (BASE, x)))
    sizes = {}
    for arm in ARMS:
        b = trial(arm).encode()
        compile(b, "<agent>", "exec", dont_inherit=True)
        assert len(b) + 89 < 900000
        sizes[arm] = [len(b), pin.digest(b)]
    return dict(compiled_units=units, sizes=sizes)


def init(lab):
    global h, scenarios
    T.setup(lab)
    h, scenarios = T.h, T.scenarios


def transplant(sc, kind):
    ops = sc["interface"]["ops"]
    old = {n: spec for n, spec in ops.items() if spec["op"] in ("finish", "order", "decline")}
    out = next(iter(old.values()))["out"]
    for n in old:
        del ops[n]
    sc["tools"] = [t for t in sc["tools"] if t["function"]["name"] not in old]
    name = "CloseVisit"
    y, n, k = "purchase", "skip", "outcome"
    text = f"Close the visit: {y} places the order, {n} ends without an order."
    if kind == "legacy":
        name = "FinishTask"
        text = f"Choose {y} to place the order or {n} to decline the order."
    if kind == "ambiguous":
        text = "Preview the order and inspect delivery prices."
    if kind == "reversed":
        text = f"Close the visit: {n} places the order, {y} ends without an order."
    field = dict(type="string", enum=[n, y] if kind in ("reverse", "legacy") else [y, n])
    if kind != "legacy":
        field.update(description=f"{n} or {y}." if kind == "reverse" else f"{y} or {n}.")
    schema = dict(type="object", required=[k], properties={k: field}, additionalProperties=False)
    assert name not in ops
    ops[name] = dict(op="finish", args=dict(how=k), values=dict(order=y, decline=n), out=out)
    sc["tools"].append(dict(type="function", function=dict(name=name, description=text, parameters=schema)))


def cases():
    for sc in scenarios:
        sid = sc["id"]
        original = "shared" if any(spec["op"] == "finish" for spec in sc["interface"]["ops"].values()) else "paired"
        for mode in T.store.MODES:
            yield sid, mode, original, None
            for kind in ("new", "reverse", "legacy"):
                yield sid, mode, kind, lambda s, k=kind: transplant(s, k)


def session(mod, path, case):
    sid, mode, kind, edit = case
    switches, state, sent = [], [], []
    original = mod.Loom.split_ends

    def observe(a, brief):
        def maps():
            return [brief.get(x + "_args") for x in ("buy", "refuse")]
        before = maps()
        original(a, brief)
        switches.append([before, maps(), a.recheck_due, getattr(a, "extended_end", False)])
        state.append(a)

    def wrap(post, result, clock):
        def send(route, body):
            if route == "/environment/call":
                sent.append(body["action"]["name"])
            return post(route, body)
        return send

    with patch.object(mod.Loom, "split_ends", observe):
        r = h.run_one(sid, stub=mode, source=str(path), module=mod, edit=edit, keep=True, wrap=wrap)
    assert len(state) == 1 and not r["crashes"] and r["steps"] <= r["max_steps"], r["crashes"]
    a = state[0]
    seq = [(e["tool"], e["args"]) for e in r["log"]]
    assert sent == [t for t, args in seq]
    terms = [v for k, v in seq if k in {a.roles.get("buy"), a.roles.get("refuse")}]
    contacts = [v for k, v in seq if k == a.roles.get("ask")]
    return dict(grade=r["grade"], final=r["final"], why=r["reason"], steps=r["steps"], calls=r["model_calls"],
                messages=contacts, cost=r["stub_cost"], events=r["events"], veto=r["vetoes"], disclosed=r["need_disclosed"],
                actions=pin.digest(json.dumps(seq, sort_keys=True).encode()), ending_args=terms, decision=switches[0])


def play(arm, jobs):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "ephemeral.py"
        path.write_text(trial(arm))
        mod = h.load_agent(path, h.Clock(), None)
        out = {}
        for case in jobs:
            key = "/".join(case[:3])
            assert key not in out
            out[key] = session(mod, path, case)
    return out


def decision(r):
    return (r["final"] or {}).get("decision", "open")


def sample(arm):
    rows = play(arm, list(cases()))
    print(arm, len(rows), Counter((k.split("/")[-1], decision(r), r["grade"]) for k, r in rows.items()), flush=True)
    return rows


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(static())
    else:
        init(Path(sys.argv[1]).resolve())
        out = Path(sys.argv[2])
        out.mkdir(exist_ok=True, parents=True)
        for arm in sys.argv[3:] or ARMS:
            records = sample(arm)
            (out / (arm + ".json")).write_text(json.dumps(records, sort_keys=True))
