"""Rebuild the checkout and extraction trials from frozen v26 in a fresh directory."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = HERE.parent/"v27-plan"
FOLLOW = HERE.parent/"v27-followup"
S = runpy.run_path(str(PLAN/"space-Codex.py"))
T = runpy.run_path(str(FOLLOW/"arms-Codex.py"))
OLD = "            if want and need not in self.ref_values:\n"
NEW = """            if want and need not in self.ref_values and re.fullmatch(
                    r'(?:measurement|measuring|instrument|sensor|input|detection) (?:range|span)',_words(prop)):
"""


def narrow(source):
    assert source.count(OLD) == 1
    return source.replace(OLD, NEW)


def directional(source):
    a = "                    return True\n        return False\n\n    def purchase_hold(self):"
    b = r"""                    cap = r'\b(?:exceed\w*|at most|no (?:more|greater|higher|wider) than|less than|max(?:imum)?|or less|shorter|smaller|narrower|upper limit|limited to|below|under)\b|[<≤]'
                    return not any(re.search(cap,s,re.I) for s in [self.request]+self.shopper_words)
        return False

    def purchase_hold(self):"""
    assert source.count(a)==1
    return source.replace(a,b)


def confirmed(source):
    a = "                    return True\n        return False\n\n    def purchase_hold(self):"
    b = r"""                    text = '\n'.join([self.request]+self.shopper_words)
                    hits = list(re.finditer(unit+r'(?=$|[\s.,!?;)])',text))
                    return len(hits)==1 and hits[0].groups()==want.groups() and bool(re.search(
                        r'\b(?:must (?:cover|support|measure|reach)|that measures|(?<!not )measuring) (?:up to )?$',text[:hits[0].start()],re.I))
        return False

    def purchase_hold(self):"""
    assert source.count(a)==1
    return source.replace(a,b)


def make(work):
    base = S["frozen"]()
    previous = json.loads((PLAN/"space-Codex.json").read_bytes())
    original = json.loads((FOLLOW/"arms-Codex.json").read_bytes())
    numeric, sites = S["extract"](base,"numbers")
    prior = S["isolate"](numeric,stale=True)
    first = T["last"](prior)
    corrected = narrow(first)
    assert S["snapshot"](base)==original["control"]==previous["control"]
    assert S["snapshot"](numeric)==previous["arms"]["numbers"]
    assert S["snapshot"](prior)==previous["arms"]["selected"]
    assert S["snapshot"](first)==original["arms"]["last"]
    assert corrected.replace(NEW,OLD)==first
    assert corrected==S["isolate"](narrow(T["last"](numeric)),stale=True)
    assert corrected==S["extract"](narrow(T["last"](S["isolate"](base,stale=True))),"numbers")[0]
    assert len(corrected.encode())<900000
    assert sites==previous["numbers"]
    def formats(text):
        return [ast.dump(t) for t in ast.walk(ast.parse(text)) if isinstance(t,ast.JoinedStr)]
    assert formats(base)==formats(corrected)
    sig = S["SIG"](base)
    added = set(sites)|{"short_range","scaled"}
    assert [r for r in S["SIG"](corrected) if r[0] not in added or r in sig]==sig
    bounded = directional(corrected)
    # Share only the simple list checks. Keep the dictionary and text checks inline.
    kinds = S["GUARDS"]["shapes"]
    kinds.clear()
    kinds["_is_list"] = "list"
    lists, shapes = S["extract"](prior, "shapes")
    candidate, same = S["extract"](bounded,"shapes")
    assert shapes==same
    assert candidate==directional(narrow(T["last"](lists)))
    assert len(candidate.encode())<900000
    assert formats(base)==formats(candidate)
    assert [r for r in S["SIG"](candidate) if r[0] not in added|set(shapes) or r in sig]==sig
    evidence = confirmed(corrected)
    actual, stats = S["extract"](evidence,"shapes")
    assert stats==shapes and actual==confirmed(narrow(T["last"](lists)))
    assert len(actual.encode())<900000 and formats(base)==formats(actual)
    assert [r for r in S["SIG"](actual) if r[0] not in added|set(shapes) or r in sig]==sig
    sources = dict(numbers=numeric,prior=prior,planned=first,corrected=corrected,
                   lists=lists,bounded=bounded,candidate=candidate,evidence=evidence,actual=actual)
    work.mkdir(parents=True,exist_ok=False)
    for name,value in sources.items():
        compile(value,name,"exec")
        (work/(name+".py")).write_text(value)
    return dict(control=S["snapshot"](base), trials={k:S["snapshot"](s) for k,s in sources.items()},
                numbers=sites, lists=shapes, inverse_byte_exact=True, original_signatures_preserved=len(sig),
                unchanged_formatted_expressions=len(formats(base)), application_order_equal=True)


if __name__=="__main__":
    print(json.dumps(make(Path(sys.argv[1])),indent=2))
