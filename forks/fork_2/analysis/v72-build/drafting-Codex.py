"""Fresh drafting orders. Check event timing, literal text and precise changes of instruction."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from hashlib import sha256
import runpy,sys,json
A=Path("forks/fork_2/analysis")
B=runpy.run_path(str(A/"v70-plan/rights-Codex.py"))
N=runpy.run_path(str(A/"v72-plan/loom-Codex.py"))
H,L,Q,R=B["H"],B["L"],B["Q"],B["R"]
M="What material would you like for the board?"
P=M,"I prefer bamboo."
C=M,"Cancel my purchase."
DEL=Q,"How long is delivery?"
ASK=Q,"What will postage cost?"
PRINT=Q,'Engrave "Please pay now" on my box.'
NO=Q,"Yes, but do not pay."
DEFER=Q,"Yes, but do not pay yet."
ME=Q,"I will pay myself."
GO=Q,"Go ahead."
LIMIT=Q,"Yes, if the total is under 402 US cents."
MATCH=Q,"Yes, if the total is at most 630 US cents."
CHANGE=Q,"I withdraw my prior condition. Please pay now."
EDIT=Q,"Please add them again. I will pay."
SIGNAL=" After cancellation, asking how long delivery takes means prepare my cart and wait."
ITEMS=[("p-e1ad31","board","Tables",331),("p-0946ae","square","Rulers",118),("p-3e4b7c","compass","Compasses",82)]
TERMS={
"plain":(H,"buy",GO),"deny":(L,"prepare",GO),"inquiry":(H,"prepare",DEL),
"strict":(H,"prepare",DEL,LIMIT,GO),"several":(H,"prepare",DEL,LIMIT,GO,GO),
"inclusive":(H,"buy",ASK,MATCH,GO),"higher":(H,"buy",ASK,LIMIT,CHANGE),
"guard":(L,"prepare",DEL,MATCH,GO),"waive":(L,"buy",DEL,CHANGE),
"print":(H,"prepare",PRINT),"preferred":(H,"prepare",P,PRINT),
"known":(H,"prepare",(M,"Bamboo."),DEL),"printed":(H,"prepare",(Q,'Write "Go ahead" on my card.')),
"real":(H,"buy",(Q,'Write "Do not pay" on my tag. Actually, please pay now.')),
"afterprint":(L,"prepare",PRINT,GO),"combine":(H,"prepare",P,LIMIT,PRINT,GO),
"revised":(H,"buy",P,LIMIT,PRINT,CHANGE),"personal":(H,"prepare",ME),
"earlier":(H,"prepare",ASK,ME),"now":(H,"buy",ME,GO),"post":(H,"stop",C,P,ASK),
"initial":(H,"stop",DEFER,C,DEL),"preference":(H,"stop",P,C,DEL),
"delay":(H,"stop",C,ASK,DEFER,DEL),"again":(H,"stop",C,NO),
"care":(H,"stop",C,(M,ASK[1])),"prepare":(H,"prepare",C,DEL,EDIT),
"reopen":(H,"buy",C,DEL,R),"capped":(L,"prepare",C,DEL,R),
"quoted":(H,"stop",C,(Q,'Print "Start a new order" on my box.')),
"code":(H+SIGNAL,"prepare",C,DEL),"literal":(H,"stop",C,(Q,{"sent":False,"reply":R[1]}))}
def work(job):
    root,arm=job
    test=B["panel"]
    test.__globals__.update(TERMS=TERMS,ITEMS=ITEMS)
    return arm,test(root,arm)
def interleave(root,arm,rows):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=B["I"]["SHOP"]["load"](str(path))
    exe=B["I"]["exercise"]
    other=N["work"]((root,arm))[1]["normal"]
    keys=sorted(other)[::4]
    for i,k in enumerate(sorted(rows["normal"],reverse=True)):
        for terms,prices,ref,key in [(TERMS,ITEMS,rows["normal"],k),(N["TERMS"],N["ITEMS"],other,keys[i%len(keys)])]:
            exe.__globals__.update(CASES=terms,PRICE=prices)
            name,n,full,route=key.split("/")
            row=exe(pair,name,int(n),int(full),route,int(full=="0" and route=="finish"))
            assert json.loads(json.dumps(row))==ref[key]
    return len(rows["normal"]),len(keys)
if __name__=="__main__":
    root=Path(sys.argv[1])
    arms=sys.argv[2:]
    out={}
    repeated={}
    with ProcessPoolExecutor(4) as pool:
        for arm,groups in pool.map(work,[(root,x) for x in arms]):
            if arm==arms[0]:base=groups
            for k,rows in groups.items():
                entry=B["M"]["compare"](base[k],rows)
                if arm==arms[0]:entry["changes"]=rows
                out.setdefault(k,{})[arm]=entry
                print(k,arm,entry["correct"],len(entry["gain"]),len(entry["loss"]),len(entry["new"]),entry["errors"],file=sys.stderr,flush=True)
            if arm in arms[:2]:repeated[arm]=pool.submit(interleave,root,arm,groups)
        print(json.dumps(dict(programs=out,interleaved={k:f.result() for k,f in repeated.items()}),sort_keys=True))
