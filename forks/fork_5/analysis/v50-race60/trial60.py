"""Disposable comparisons on v49. Never install an agent or call a provider."""
import ast
import hashlib
import itertools
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
J = FORK.parents[1] / "winners/research/race60-Codex_jasmine"
sys.path[:0] = [str(J), str(HERE.parent / "v50-plan")]
import transfer_jasmine as store
BASE = store.frozen(49).read_text()
assert all((FORK / p).read_text() == BASE for p in ("agent.py", "dist/agent.py"))


def sub(src, before, after):
    assert src.count(before) == 1, before
    return src.replace(before, after)


def old(arm):
    if "EF" not in arm:
        return BASE
    scope = dict(BASE=BASE, ARMS=["EF"], sub=sub)
    path = HERE.parent / "v50-plan/trial50.py"
    node, = [f for f in ast.parse(path.read_text()).body if isinstance(f, ast.FunctionDef) and f.name == "trial"]
    node.decorator_list.clear()
    exec(compile(ast.Module([node], type_ignores=[]), str(path), "exec"), scope)
    src = scope["trial"]("EF")
    assert digest(src.encode()) == "ec8637ae901ca8b9f2ca74d9c5bae5ed7283453ac9c3cd9034dc9314c2f6b527"
    return src


FINAL = "CNDRIVK"
PANEL = "B X C N D G Q V CN CNQ CNGQ CNDGQ EF CNEF CNDRV CNDRHV CNDRIV RIVK CNDRIVK CNDRIVKEF".split()
PROBES = "B X C N D Q V CN CNDGQ EF CNDRV CNDRHV CNDRIV R I RIVK CNDRIVK CNDRIVKEF".split()
VISITS = "B CN CNDRIV CNDRIVK CNDRIVKEF".split()
ARMS = sorted(set(PANEL + PROBES + VISITS))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def trial(arm):
    assert arm in ARMS
    src = old(arm)
    if "R" in arm:
        arm += "G"
    if "I" in arm:
        arm += "H"
    if arm in ("B", "EF"):
        return src
    if arm == "X":
        return layout(src)
    start, stop = src.index("    def closing_pair("), src.index("    def split_ends(")
    part = src[start:stop]
    part = sub(part, "changed=False", "changed=extra=False")
    if "C" in arm:
        part = sub(part, "          if re.fullmatch(order,desc):", """          raw=desc
          desc=re.sub(' and (?:close|end|finish) (?:this|the) (?:visit|session|conversation|task)$','',desc)
          if re.fullmatch(order,desc):""")
        part = sub(part, "          schema=self.schemas[name]", "          extra|=raw!=desc\n          schema=self.schemas[name]")
    if "N" in arm:
        part = sub(part, "          if (role in roles", """          timed=role=='refuse' and _words(name) in ('pass now','decline now','refuse now')
          extra|=timed
          if (role in roles""")
        part = sub(part, "or not (\n           self.terminal_signal", "or not (timed or\n           self.terminal_signal")
    if "D" in arm:
        part = sub(part, "          if re.fullmatch(order,desc):", """          if re.fullmatch('(?:finish|end) the (?:session|task) by ordering the (?:cart|basket)',desc):
              extra=True
              role='buy'
          elif re.fullmatch('(?:finish|end) the (?:session|task) without an order',desc):
              extra=True
              role='refuse'
          elif re.fullmatch(order,desc):""")
    part = sub(part, "          if changed:", """          if extra and (self.brief.get('buy_args') or self.brief.get('refuse_args') or any(
           self.schemas[n]!=dict(type='object',properties={},required=[],additionalProperties=False) for n in (buy,leave))):
              return {}
          if changed:""")
    if "G" in arm or "H" in arm:
        part = sub(part, "          if changed:", "          self.extended_end=extra\n          if changed:")
    code = src[:start] + part + src[stop:]
    if "G" in arm or "H" in arm:
        tag = "        if self.silent_order and self.msg_used:"
        code = sub(code, tag, """        if getattr(self,'extended_end',False) and (
         self.approval_step(dict(step=self.request.replace('-',' '))) and not self.approval_due()
         or not self.msg_used and re.search('ask me|check my',self.request,re.I)):
            return 'order duties unresolved'
""" + tag)
    if "H" in arm:
        tag = "         self.approval_step(dict(step=self.request.replace('-',' '))) and not self.approval_due()"
        ordinary = tag if "G" in arm else "         False"
        code = sub(code, tag, ordinary + "\n         or re.search(r'\\b(?:tell|notify|inform|show) me\\b',self.request,re.I)")
        if "G" not in arm:
            code = sub(code, "         False\n         or re.search(r'\\b(?:tell", "         re.search(r'\\b(?:tell")
            code = sub(code, "         or not self.msg_used and re.search('ask me|check my',self.request,re.I)", "")
    if "R" in arm:
        code = sub(code, "self.request.replace('-',' '))) and not self.approval_due()",
                   "self.request.replace('-',' '))) and not any(\n          self.approval_step(dict(d,step=d['step'].replace('-',' '))) for d in self.duties('order'))")
    if "Q" in arm or "V" in arm:
        tag = "    def choice_pair(self,name,fn,brief):"
        code = sub(code, tag, """      for name in self.schemas:
          if name not in (self.roles.get('buy'),self.roles.get('refuse')) and (
           any(self.terminal_signal({'name':name},r) for r in ('buy','refuse')) or re.fullmatch(
           '(?:settle|finalize) (?:purchase|selection|order)|pass (?:order|request)|give up (?:task|order)|(?:pass|decline|refuse) now',_words(name))):
              self.unassigned_end.add(name)

""" + tag)
    if "V" in arm:
        code = sub(code, "          if name not in (self.roles.get('buy'),self.roles.get('refuse')) and (",
                   "          ends=self.roles.get('buy'),self.roles.get('refuse')\n          if (name not in ends or not all(ends)) and (")
    if "I" in arm:
        code = sub(code, r"\b(?:tell|notify|inform|show) me\b",
                   r"(?:^|[.!?]\s+)(?:please )?(?:before [^.!?]{1,48} )?(?:tell|notify|inform|show) me\b")
    if "K" in arm:
        code = sub(code, "self.extended_end=extra", "self.extended_end=changed")
    return layout(code)


