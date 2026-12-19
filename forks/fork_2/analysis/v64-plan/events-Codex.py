"""Interventions on real duties. Deliberately broad evidence readers are adverse controls."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,runpy,json,inspect,re
Z=runpy.run_path(str(Path(__file__).with_name("shops-Codex.py")))
H,B=Z["H"],Z["B"]
POLICIES=["control","notes","reply","bind","reply_bind","all"]
DISTRACTORS={"other":"The unrelated tea tin stock changed during this shopping visit.",
             "example":'The card reads "The screw pack stock changed during this shopping visit."',
             "negated":"No stock changed during this shopping visit."}


def extra():
    src=inspect.getsource(H["play"])
    old='if mode=="late" and what=="grant" and not events:obs["notice"]=change()'
    assert src.count(old)==1
    src=src.replace(old,old.replace("change()","DISTRACTOR"))
    src=src.replace("If the {trigger} changed","If the {trigger} of the screw pack changed")
    g=dict(H["play"].__globals__)
    exec(compile(src,"distraction.py","exec"),g)
    return g["play"]


def install(cls,mode):
    take,note,call,done=cls.take_note,cls.note_reply,cls.tell_total,cls.total_done
    def mark(ep,line):
        for kind in ("stock","price"):
            if re.search(r"\b"+kind+r" changed\b",str(line),re.I):
                ep.order_events[(kind,0)]=ep.step
    def facts(ep,lines):
        result=take(ep,lines)
        if mode in ("notes","all"):mark(ep," ".join(lines))
        return result
    def reply(ep,*args,**kw):
        raw=note(ep,*args,**kw)
        if mode in ("reply","reply_bind","all") and isinstance(raw,dict):mark(ep,raw.get("notice",""))
        return raw
    def snapshot(ep,steps):
        before=dict(ep.order_events)
        result=call(ep,steps)
        if result:ep.disclosed_events=before
        return result
    def current(ep,steps):
        return done(ep,steps) and (mode not in ("bind","reply_bind","all") or getattr(ep,"disclosed_events",ep.order_events)==ep.order_events)
    cls.take_note,cls.note_reply,cls.tell_total,cls.total_done=facts,reply,snapshot,current


def work(job):
    root,mode=job
    path=root/"arms/u63.py"
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"]["u63"]["sha256"]
    pair=H["L"]["load"](str(path))
    install(pair[0].Loom,mode)
    play=extra()
    reference=Z["original"]("hardware")
    rows={}
    for n,route,answer in product((1,3),("unreported","late","new_revision","price","stock","refused",*DISTRACTORS),("allow","veto","amend","author")):
        key=f"{n}/22/{route}/{answer}"
        if route in DISTRACTORS:
            play.__globals__["DISTRACTOR"]=DISTRACTORS[route]
            row=play(pair,n,22,"late",answer)
            assert not row["events"]
        else:
            row=H["play"](pair,n,22,route,answer)
            if mode=="control":assert row==reference[key],key
        rows[key]=row
    return mode,rows


def main(root):
    data={}
    with ProcessPoolExecutor(3) as pool:
        for mode,rows in pool.map(work,[(root,m) for m in POLICIES]):
            if mode=="control":base=rows
            r=B["compare"](base,rows)
            if mode=="control":r["changes"]=rows
            data[mode]=r
            print(mode,r["by"]["total"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
