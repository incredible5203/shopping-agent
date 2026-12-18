"""Assemble the four reversible changes on the frozen source, with isolated scope checks."""
from pathlib import Path
from itertools import combinations
from hashlib import sha256
import ast,json,runpy,sys

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE/(k+"-Codex.py")))
V,S=load("revision"),load("stock")
A,C=V["A"],V["C"]
ONE=V["once"]


def scoped(text):
    text=V["reply"](text)
    text=ONE(text,"lift=r'(?:ignore|waive)","lift=r'(?:ignore|waive|lift|remove)")
    a=text.index("                if keep or topic and (veto or grant or yes)")
    b=text.index("                    self.pay_term=active",a)
    # A specific monetary override question can stand alone on a pure amount instruction.
    # Counterexamples include an unrelated question mentioning a ceiling and negated withdrawal.
    rule=r"""                override=not limit and re.fullmatch(r'(?:the [\w ]+ exceeds [\w ]+\. )?'+query+r'(?:'+lift+r'(?: and proceed)?|pay the marked price of \d+ us cents instead|place (?:the|your) order without the \d+ cent limit)\?',question)
                preference=keep and (topic or both or waive or re.fullmatch(r'which colou?r (?:do you prefer|looks good)\?',question))
                if preference or topic and (veto or grant or yes) or yes and not (both or waive or override):
"""
    text=ONE(text,text[a:b],rule)
    return ONE(text,"if limit=='stop' or keep or yes","if limit=='stop' or preference or yes")


def surface(text):
    return C["apply"](text,"mfwx")


OPS=dict(a=V["intake"],b=scoped,s=S["apply"],c=surface)
FINAL="".join(OPS)


def apply(text,keys):
    for k in keys:text=OPS[k](text)
    return text


def diff(control,source):
    tree=ast.parse(control)
    new=ast.parse(source)
    T=A["T"]
    signatures,old,_=T["index"](tree)
    revised,after,_=T["index"](new)
    assert signatures==revised
    changed=sorted(k for k in old if ast.dump(old[k])!=ast.dump(after[k]))
    assert set(changed)=={"Request.read_budget","Request.read_request","Interview.note_reply","Interview.offer_choices"}
    for k in changed:after[k].body=old[k].body
    assert ast.dump(tree)==ast.dump(new)
    return dict(signatures=len(signatures),changed=changed)


def make(dest):
    text=V["frozen"]()
    layout,proof=A["compact"](text,3)
    arms=dict(base=A["SOURCE"]["B"]["control"](),qrsec=text)
    for count in range(5):
        for keys in combinations(OPS,count):
            arm=apply(layout,keys)
            assert arm==apply(layout,reversed(keys))
            arms["".join(keys) or "room"]=arm
    changes=diff(text,arms[FINAL])
    data=A["SOURCE"]["B"]["save"](dest,arms)
    return dict(data,selected=FINAL,components={},layout=proof,structure=changes,
                frozen=sha256(text.encode()).hexdigest())


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