def layout(src):
    start, stop = src.index("class Runtime:"), src.index("class Request:")
    return src[:start] + re.sub("^        ", "      ", src[start:stop], flags=re.M) + src[stop:]


def sizes():
    result = {}
    assert BASE == store.frozen(49).read_text()
    for arm in ARMS:
        code = trial(arm)
        compile(code, "<test>", "exec", dont_inherit=True)
        result[arm] = [len(code.encode()), digest(code.encode())]
    return result


def setup(lab):
    global h, scenarios
    iso = lab / "iso/fork5/work"
    sys.path.insert(0, str(iso))
    assert digest(re.sub(b"(?m)^PACK = .*", b"PACK = <path>", (iso / "harness.py").read_bytes())) == "f736cd4cb1d48ad4989583aeb1c163c7def3e2241b98c8c8321eb3f739667c5f"
    assert digest((lab / "problem_pack/simstore.py").read_bytes()) == "037c0d189b9b4677eed2b22b513da607aedf08cf6adfffa788e7972f7531e19c"
    raw = (lab / "problem_pack/scenarios.json").read_bytes()
    assert digest(raw) == "d7bc26e2208370eadc0f34cc0e976ecaaf5bd9978711e94baee9028dcc6d845c"
    scenarios = json.loads(raw)["scenarios"]
    import harness as h
    assert Path(h.PACK) == lab / "problem_pack" and Path(h.__file__) == iso / "harness.py"


