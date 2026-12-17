"""Separate, scoped helper trial. Keep the ingestion, observation and checkout paths untouched."""
import ast
from collections import Counter
import json
from pathlib import Path
import runpy
from statistics import median
import sys
import tempfile
from time import process_time_ns

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE/"reserve-Codex.py"))
digest = R["digest"]
HELPER = "def _is_dict(value):\n    return isinstance(value, dict)\n\n"
ANCHOR = "def _is_list(value):"
TARGETS = {
    "Request":{"bind_fits","brief_conflicts","budget_fields","gather_extras","items_of_brief",
               "read_forbidden","read_process","shared_shelf"},
    "Interview":{"message_args","grounded_needs","hear_again","note_reply","take_changes","spoken",
                 "plan_lanes","send","hear","second_look","finish_ask","take_heard","by_letters"},
    "CartLines":{"cart_calls","line_keys","count_keys","free_id_keys","cart_sets","whole_removal"},
}


def trial(source,cart=True):
    assert "_is_dict" not in source and source.count(ANCHOR)==1
    tree = ast.parse(source)
    raw = source.encode()
    offsets = [0]
    for line in raw.splitlines(keepends=True):
        offsets.append(offsets[-1]+len(line))
    edits = []
    for c in tree.body:
        if not isinstance(c,ast.ClassDef) or c.name not in TARGETS or (not cart and c.name=="CartLines"):
            continue
        for f in c.body:
            if not isinstance(f,ast.FunctionDef) or f.name not in TARGETS[c.name]:
                continue
            protected = {node for sub in ast.walk(f) if isinstance(sub,ast.JoinedStr) for node in ast.walk(sub)}
            for n in ast.walk(f):
                if not (isinstance(n,ast.Call) and n not in protected and isinstance(n.func,ast.Name)
                        and n.func.id=="isinstance" and len(n.args)==2 and not n.keywords
                        and isinstance(n.args[0],ast.Name) and isinstance(n.args[1],ast.Name)
                        and n.args[1].id=="dict" and n.lineno==n.end_lineno):
                    continue
                start = offsets[n.lineno-1]+n.col_offset
                end = offsets[n.lineno-1]+n.end_col_offset
                original = raw[start:end]
                arg = n.args[0].id
                assert original in (f"isinstance({arg}, dict)".encode(),f"isinstance({arg},dict)".encode())
                edits.append((start,end,original,f"_is_dict({arg})".encode(),c.name+"."+f.name))
    edits.sort()
    variant = raw
    for start,end,old,new,name in reversed(edits):
        assert variant[start:end]==old
        variant = variant[:start]+new+variant[end:]
    revised = variant.decode().replace(ANCHOR,HELPER+ANCHOR)
    restored = revised.replace(HELPER+ANCHOR,ANCHOR).encode()
    for start,end,old,new,name in edits:
        assert restored[start:start+len(new)]==new
        restored = restored[:start]+old+restored[start+len(new):]
    assert restored==raw
    expanded = ast.parse(revised)
    helper = next(n for n in expanded.body if isinstance(n,ast.FunctionDef) and n.name=="_is_dict")
    assert ast.dump(helper)==ast.dump(ast.parse(HELPER).body[0])
    expanded.body.remove(helper)
    class Expand(ast.NodeTransformer):
        def visit_Call(self,n):
            if isinstance(n.func,ast.Name) and n.func.id=="_is_dict":
                assert len(n.args)==1 and isinstance(n.args[0],ast.Name) and not n.keywords
                return ast.Call(func=ast.Name(id="isinstance",ctx=ast.Load()),
                                args=[n.args[0],ast.Name(id="dict",ctx=ast.Load())],keywords=[])
            return self.generic_visit(n)
    assert ast.dump(Expand().visit(expanded))==ast.dump(tree)
    return revised,dict(sites=len(edits),saved=len(raw)-len(revised.encode()),
                        methods=Counter(row[-1] for row in edits))


def change(source: str) -> str:
    return trial(source)[0]


def dialogue(source: str) -> str:
    return trial(source,cart=False)[0]


