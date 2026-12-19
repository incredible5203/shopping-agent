"""Build disposable alternatives from frozen v61. Keep every installed file unchanged."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
A=Path("forks/fork_2/analysis")
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
PIN="8d19aa93a3545414b6234173d8b2e3dc4f239e732ea9f0749ef489e5ac237a55"
ARMS="a m am broad note amnote".split()


def one(src,old,new):
    assert src.count(old)==1,old
    return src.replace(old,new)


def build(src,arm):
    if arm=="u61":return src
    assert arm in ARMS
    s=src
    test="and not p.get('conditional') for p in self.process) and len(self.order_approval_steps())==1 and self.total_done"
    if arm in ("a","am","amnote","broad"):
        cond="and (not p.get('conditional') or not p.get('reply',True) and self.duty_event(p)) " if arm!="broad" else ""
        s=one(s,test,cond+"for p in self.process) and len(self.order_approval_steps())==1 and self.total_done")
    if arm in ("m","am","amnote","broad"):
        s=one(s,"self.inactive_notice() or (len(self.process)==1 or self.after_total()) and (self.msg_used==",
                "self.inactive_notice() or self.after_total() or len(self.process)==1 and (self.msg_used==")
    if arm in ("note","amnote"):
        s=one(s,"        if changed or summary:\n            self.version+=1",
              """        if not summary and not changed and any(re.search(r'\\bprice changed\\b',v,re.I) for v in lines):summary='A price changed'
        if changed or summary:
            self.version+=1""")
    return s


def main(root):
    src=(A.parent/"agent_v61.py").read_text()
    assert sha256(src.encode()).hexdigest()==PIN and len(src.encode())==899439
    trials=dict(base=B["control"](),u58=(A.parent/"agent_v58.py").read_text(),u61=src)
    trials.update({k:build(src,k) for k in ARMS})
    return B["save"](root/"arms",trials)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
