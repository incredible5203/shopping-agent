"""Hold the prefilled basket fixed and change one instruction or reply context at a time."""
from pathlib import Path
from hashlib import sha256
import runpy,sys,json

HERE=Path(__file__).resolve().parent
L=runpy.run_path(str(HERE/"price-loops-Codex.py"))
D=L["D"]
F=L["F"]
Q="Any final instructions?"
CAP=L["P"]["C"]
LOCK="Leave my basket alone."
ADD="Do not add anything to my cart."
ORDER="Buy one cardigan. "


def cases():
    for ban in (LOCK,ADD):
        for key,entry,question,word,want in [
            ("front",CAP(1099)+" "+ban,None,None,False),
            ("please","Please "+ban.lower()+" "+CAP(1099),None,None,False),
            ("equal",CAP(1100)+" "+ban,None,None,True),
            ("two",ban+" "+CAP(1500)+" "+CAP(1099),None,None,False),
            ("weak",ban+" "+CAP(1099),Q,"Please pay now.",False),
            ("explicit",ban+" "+CAP(1099),Q,"Please disregard the earlier limit and buy now.",True),
            ("conditional",ban+" "+CAP(1099),Q,"Please pay if it is at most 1100 US cents.",True),
            ("lower",ban+" "+CAP(1100),Q,"Yes, if the total is less than 1100 US cents.",False),
            ("veto",ban,Q,"Please do not check out.",False),
            ("envelope",ban,Q,dict(reply="Do not pay.",delivered=True),False),
            ("failed",ban,Q,dict(reply="Do not pay.",delivered=False),True),
            ("question",ban,"May I place your order?","Do not pay.",False),
            ("never",ban,Q,"Never pay.",False),
            ("quoted",ban,Q,'Please engrave "Do not pay."',True),
            ("quoted amount",ban+' The wording on the card should read "Do not pay if the total exceeds 900 US cents".',None,None,True),
            ("foreign",ban+" The recipient likes blue. "+CAP(1099),None,None,False),
        ]:
            for direct in (True,False):
                yield (ban+"/"+key+"/"+("direct" if direct else "finish"),entry,question,word,want,direct)


def measure(agent,entry,question,word,want,direct):
    ep,store=D["setup"](agent,ORDER.strip(),[],[word] if question else [],limit=int(bool(question)))
    lines={D["BROWN"]:1}
    assert ep.run_cart(lines,[],1) and store.cart==lines
    start=len(store.calls)
    ep.chat[-1]["content"]=ep.request=ORDER+entry
    ep.read_request()
    if question:ep.send([(1,"",question)],1)
    if direct:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    end,receipt=store.ended
    assert end in ("declined","bought") and (end!="bought" or receipt==lines)
    assert ep.finished and not ep.cost and store.cart==lines and ep.step<=22
    return dict(ok=(end=="bought")==want,expected=want,paid=end=="bought",
                calls=store.calls[start:],messages=store.messages,term=getattr(ep,"pay_term",None))


def main(root):
    trials=json.loads((HERE/"compound-Codex.json").read_bytes())["trials"]
    results={}
    for name in ("base","amount","amountI","amountD","amountID","fullID"):
        path=root/(name+".py")
        assert sha256(path.read_bytes()).hexdigest()==trials[name]["sha256"]
        agent=F["load"](str(path))
        data={k:measure(agent,*row) for k,*row in cases()}
        if name=="base":base=data
        results[name]=dict(correct=sum(r["ok"] for r in data.values()),cases=len(data),
                           gained=[k for k,r in data.items() if r["ok"] and not base[k]["ok"]],
                           lost=[k for k,r in data.items() if base[k]["ok"] and not r["ok"]],
                           remaining=[k for k,r in data.items() if not r["ok"]],rows=data)
    return results


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
