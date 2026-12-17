"""Independent v30 comparison. No candidate transformation or generator imported."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import ast, json, runpy, sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
OLD=runpy.run_path(str(HERE.parent/"v29-build/independent-Codex.py"))
PIN="d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014"
FINAL="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
PATTERN="5d612c79f9246cbe753e9a617fa989fc5eacae2efb108a7918261e353bd93820"
TARGET={"Interview.note_reply","Interview.offer_choices"}
H=lambda b:sha256(b).hexdigest()
dump,finger,blocks=OLD["dump"],OLD["finger"],OLD["blocks"]


def installed():
    prior=(FORK/"agent_v29.py").read_bytes()
    source=(FORK/"agent.py").read_bytes()
    raw=(FORK/"dist/agent.py").read_bytes()
    assert len(raw)==896335<900000 and raw==raw.decode("utf-8").encode("utf-8")
    assert source==raw and H(raw)==FINAL
    assert H(prior)==PIN and len(prior)==895921
    return prior,raw


def revert(methods):
    # The new full match must be the next alternative after the quoted-text exception.
    fn=methods["Interview.note_reply"]
    delivered,=[s for s in fn.body if isinstance(s,ast.If) and ast.unparse(s.test)=="not self.reply_failed"]
    parent,=[s for s in ast.walk(delivered) if isinstance(s,ast.If) and s.lineno==8633]
    assert len(parent.body)==1 and isinstance(parent.body[0],ast.Pass)
    branch,=parent.orelse
    assert branch.lineno==8635 and isinstance(branch,ast.If) and isinstance(branch.test.op,ast.And)
    limited,match=branch.test.values
    assert ast.unparse(limited)=="limit in ('hold', 'stop')"
    assert ast.unparse(match.func)=="re.fullmatch" and not match.keywords
    regex,word=match.args
    assert H(regex.value.encode())==PATTERN and ast.unparse(word)=="w"
    assert len(branch.body)==1 and isinstance(branch.body[0],ast.Pass) and branch.body[0].lineno==8636
    assert len(branch.orelse)==1 and branch.orelse[0].lineno==8637
    parent.orelse=branch.orelse

    fn=methods["Interview.offer_choices"]
    group,=[s for s in fn.body if isinstance(s,ast.For) and ast.unparse(s.target)=="(step, p)"]
    statements=group.body
    for ix,expected in [(1,"tokens = _spelled(step) if len(self.items)>1 else None"),
                        (7,"if not ids: return False"),
                        (8,"if tokens is None and ids: tokens = _spelled(step)")]:
        assert dump(statements[ix])==dump(ast.parse(expected).body[0])
    assert ast.unparse(statements[6])=="ids = self.proven_candidates(n)"
    assert ast.unparse(statements[9])=="fields = {}"
    del statements[7:9]
    del statements[1]
    class Restore(ast.NodeTransformer):
        def visit_Name(self,n):
            if n.id!="tokens":return n
            assert isinstance(n.ctx,ast.Load)
            refs.append(n.lineno)
            return ast.parse("_spelled(step)",mode="eval").body
    refs=[]
    Restore().visit(group)
    assert sorted(refs)==[7910,7938,7942,7947]
    return regex.value


def sites(methods):
    return [(k,ast.unparse(c)) for k,fn in methods.items() for c in ast.walk(fn)
            if isinstance(c,ast.Call) and getattr(c.func,"attr","") in {"note_reply","offer_choices"}]


def inventory(tree,kind):
    return [dump(n) for n in sorted((n for n in ast.walk(tree) if isinstance(n,kind)),
                                     key=lambda n:(n.lineno,n.col_offset))]


def strings(tree):
    return Counter(n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and type(n.value)==str)


def main():
    before,raw=installed()
    old,new=map(ast.parse,(before,raw))
    signatures,methods,_=OLD["index"](old)
    updated,functions,_=OLD["index"](new)
    assert signatures==updated and methods.keys()==functions.keys()
    assert {k for k in methods if dump(methods[k])!=dump(functions[k])}==TARGET
    calls=sites(methods)
    assert calls==sites(functions) and len(calls)==5
    imports=inventory(old,(ast.Import,ast.ImportFrom))
    formats=inventory(old,ast.JoinedStr)
    assert imports==inventory(new,(ast.Import,ast.ImportFrom)) and formats==inventory(new,ast.JoinedStr)
    prior,current=strings(old),strings(new)
    regex=revert(functions)
    assert current==prior+Counter(["hold","stop",regex])
    assert dump(new)==dump(old)
    a,b=blocks(before),blocks(raw)
    assert a.keys()==b.keys() and len(a)==2089
    delta={k for k in a if a[k]!=b[k]}
    assert delta==TARGET|{"Interview.offer_choices.<locals>.rank","Interview.offer_choices.<locals>.<genexpr>#3"}
    faults={}
    displaced=raw.replace(b"if not ids: return False\n            if tokens",b"if len(ids)<2: return False\n            if tokens")
    assert displaced!=raw
    try:revert(OLD["index"](ast.parse(displaced))[1])
    except AssertionError:faults["misplaced empty guard"]=True
    else:raise AssertionError("Wrong pool boundary escaped detection")
    altered=raw.replace(b"You prepare a shopping task",b"You prepare another shopping task",1)
    assert altered!=raw and strings(ast.parse(altered))!=current
    faults["changed prompt"]=True
    changes=raw.replace(b"if self.left()<=1 and (not self.process",b"if self.left()<=2 and (not self.process")
    altered=blocks(changes)
    assert {k for k in b if b[k]!=altered.get(k)}=={"Ending.refresh_checkout"}
    faults["earlier refresh cutoff"]=True
    return dict(control=H(before),installed=H(raw),working_equals_dist=True,bytes=len(raw),added_bytes=len(raw)-len(before),
                room=899999-len(raw),signatures=len(signatures),functions=len(methods),signature_hash=finger(signatures),
                call_sites=calls,imports=len(imports),formatted_strings=len(formats),preserved_strings=sum(prior.values()),
                extra_literals=["hold","stop",PATTERN],reversed_ast=finger(dump(new)),original_ast=finger(dump(old)),
                compiled=dict(old=len(a),new=len(b),unchanged=len(a)-len(delta),changed=sorted(delta),
                              control=finger(a),candidate=finger(b),
                              ignored=["source path","first line","line and position tables"]),
                detected=faults,python=sys.version.split()[0])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(),indent=1))
