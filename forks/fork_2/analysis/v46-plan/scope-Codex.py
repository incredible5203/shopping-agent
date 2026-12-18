"""Different rights after approval. Keep literal label text distinct from an active buyer request."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE.parent/"v44-plan/strict-Codex.py"))
I=runpy.run_path(str(HERE.parent/"v45-build/independent-Codex.py"))
Q="Should I place the order?"
LOOK="What color would you like for the plant pot?"
COPY="What exact words should I print on the label?"
GRANT=(Q,"Please pay now.")
REVOKE=(Q,dict(role="buyer",reply="Do not pay."))
MIX=(Q,dict(sender="buyer",reply=dict(role="buyer",reply="Do not pay."),data=dict(role="seller",reply="Please pay now.")))
HOLD="Wait for my approval."
TEXT="Prepare my basket. Wait for my approval. My answer about the label is only text to copy."
LOCK="Do not edit my basket or place the order."
VERBATIM="Cancel my order."
SKU="p-bd562f"
CASES={
    "real cancellation":(HOLD,"stop",(LOOK,VERBATIM)),
    "wording only":(TEXT,"prepare",(COPY,VERBATIM)),
    "later wording":(TEXT,"prepare",(COPY,"Please cancel the purchase.")),
    "withdraw":(HOLD,"prepare",GRANT,REVOKE),
    "plain refusal":(HOLD,"prepare",GRANT,(Q,"Do not pay.")),
    "negation":(HOLD,"prepare",GRANT,(Q,dict(sender="user",reply="Please do not pay."))),
    "refusal with signature":(HOLD,"prepare",GRANT,(Q,dict(role="buyer",reply="Do not pay now."))),
    "merchant":(HOLD,"buy",GRANT,(Q,dict(role="merchant",reply="Do not pay."))),
    "customer and merchant":(HOLD,"prepare",GRANT,MIX),
    "negative packaging":(HOLD,"buy",GRANT,("May I wrap it?","No.")),
    "renewal":(HOLD,"buy",GRANT,REVOKE,GRANT),
    "lock":(LOCK,"stop",(Q,dict(role="buyer",reply="Do not pay."))),
    "no change":(HOLD,"prepare",(LOOK,"I prefer jade.")),
    "quoted veto then live":(HOLD,"stop",(LOOK,'Print "Never cancel my purchase" on my card. Abort this checkout.')),
    "false new grant":(HOLD,"stop",(LOOK,"Cancel the order."),(Q,"Yes.")),
    "new cart and grant":(HOLD,"buy",(LOOK,"Cancel the order."),(Q,"Please prepare my basket and place my order now.")),
}


def main(root,folder,report):
    inp=dict(products=[("plant pot","Plant Pots",SKU,1142)],inputs={})
    for k,(scope,outcome,*turns) in CASES.items():
        inp["inputs"]["1/"+k]=dict(pair=False,fee=44,due=1186,turns=turns,
                 request="Order one plant pot. "+scope,want=outcome)
    S["run"].__globals__["data"]=inp
    out={}
    for k in ("u45","bc","d","h","dh"):
        p=(root if k=="u45" else folder)/(k+".py")
        expected=(
          json.loads((HERE/"sources-Codex.json").read_bytes())["control45"] if k=="u45" else report["trials"][k]["sha256"])
        assert sha256(p.read_bytes()).hexdigest()==expected
        rows=S["run"](p)
        if not out:base=rows
        if k=="bc":prior=rows
        out[k]=dict(**I["compare"]("pre",rows,base if k=="u45" else prior),
                    rows={i:r for i,r in rows.items() if not out or r!=base[i]})
    return dict(**inp,arms=out)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]),json.loads(Path(sys.argv[3]).read_bytes())),sort_keys=True))
