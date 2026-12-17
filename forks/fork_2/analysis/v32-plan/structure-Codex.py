"""Independent syntax, executable scope and dispatch footprint. No trial transform imports."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import ast, difflib, json, runpy, subprocess, sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE.parent/"v31-build/structure-Codex.py"))
blocks,index,dump,callers=[S[k] for k in ("blocks","index","dump","callers")]
PIN="1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c"
TARGET={"Interview.offer_choices","Interview.note_reply"}
H=lambda b:sha256(b).hexdigest()


def shape(prior,raw):
    old,new=map(ast.parse,(prior,raw))
    prior_defs,a,_=index(old)
    current_defs,b,_=index(new)
    assert current_defs==prior_defs and a.keys()==b.keys()
    assert {k for k in a if dump(a[k])!=dump(b[k])}==TARGET
    sites={n:callers(b,{n}) for n in ("offer_choices","note_reply","record_spending","purchase_hold")}
    for n,calls in sites.items():assert calls==callers(a,{n})
    def writes(fn):
        return Counter(v.attr for v in ast.walk(fn) if isinstance(v,ast.Attribute) and
            isinstance(v.ctx,ast.Store) and ast.unparse(v.value)=="self")
    delta={}
    for k in sorted(TARGET):
        before,after=writes(a[k]),writes(b[k])
        assert not before-after
        delta[k]=dict(after-before)
    assert delta=={"Interview.offer_choices":{"pay_term":1},"Interview.note_reply":{"payment_context":1,"mandate":1}}
    reply=b["Interview.note_reply"]
    delivery,=[node for node in reply.body if isinstance(node,ast.If) and ast.unparse(node.test)=="not self.reply_failed"]
    refs=[n for n in ast.walk(reply) if isinstance(n,ast.Attribute) and n.attr=="payment_context"]
    assert len(refs)==1 and refs[0] in set(ast.walk(delivery))
    scope,=[n for n in delivery.body if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="scoped"]
    assert ast.unparse(scope.value).startswith("direct and getattr(self, 'payment_context', True) and ")
    order=[ast.unparse(n) for n in delivery.body]
    def where(text):
        k,=[i for i,line in enumerate(order) if line.startswith(text)]
        return k
    assert where("self.record_spending")<where("scoped =")<where("self.payment_context = bool(scoped)")<where("if scoped or")
    assert where("if limit == '' and order_turn")<where("if order_turn and ('stock', 1)")<where("if self.cancelled_order")
    inventory={}
    for label,kind in (("imports",(ast.Import,ast.ImportFrom)),("formatted",ast.JoinedStr)):
        def count(tree):return Counter(dump(t) for t in ast.walk(tree) if isinstance(t,kind))
        assert count(old)==count(new)
        inventory[label]=sum(count(old).values())
    for k in TARGET:b[k].body=a[k].body
    assert dump(new)==dump(old)
    return dict(signatures=len(prior_defs),calls=sites,added_writes=delta,**inventory)


def main(root):
    original=(root/"base.py").read_bytes()
    proposed=(root/"dtos.py").read_bytes()
    assert H(original)==S["FINAL"] and H(proposed)==PIN and len(proposed)==899817
    for p in ("agent.py","dist/agent.py"):
        assert original==subprocess.check_output(["git","show","238619bab:forks/fork_2/"+p],cwd=HERE)
    report=shape(original,proposed)
    old,new=map(blocks,(original,proposed))
    prefix="Interview.note_reply.<locals>.<genexpr>"
    assert old.keys()<=new.keys()
    changed=sorted(k for k in old if new[k]!=old[k])
    added=sorted(set(new)-set(old))
    assert set(changed)==TARGET|{prefix+"#3"} and added==[prefix+"#"+str(n) for n in range(4,8)]
    assert old[prefix+"#3"]==new[prefix+"#7"]
    before,after=original.splitlines(True),proposed.splitlines(True)
    edits=[a for a in difflib.SequenceMatcher(None,before,after,autojunk=False).get_opcodes() if a[0]!="equal"]
    parts=[dict(first=m+1,last=n,delta=len(b"".join(after[m:n]))-len(b"".join(before[i:j]))) for _,i,j,m,n in edits]
    for _,i,j,m,n in reversed(edits):after[m:n]=before[i:j]
    assert b"".join(after)==original and sum(r["delta"] for r in parts)==2192
    rejected=[]
    for label,x,y in (("lost question history",b"scoped=direct and getattr(self,'payment_context',True) and ",b"scoped=direct and "),
         ("wrong latch",b"self.payment_context=bool(scoped)",b"self.payment_context=True"),
         ("missing amount restore",b"self.pay_term = prior_term",b"prior_term = None")):
        assert proposed.count(x)==1
        try:shape(original,proposed.replace(x,y))
        except AssertionError:rejected.append(label)
        except ValueError:rejected.append(label)
    assert len(rejected)==3
    return dict(pin=PIN,**report,old_compiled=len(old),new_compiled=len(new),changed=changed,
                added=added,restored_generator=True,edits=parts,detected=rejected)


if __name__=="__main__":
    assert __debug__
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
