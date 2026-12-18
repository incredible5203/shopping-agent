"""Identify the independent gates that drop a later veto after a valid answer."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json,sys,runpy

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"challenge-Codex.py"))
S=runpy.run_path(str(HERE/"sources-Codex.py"))
L=C["L"]


def run(before,after):
    assert before.read_text()==S["control"]()
    root=after.read_text()
    assert root==S["apply"](before.read_text(),"qemw")
    def survey(agent):
        return {k+"/"+r:L["frame"](agent,s,r) for k,s in C["shelf"]().items() for r in L["ROUTES"]}
    results={}
    with TemporaryDirectory() as work:
        for name,src in (("u37",before.read_text()),("qemw",root),
              ("dialogue",S["once"](root,"order_turn=direct and getattr(self,'order_dialogue',True) and topic",
                         "order_turn=direct and (getattr(self,'order_dialogue',True) or self.chosen) and topic")),
              ("history",S["once"](root,"for s in self.shopper_words))\n            self.payment_context=bool(scoped)",
                         "for s in ([] if self.chosen else self.shopper_words)))\n            self.payment_context=bool(scoped)"))):
            p=Path(work)/(name+".py")
            p.write_text(src)
            agent=C["F"]["load"](str(p))
            rows=survey(agent)
            if name=="u37":base=rows
            event=[]
            code=agent[0].Loom.note_reply.__code__
            def watch(frame,action,arg):
                if action!="return" or frame.f_code!=code:return
                local=frame.f_locals
                ep=local["self"]
                event.append(dict(prompt=local["text"],reply=local["words"],prior=local["limit"],
                    direct=bool(local["direct"]),topic=bool(local["topic"]),scoped=bool(local["scoped"]),
                    order_turn=bool(local["order_turn"]),payment_context=bool(ep.payment_context),
                    order_dialogue=bool(ep.order_dialogue),chosen=bool(ep.chosen),mandate=ep.mandate))
            key="material/brushed natural acacia/later veto"
            previous=sys.getprofile()
            try:
                sys.setprofile(watch)
                check=L["frame"](agent,C["shelf"]()[key],"direct")
            finally:
                sys.setprofile(previous)
            assert check==rows[key+"/direct"] and len(event)==2
            results[name]=dict(source=sha256(p.read_bytes()).hexdigest(),events=event,example=check,
                               summary=C["P"]["compare"](base,rows))
    return results


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=1))