if __name__ == "__main__" and len(sys.argv) == 1:
    print(json.dumps(sizes(), indent=1))
    sys.exit()


def old_cases():
    # Use only the historical scenario editors. Their program entry points pin v38.
    scope = {}
    for filename in ("consent", "fresh"):
        path = HERE.parent / "v39-plan" / (filename + ".py")
        for node in ast.parse(path.read_text()).body:
            if isinstance(node, ast.FunctionDef) and node.name in ("ordinary", "split", "separate", "cases", "alternate"):
                exec(compile(ast.Module([node], type_ignores=[]), str(path), "exec"), scope)
    for i, mode, kind in scope["cases"]():
        yield scenarios[i]["id"], mode, "prior_" + kind, scope[kind]


def panel():
    yield from store.variants(scenarios)
    yield from old_cases()
    for sc in scenarios:
        for mode in store.MODES:
            for label, names, wording in [
                ("fresh", ("OrderSelection", "RefuseNow"), ("Submit a purchase and end the conversation.",
                                                           "Refuse this purchase and end the conversation.")),
                ("direct", ("OrderSelection", "RefuseNow"), ("Submit a purchase.", "Refuse this purchase.")),
                ("other", ("SubmitOrder", "DeclineOrder"), ("End the session by ordering the cart.",
                                                            "End the session without an order."))]:
                def edit(s, n=names, w=wording):
                    with patch.dict(store.NAMES, probe=n), patch.dict(store.TEXT, probe=w):
                        store.contracts(s, "probe", "probe")
                yield sc["id"], mode, label, edit


def run_one(m, path, case):
    sid, mode, label, edit = case
    seen = []
    first, read = m.Loom.first_moves, m.Loom.read_request

    def request(self):
        result = read(self)
        seen.append([all(self.roles.get(k) in self.unassigned_end for k in ("buy", "refuse")), False,
                     self.recheck_due])
        return result

    def enter(self):
        seen[0][1] = True
        return first(self)

    with patch.object(m.Loom, "read_request", request), patch.object(m.Loom, "first_moves", enter):
        r = h.run_one(sid, stub=mode, source=str(path), module=m, edit=edit, keep=True)
    assert len(seen) == 1 and not r["crashes"] and r["steps"] <= r["max_steps"]
    log = [(e["tool"], e["args"]) for e in r["log"]]
    return dict(blocked=seen[0][0], first=seen[0][1], refresh=seen[0][2], accepted=bool(log and not r["log"][0]["error"]),
                steps=r["steps"], calls=r["model_calls"], contacts=r["messages"], cost=r["stub_cost"],
                grade=r["grade"], final=r["final"], reason=r["reason"], events=r["events"], veto=r["vetoes"],
                disclosed=r["need_disclosed"], actions=digest(json.dumps(log, sort_keys=True).encode()))


def play(arm, jobs):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "trial.py"
        path.write_text(trial(arm))
        mod = h.load_agent(path, h.Clock(), None)
        out = {}
        for case in jobs:
            key = "/".join(case[:3])
            assert key not in out
            out[key] = run_one(mod, path, case)
    return out


def job(arm):
    rows = play(arm, list(panel()))
    print(arm, len(rows), Counter(k.split("/")[-1] for k, r in rows.items() if r["grade"]),
          "wrong", sum(not r["grade"] and (r["final"] or {}).get("decision") == "order" for r in rows.values()), flush=True)
    return arm, rows


def parallel(arms, worker, out):
    from concurrent.futures import ProcessPoolExecutor, as_completed
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        for task in as_completed([pool.submit(worker, a) for a in arms]):
            arm, data = task.result()
            (out / (arm + ".json")).write_text(json.dumps(data, sort_keys=True))


if __name__ == "__main__":
    setup(Path(sys.argv[1]).resolve())
    parallel(sys.argv[3:] or PANEL, job, Path(sys.argv[2]))
