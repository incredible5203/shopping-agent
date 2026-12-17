"""Independent syntax, caller, reversible source and executable checks."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import ast, difflib, json, runpy, sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
TOOLS=runpy.run_path(str(HERE.parent/"v29-build/independent-Codex.py"))
blocks,index,finger,dump=[TOOLS[k] for k in ("blocks","index","finger","dump")]
PIN="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
FINAL="95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30"
TARGET={"Request.record_spending","Interview.note_reply","Interview.offer_choices"}
NEW="Request.same_instruction"
H=lambda x:sha256(x).hexdigest()


def installed():
    prior=(FORK/"agent_v30.py").read_bytes()
    source=(FORK/"agent.py").read_bytes()
    raw=(FORK/"dist/agent.py").read_bytes()
    assert len(raw)==897625<900000 and raw==raw.decode("utf-8").encode("utf-8")
    assert raw==source and H(raw)==FINAL
    assert H(prior)==PIN and len(prior)==896335
    return prior,raw


def hunks(prior,raw):
    old,new=prior.splitlines(True),raw.splitlines(True)
    edits=[a for a in difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes() if a[0]!="equal"]
    labels=["shared matcher","retention","snapshot","restoration","timing","continuity","denial"]
    assert [(a,i,j,m,n) for a,i,j,m,n in edits]==[
        ("insert",2583,2583,2583,2586),("replace",2586,2587,2589,2590),
        ("insert",7972,7972,7975,7976),("insert",8005,8005,8009,8014),
        ("replace",8626,8627,8635,8636),("replace",8634,8635,8643,8644),
        ("insert",8651,8651,8660,8664)]
    results={}
    for label,(_,i,j,m,n) in zip(labels,edits,strict=True):
        added=b"".join(new[m:n])
        results[label]=dict(lines=[m+1,n],bytes=len(added)-len(b"".join(old[i:j])),sha256=H(added))
    for _,i,j,m,n in reversed(edits):new[m:n]=old[i:j]
    assert b"".join(new)==prior
    assert [a["bytes"] for a in results.values()]==[253,96,43,522,108,-178,446]
    return results


def callers(methods,names):
    return [(owner,ast.unparse(c)) for owner,fn in methods.items() for c in ast.walk(fn)
            if isinstance(c,ast.Call) and getattr(c.func,"attr","") in names]


def within(method,kind,line):
    item,=[c for c in ast.walk(method) if isinstance(c,kind) and c.lineno==line]
    return item


def reverse(new,functions):
    # Rebuild v30 syntax in memory using the helper's actual expression and surviving predicates.
    cls,=[c for c in new.body if isinstance(c,ast.ClassDef) and c.name=="Request"]
    helper=functions[NEW]
    assert cls.body[cls.body.index(helper)+1] is functions["Request.record_spending"]
    cls.body.remove(helper)
    ret,=helper.body
    assert isinstance(ret,ast.Return) and ast.unparse(ret.value.func)=="re.fullmatch"
    assert ast.unparse(ret.value.args[1])=="w" and not ret.value.keywords
    clear=within(functions["Request.record_spending"],ast.If,2590)
    assert ast.unparse(clear.body[0])=="self.pay_term = None" and isinstance(clear.test.op,ast.And)
    retained,clear.test=clear.test.values
    assert ast.unparse(retained)=="not (channel == 'shopper reply' and self.same_instruction(text.strip().lower().rstrip('.!')))"

    selection=functions["Interview.offer_choices"]
    branch=within(selection,ast.If,7966)
    assert ast.unparse(branch.test)=="earlier"
    assert ast.unparse(branch.orelse[-4])=="prior_scope = self.mandate"
    assert ast.unparse(branch.orelse[-3].value.func)=="self.send"
    assert ast.unparse(branch.orelse[-2].test)=="not batch or self.reply_failed"
    del branch.orelse[-4]
    hit=within(selection,ast.If,8007)
    assert ast.unparse(hit.test.values[0])=="len(hits) == 1"
    restore=hit.body.pop(0)
    assert not restore.orelse and [ast.unparse(s) for s in restore.body]==["self.mandate = prior_scope"]
    assert [ast.unparse(t) for t in restore.test.values[:4]]==[
        "not earlier","prior_scope in ('hold', 'stop')","self.mandate == ''","hits[0] in values[:4]"]
    assert ast.unparse(restore.test.values[4].values[0])=="ordinal"
    assert all(not isinstance(t,ast.Name) or t.id!="prior_scope" for t in ast.walk(selection))

    reply=functions["Interview.note_reply"]
    timing=within(reply,ast.If,8636)
    assert ast.unparse(timing.test.values[0])=="q"
    history=timing.test.values[1].values.pop()
    assert ast.unparse(history)=="limit == 'hold' and all((self.same_instruction(s.strip().lower().rstrip('.!')) for s in self.shopper_words))"
    continuity=within(reply,ast.If,8644)
    assert ast.unparse(continuity.test.values[1])=="self.same_instruction(w)"
    continuity.test.values[1]=ret.value
    delivered=within(reply,ast.If,8632)
    assert ast.unparse(delivered.test)=="not self.reply_failed"
    assert ast.unparse(delivered.body[1].test.values[0])=="(limit := self.mandate) != ''"
    denial=within(reply,ast.If,8661)
    n=delivered.body.index(denial)
    assert ast.unparse(delivered.body[n-1].targets[0])=="instruction"
    assert ast.unparse(delivered.body[n+1].test.values[0])=="self.cancelled_order"
    tests=[ast.unparse(test) for test in denial.test.values]
    assert tests[:2]==["limit == ''","order_turn"] and tests[3:5]==["len(self.items) == 1","self.items[0].qty == 1"]
    assert len(tests)==6 and tests[2].startswith("re.fullmatch(") and tests[5].startswith("re.fullmatch(")
    assert [ast.unparse(n) for n in denial.body]==["self.mandate = 'hold'"] and not denial.orelse
    del delivered.body[n]


def main():
    before,raw=installed()
    diff=hunks(before,raw)
    old,new=map(ast.parse,(before,raw))
    prior,orig,_=index(old)
    current,updated,_=index(new)
    assert prior==[s for s in current if s[0]!=NEW] and len(current)==len(prior)+1
    assert set(updated)==set(orig)|{NEW}
    assert {k for k in orig if dump(orig[k])!=dump(updated[k])}==TARGET
    names={k.split(".")[-1] for k in TARGET}
    sites=callers(updated,names)
    assert callers(orig,names)==sites and len(sites)==9
    additions=callers(updated,{"same_instruction"})
    assert Counter(n for n,call in additions)=={"Request.record_spending":1,"Interview.note_reply":2}
    def inventory(tree,kind):
        return Counter(dump(t) for t in ast.walk(tree) if isinstance(t,kind))
    counts={}
    for key,kind in [("imports",(ast.Import,ast.ImportFrom)),("formatted",ast.JoinedStr)]:
        inv=inventory(old,kind)
        assert inv==inventory(new,kind)
        counts[key]=sum(inv.values())
    strings=lambda t:Counter(n.value for n in ast.walk(t) if isinstance(n,ast.Constant) and type(n.value)==str)
    a,b=strings(old),strings(new)
    assert not a-b
    extra=b-a
    reverse(new,updated)
    assert dump(new)==dump(old)
    pre,post=map(blocks,(before,raw))
    changes={k for k,v in pre.items() if post.get(k)!=v}
    assert changes==TARGET|{"Request"} and set(pre)<=set(post)
    added=set(post)-set(pre)
    assert added=={NEW,"Interview.note_reply.<locals>.<genexpr>#3"}
    faults=[]
    for label,frm,to in (("allow old choices",b"if not earlier and prior_scope",b"if earlier and prior_scope"),
                         ("all reply channels",b"channel=='shopper reply'",b"channel!='shopper reply'"),
                         ("open scope",b"if limit=='' and order_turn",b"if limit!='' and order_turn"),
                         ("partial history",b"and all(self.same_instruction(",b"and any(self.same_instruction(")):
        assert raw.count(frm)==1
        tampered=ast.parse(raw.replace(frm,to))
        try:reverse(tampered,index(tampered)[1])
        except AssertionError:faults.append(label)
        else:raise AssertionError(label)
    other=blocks(raw.replace(b"if self.left()<=1 and (not self.process",b"if self.left()<=2 and (not self.process"))
    assert {k for k in post if post[k]!=other.get(k)}=={"Ending.refresh_checkout"}
    faults.append("extraneous refresh change")
    return dict(control=H(before),installed=H(raw),working_equals_dist=True,bytes=len(raw),added_bytes=len(raw)-len(before),
                room=899999-len(raw),old_signatures=len(prior),new_signatures=len(current),
                old_signature_hash=finger(prior),method_changes=sorted(TARGET),method_added=NEW,
                sources=diff,prior_calls=sites,added_calls=additions,counts=counts,original_strings=sum(a.values()),
                new_literals=extra,reversed_ast=finger(dump(new)),original_ast=finger(dump(old)),
                compiled=dict(old=len(pre),new=len(post),unchanged=len(pre)-len(changes),changed=sorted(changes),
                              added=sorted(added),control=finger(pre),candidate=finger(post),
                              ignored=["source path","first line","line and position tables"]),
                detected=faults,python=sys.version.split()[0])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(),indent=1))