def measure(I,paths):
    agents = {k:I["F"]["load"](str(path)) for k,path in paths.items()}
    cases = I["cases"]()
    labels = ("direct","method","quoted","approved","release","noResearch",
              "veto","checkout","imperative","person","withdraw","missingDuty")
    def run(agent):
        begin = process_time_ns()
        rows = [I["exercise"](agent,cases[name],multi,route) for name in labels
                for multi in (False,True) for route in ("finish","direct")]
        return (process_time_ns()-begin)/1000, rows
    expected = run(agents["base"])[1]
    for agent in agents.values():
        assert run(agent)[1]==expected
    series = {k:[] for k in paths}
    names = list(paths)
    for j in range(len(names)*2):
        shift = j%len(names)
        order = names[shift:]+names[:shift]
        for key in order if j<len(names) else reversed(order):
            elapsed,rows = run(agents[key])
            assert rows==expected
            series[key].append(elapsed)
    return dict(unit="process CPU microseconds per 48 uninstrumented episodes",labels=labels,
                medians={k:round(median(v),3) for k,v in series.items()},batches=series)


def check(paths):
    resources = runpy.run_path(str(HERE.parent/"v28-plan/resources-Codex.py"))
    I = runpy.run_path(str(HERE.parent/"v28-build/independent-Codex.py"))
    agents = {name:I["F"]["load"](str(path)) for name,path in paths.items()}
    class Bag(dict):
        pass
    samples = [None,False,True,0,1.0,[],set(),(),{},{"amount":3},Bag(x=4),"example"]
    for k in ("dict","combined","dialogue","limits_dialogue"):
        assert all(agents[k][0]._is_dict(v)==isinstance(v,dict) for v in samples)
    wrong = sum((type(v) is dict)!=isinstance(v,dict) for v in samples)
    assert wrong
    def instrument(m):
        original = m._is_dict
        calls = Counter()
        def checked(value):
            calls[sys._getframe(1).f_code.co_qualname]+=1
            return original(value)
        m._is_dict = checked
        return calls
    tests = []
    for name in paths:
        module,act,inspect = resources["setup"](paths[name])
        counter = instrument(module) if hasattr(module,"_is_dict") else Counter()
        for case in ("schema","read","checkout"):
            for _ in range(10):
                act(case)
        assert not counter,counter
        tests.append(inspect())
    assert all(t==tests[0] for t in tests)
    cases = I["cases"]()
    probes = [(name,case,basket,route) for name,case in cases.items()
              for basket in (False,True) for route in ("direct","finish")]
    assert len(probes)==352
    evidence = {}
    for key,agent in agents.items():
        calls = instrument(agent[0]) if hasattr(agent[0],"_is_dict") else Counter()
        rows = [I["exercise"](agent,case,basket,route) for name,case,basket,route in probes]
        if key=="base":
            original = rows
        assert rows==original
        evidence[key] = dict(rows_digest=digest(json.dumps(rows,sort_keys=True)),
                             failures=Counter(e for r in rows for e in r["errors"]),
                             calls=sum(calls.values()),callers=calls,
                             receipts=sum(r["checkout"] for r in rows),
                             spent_cents=sum(r["charged"] for r in rows),
                             edits=sum(r["edits"] for r in rows),contacts=sum(len(r["contacts"]) for r in rows),
                             store_steps=sum(r["steps"] for r in rows))
    for k in ("dict","combined","dialogue","limits_dialogue"):
        assert evidence[k]["calls"]>0
    assert evidence["dict"]==evidence["combined"]
    assert evidence["dialogue"]==evidence["limits_dialogue"]
    return dict(type_probes=len(samples),wrong_exact_type=wrong,hot_probes_per_arm=30,hot_calls=0,
                compared_per_arm=len(probes),actions=evidence,timing=measure(I,paths))


def main(source):
    assert digest(source)==R["PIN"]
    fast,sites = trial(source)
    reserve = R["change"](source)
    both = change(reserve)
    assert R["change"](fast)==both
    narrow,local = trial(source,cart=False)
    assert dialogue(reserve)==R["change"](narrow)
    variants={"base":source,"limits":reserve,"dict":fast,"combined":both,
              "dialogue":narrow,"limits_dialogue":dialogue(reserve)}
    with tempfile.TemporaryDirectory() as work:
        paths={}
        for name,value in variants.items():
            path=Path(work)/(name+".py")
            path.write_text(value)
            paths[name]=path
        result=check(paths)
    return dict(arms={k:dict(bytes=len(v.encode()),sha256=digest(v),room=899999-len(v.encode()))
                      for k,v in variants.items()},edits=sites,dialogue_edits=local,independent_order=True,**result)


if __name__=="__main__":
    path = Path(sys.argv[1]) if len(sys.argv)>1 else R["FORK"]/"agent.py"
    print(json.dumps(main(path.read_text()),indent=2))
