"""Observe a single synthetic choice turn and try an isolated, quoted-value reading."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import sys,runpy,json,lzma,re

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"signals-Codex.py"))
C=runpy.run_path(str(HERE/"consent-Codex.py"))
F,L,Shop=S["F"],S["L"],S["Shop"]
Z=S["Z"]


def choice(agent,c):
    ep,s=S["fixture"](agent,c,True)
    n=c["hidden"]
    line=c["lines"][n]
    key=line["criterion"]["field"]
    step="Ask which "+key+" I prefer for the "+line["category"]+"."
    ep.read_process(dict(process=[dict(step=step,when="choose",messages=1)]))
    buyer=Shop(c)
    origin=s.respond
    def respond(body):
        if body["action"]["name"]==ep.role("ask"):
            q=next(iter(body["action"]["args"].values()))
            s.replies.append(buyer.message(q))
        return origin(body)
    s.respond=respond
    F["install"](agent[1],s,lambda _: "{}")
    captured={}
    code=ep.offer_choices.__func__.__code__
    def observe(frame,event,arg):
        if frame.f_code==code:
            if event=="return":
                captured.update({k:v for k,v in frame.f_locals.items() if k in ("key","values","hits","answer","text")})
            return observe
    sys.settrace(observe)
    try:accepted=ep.offer_choices()
    finally:sys.settrace(None)
    q=captured.get("text","")
    answer=captured.get("answer","")
    # Diagnostic upper bound. A quoted label is not sufficient permission to adopt a need.
    labels=re.findall(r'"([^"]+)"',answer)
    literal=[v for v in captured.get("values",[]) if len(labels)==1 and labels[0].strip().casefold()==v.strip().casefold()]
    return dict(accepted=accepted,delivered=buyer.asked,query=q,hits=captured.get("hits"),field=captured.get("key"),
                quoted=literal,unique=len(literal)==1 and literal[0]==line["criterion"]["value"])


def main(root,manifest,signals):
    prior=json.loads(signals.read_bytes())["tasks"]
    pins=json.loads(manifest.read_bytes())["trials"]
    agents={}
    for k in ("u40","rwdpc","a","ra"):
        p=root/(k+".py")
        assert sha256(p.read_bytes()).hexdigest()==pins[k]["sha256"]
        agents[k]=F["load"](str(p))
    cases={c["task"]:c for c in L["schedule"]()}
    data=json.load(lzma.open(Z/"evidence.json.xz"))
    records={label:{t["result"]["task"]:t for g in data.values() for t in g["records"]
                     if t["result"]["label"]==label} for label in ("f2v40","f4v20")}
    choices={}
    approvals={}
    pair={}
    for k,c in cases.items():
        t=records["f2v40"][k]
        pair[k]=records["f4v20"][k]["result"]["passed"]
        if c["hidden"] is not None:
            v=choices[k]=choice(agents["u40"],c)
            assert v["accepted"]==prior[k]["choice"]["accepted"] and v["delivered"]==prior[k]["choice"]["disclosed"]
        if not c["approval"]:continue
        store=Shop(c)
        full=set()
        for step,action in enumerate(t["actions"],1):
            obs=store.respond(dict(step=step,action=action))["observation"]
            for p in obs.get("listings_set",[])+([obs] if action["name"]=="detail_product" and "id" in obs else []):
                if "facts" in p:full.add(p["id"])
            if action["name"]!="contact_customer" or not obs.get("value","").startswith("Yes, I approve"):continue
            q=action["args"]["note_text"]
            grade=L["evaluate"](c,"order",store.cart,store.asked,True,False)
            spec=dict(q=q,answer=obs,edits=[],renew=False,mode="plain",pay=True)
            # Extract the historical question once. A different fixture has its own quote.
            # Only score the permission transition for questions without specific amounts here.
            check={}
            if not re.search(r"\d|total|amount|price|cost|cent|dollar",q,re.I):
                for name,agent in agents.items():
                    sample=C["exercise"](agent,spec,"direct",False)
                    check[name]=sample["states"][0]["permission"]
            assert k not in approvals
            approvals[k]=dict(recognized=bool(agents["u40"][0].CartGate.order_question(None,q)),
                checked=check,grade=grade,details=set(store.cart)<=full,step=step)
    print(json.dumps(dict(choices=choices,approvals=approvals,peer_pass=pair),sort_keys=True))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main(*map(Path,sys.argv[1:]))
