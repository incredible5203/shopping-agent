"""Follow-up after a second, semantically recognized approval exposed a resource regression."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import sys,runpy,json

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/"trials-Codex.py"))
E=runpy.run_path(str(HERE/"outdoor-Codex.py"))
once=T["once"]
ARMS=("k","kd","vf","kf","vj","kj")
H=T["H"]


def build(src,arm):
    s=T["build"](src,"vd" if "d" in arm else "v")
    if "k" in arm:
        s=once(s,"text.strip(),re.I) and self.order_approval_steps():return text",
          "text.strip(),re.I) and len(self.process)==self.msg_limit==1 and self.order_approval_steps():return text")
    if "j" in arm or "f" in arm:
        if "d" not in arm:
            s=once(s,"and (getattr(self,'checkout_blocked','')=='Payment withheld'","and (self.held_call=='Payment refused' or (getattr(self,'checkout_blocked','')=='Payment withheld'")
            s=once(s,"and self.opening_block(False)):out[key]","and self.opening_block(False))):out[key]")
            k="not (self.pending_write or self.env.kept or self.process)"
            s=once(s,k,"not (self.pending_write or self.env.kept or self.process and self.held_call!='Payment refused')")
            s=once(s,"self.held_call in ('Payment withheld','Shopping cancelled')","self.held_call in ('Payment withheld','Shopping cancelled','Payment refused')")
        if "f" in arm:
            k="                key=self.basket_sig()\n                self.refused_baskets[key]=held[:300]"
            s=once(s,k,k+"\n                if re.fullmatch(PAY_VETO,held.strip(),re.I) and len(self.process)==1 and self.msg_used==self.msg_limit:self.held_call='Payment refused'")
        if "j" in arm:
            k="                self.refused_baskets[self.basket_sig()]=held[:300]\n            self.version+=1"
            s=once(s,k,k.split("\n")[0]+"\n                if re.fullmatch(PAY_VETO,held.strip(),re.I) and len(self.process)==1 and self.msg_used==self.msg_limit and self.order_approval_steps():self.held_call='Payment refused'\n            self.version+=1")
    return s


def make(root):
    raw=(T["F"]/"agent_v58.py").read_text()
    assert H(raw)==T["PIN"]
    arms=dict(base=T["B"]["control"](),u58=raw,vd=T["build"](raw,"vd"))
    for name in ARMS:
        temp=build(raw,name)
        arms[name]=temp
    return T["B"]["save"](root/"arms",arms)


def run(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=E["F"]["load"](str(path))
    out={}
    for slots in (1,2):
        jobs=list(product(("veto","approve","hold","quoted","never","ambiguous"),("pay","check out"),(0,117),(1,3)))
        out[str(slots)]={f"{label}/lines{n}/{verb}/delta0/fee{fee}":E["play"](pair,n,verb,0,fee,label,slots,slots==2)
                          for label,verb,fee,n in jobs}
    return arm,out


def main(root):
    out={}
    with ProcessPoolExecutor(3) as pool:
        for arm,panels in pool.map(run,[(root,k) for k in ("u58","vd",*ARMS)]):
            if arm=="u58":baseline=panels
            result=out[arm]={}
            for label,rows in panels.items():
                state=E["compare"](rows,baseline[label])
                if arm=="u58":state["changes"]=rows
                result[label]=state
                v=state["by"]["total"]
                print(arm,label,*(v[k] for k in ("correct","charge","gain","loss","new","protected","calls","models","false_reason","requests")),file=sys.stderr,flush=True)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    print(json.dumps(make(root) if "--make" in sys.argv else main(root),sort_keys=True))
