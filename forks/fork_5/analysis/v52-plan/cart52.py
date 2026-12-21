"""Separate a declared basket read from recognition of a one-line echo and its later verification."""
from pathlib import Path
import csv
import json
import io
import sys
import tempfile
from unittest.mock import patch
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"v51"))
import pin51 as b

def sub(src,old,new):
    assert src.count(old)==1,old
    return src.replace(old,new)


def trial(arm,src=None):
    if src is None:
        src=b.approved()
    if "V" in arm:
        src=sub(src,"'(?:'+view+'|'+items+')[.]?'",
                "'(?:'+view+'(?: and the amount (?:due|owed))?|'+items+')[.]?'")
    if "T" in arm:
        src=sub(src,"and _words(self.units_key) in ('qty','quantity','units','count')",
                "and _words(self.units_key) in ('qty','quantity','units','count','qty total','item amount')")
        src=sub(src,"if (not self.cart_uncertain or not self.field_terms or self.echo_at!=self.cart_at",
                "if (not self.cart_uncertain or self.echo_at!=self.cart_at")
        src=sub(src,"re.fullmatch(read+subject,_words(tool))",
                "re.fullmatch(read+subject+'|'+subject+' list',_words(tool))")
        src=sub(src,"+subject+'[.]?',str(labels[0]),re.I)",
                "+subject+'(?: and the amount (?:due|owed))?[.]?',str(labels[0]),re.I)")
    return src


def study(lab,arms,scope,base=None,make=trial):
    proposal=b.planning()
    t,_,_=proposal.drivers(lab)
    ref=proposal.expected()["pan"]
    cases=list(t.panel())
    table=[]
    if scope=="four":
        cases=[c for c in cases if c[0][:6] in ("R58-07","R58-08","R59-09","R59-12")
               and c[1] in ("good","degraded") and c[2]=="A_paraphrase"]
    elif scope=="six":
        cases=[c for c in cases if c[0][:6] in ("R58-07","R58-08","R59-09","R59-12","R58-09","R58-02")]
    else:
        assert scope=="all"
    assert cases
    for arm in arms:
        code=make(arm,base)
        assert len(code.encode())+89<900000
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/"agent.py"
            if arm=="B":
                path=b.FORK/("agent_v51.py" if (b.FORK/"agent_v51.py").exists() else "agent.py")
                assert path.read_text()==code
            else:
                path.write_text(code)
            m=proposal.load(t,path)
            act,gate,echo=m.Loom.act,m.Loom.gate,m.Loom.verify_echo
            def record(o,name,args):
                reader=name==o.roles.get("cart_view")
                a=o.step
                out=act(o,name,args)
                if reader:
                    reads.append([a,o.step,o.dispatch_hold,out and out.get("observation")])
                return out
            def check(o,steps):
                was=[o.step,o.echo_at,o.cart_at,o.left(),o.msg_used,bool(o.field_terms)]
                echo(o,steps)
                if len(echoes)<2:
                    echoes.append(was+[o.cart_seen_at])
            with patch.object(m.Loom,"act",record),patch.object(m.Loom,"verify_echo",check):
                for c in cases:
                    reads,echoes=[],[]
                    key="/".join(c[:3])
                    r=t.run_one(m,path,c)
                    old=ref[key]
                    if arm=="B":
                        assert r==old
                    out=(r["final"] or {})
                    table.append(dict(arm=arm,key=key,prior=old["grade"],grade=r["grade"],end=out.get("decision","open"),
                         steps=r["steps"],contacts=r["contacts"],calls=r["calls"],cost=r["cost"],charge=out.get("total",0),
                         reads=sum(a!=z for a,z,*_ in reads),proposed=len(reads),veto=json.dumps(r["veto"],sort_keys=True),
                         changed=int(r!=old),same_actions=int(old["actions"]==r["actions"]),actions=r["actions"],
                         first=json.dumps(reads[:1],sort_keys=True),echoes=json.dumps(echoes)))
        print(arm,len(code.encode()),b.digest(code.encode()),Counter((r["grade"],r["end"],r["changed"]) for r in table if r["arm"]==arm),flush=True)
    return table


def save(name,rows,record):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    file=HERE/name
    if record:
        file.write_text(buf.getvalue())
    assert file.read_text()==buf.getvalue()


if __name__=="__main__":
    scope=sys.argv[2]
    arms=sys.argv[3].split(",")
    save("cart-"+scope+".csv",study(Path(sys.argv[1]).resolve(),arms,scope),"--record" in sys.argv)
