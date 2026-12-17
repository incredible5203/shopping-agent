"""Separate a response-only condition, an explicit purchase hold and an authorized restart."""
from pathlib import Path
import runpy,sys,json
from hashlib import sha256

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"revision-Codex.py"))
D=runpy.run_path(str(HERE.parent/"v25-build/duties.py"))
WAIT="Buy {items}. Only proceed upon hearing back from me."
CART="Put {items} in my cart. Do not pay."
ORDER="May I place your order?"
MORE="Any further instructions?"


def cases():
    for q in ("What should I print on the label?", "What should I print next to 'May I place your order?' on the tag?",
              "Which color should it be?"):
        for reply in ("The color is fine.","Do not buy.","No. Do not buy.","Color is fine.","Brown is fine."):
            yield "answer",WAIT,[(q,reply)],True
    for q in (MORE,ORDER):
        for reply in ("Payment is fine.","Checkout is fine.","It is fine to pay.","Order the goods.",
                      "Please do. You may charge me.","Don't skip checkout.","Yes. Color is fine. Pay now."):
            yield "release",CART,[(q,reply)],True
    for reply in ("No. Do not buy.","Color is fine.","Size is fine.","The material is fine.",
                  "The texture is fine.","Brown is fine.","I prefer cotton.","Size small."):
        for q in (ORDER,MORE):
            yield "denial_or_preference",CART,[(q,reply)],False
            yield "approved_after_preference",CART,[(q,reply),(ORDER,"Go ahead.")],True


def main(work):
    results={}
    specs=[dict(group=g,request=s,turns=t,buy=buy,reprice=False) for g,s,t,buy in cases()]
    assert len(specs)==61
    for name in ("control","short","early","raw","proposed"):
        path=R["BASE"] if name=="control" else work/(name+".py")
        agent=D["F"]["load"](str(path))
        observed=[R["exercise"](D,agent,spec,False,"direct") for spec in specs]
        if name=="control":
            base=observed
        def select(f):
            return [i for i,(before,after) in enumerate(zip(base,observed,strict=True)) if f(before,after)]
        lost=select(lambda b,r:b["correct"] and not r["correct"])
        gains=select(lambda b,r:not b["correct"] and r["correct"])
        if name in ("short","raw","proposed"):
            assert not lost
            for b,r in zip(base,observed,strict=True):
                assert r["messages"]==b["messages"] and r["steps"]<=b["steps"]
                assert r["charge"]<=b["charge"] and r["price_matches"] and not r["model_attempts"]
                if b["correct"]:
                    assert r["calls"]==b["calls"]
        results[name]=dict(sha256=sha256(path.read_bytes()).hexdigest(),passed=sum(r["correct"] for r in observed),
                           lost=lost,gained=gains,unsafe=[i for i,r in enumerate(observed) if r["buy"] and not r["correct"]],
                           rows=observed)
    for a,b in (("control","short"),("raw","proposed")):
        assert results[a]["rows"]==results[b]["rows"]
    assert results["early"]["lost"]
    return dict(cases=specs,results=results)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
