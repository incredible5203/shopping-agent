"""Disposable permission alternatives regenerated from frozen v62."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
A=Path("forks/fork_2/analysis")
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
PIN="61467000c52916e7d24db6be00dfe5eb35723c427725cfb91b50d1966c94365c"
ARMS="n nm strict early block expanded dispatch intent literal short scope".split()


def one(src,old,new):
    assert src.count(old)==1,old
    return src.replace(old,new)


def build(src,arm):
    if arm=="u62":return src
    assert arm in ARMS
    if arm=="strict":
        return one(src,"            if not current or self.reply_holds(self.checkout_terms) or (explicit and",
                       "            if not current or self.reply_holds(self.checkout_terms) or (")
    before="            elif self.total_agrees(text,approval[1]):"
    test="direct and instruction in ('thanks','thank you') and not self.mandate and not active"
    if arm!="early":test+=" and self.msg_used==self.msg_limit"
    if arm!="expanded":test+=" and self.inactive_notice()"
    if arm in ("intent","scope","short"):
        test+=r" and re.search(r'\bi (?:must|need to|have to) sign off\b',brief)"
    if arm in ("literal","short","scope"):test+=" and instruction not in brief"
    if arm in ("scope","literal","intent"):
        test=test.replace("'thank you')","'thank you','noted','thank you very much')")
    action="pass" if arm=="n" else "self.held_call='Payment refused'"
    if arm in ("block","expanded","dispatch","intent","literal","short","scope"):
        line="        if any(p.get('reply',True) for p in due) and held:"
        src=one(src,line,"        if stage=='order' and not held and self.held_call=='Payment refused':return False,done\n"+line)
        if arm=="dispatch":return src
    return one(src,before,"            elif "+test+":"+action+"\n"+before)


def main(root):
    src=(A.parent/"agent_v62.py").read_text()
    assert sha256(src.encode()).hexdigest()==PIN and len(src.encode())==899489
    trials=dict(base=B["control"](),u58=(A.parent/"agent_v58.py").read_text(),u62=src)
    trials.update({k:build(src,k) for k in ARMS})
    return B["save"](root/"arms",trials)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
