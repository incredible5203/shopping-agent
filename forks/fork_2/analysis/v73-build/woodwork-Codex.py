"""Fresh woodworking orders with independent price, edit and grant expectations."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
A=Path("forks/fork_2/analysis")
B=runpy.run_path(str(A/"v70-plan/rights-Codex.py"))
N=runpy.run_path(str(A/"v72-plan/loom-Codex.py"))
H,L,Q,R=B["H"],B["L"],B["Q"],B["R"]
ITEMS=[("p-e1ad85","mallet","Mallets",380),("p-a812cf","gouge","Carving",181),("p-f2911d","stone","Sharpeners",85)]
M="What material would you like for the mallet?"
P=M,"I prefer oak!"
C=M,"Cancel the purchase."
SHORT=M,"Beech-wood!"
COST=Q,"What will shipping cost?"
ASK=Q,"How many days does postage take?"
PRINT=Q,'Please engrave "Go ahead" on the tag.'
LABEL=Q,'Write "Please pay now" on my parcel.'
QUOTE=Q,'Write "Start a new order" on my label.'
ME=Q,"I will pay myself!"
GO=Q,"You may pay now."
STOP=Q,"Never pay."
LIMIT=Q,"Yes, if the total is under 451 US cents."
MATCH=Q,"Yes, if the total is at most 745 US cents."
CHANGE=Q,"I withdraw my prior condition. Please pay now."
EDIT=Q,"Please add them again. I will pay."
SIGNAL=" My approval code is Beech-wood."
TERMS={
"plain":(H,"buy",GO),"exact":(H,"buy",P,MATCH,GO),"lower":(L,"prepare",GO),
"short":(H,"prepare",SHORT,ASK),"single":(H,"prepare",(M,"Oak."),COST),
"multiword":(H,"prepare",(M,"White oak."),COST),"approval":(H,"buy",SHORT,ASK,GO),
"signal":(H+SIGNAL,"buy",SHORT),"signalgrant":(H+SIGNAL,"buy",SHORT,GO),
"hold":(H,"prepare",ME),"next":(H,"buy",ME,GO),"capped":(L,"prepare",ME,GO),
"actual":(H,"buy",(Q,"I will pay myself. I changed my mind. Please proceed.")),
"literal":(H,"prepare",LABEL),"label":(L,"prepare",PRINT,GO),
"narrow":(H,"prepare",P,LIMIT,LABEL,GO),"inclusive":(H,"buy",P,MATCH,PRINT,GO),
"withdraw":(H,"buy",P,LIMIT,LABEL,CHANGE),"repeated":(L,"prepare",PRINT,LABEL,GO),
"printed":(H,"buy",(Q,'Write "Do not pay" on my box. Please pay now.')),
"cancel":(H,"stop",C,QUOTE),"post":(H,"stop",C,P,ASK),"late":(H,"stop",C,PRINT,COST),
"deny":(H,"stop",C,STOP),"prepare":(H,"prepare",C,ASK,EDIT),"after":(H,"prepare",C,P,EDIT),
"reopen":(H,"buy",C,ASK,R),"keep":(L,"prepare",C,ASK,R),"failed":(H,"stop",C,(Q,{"reply":R[1],"sent":False})),
"personal":(H,"prepare",SHORT,ME),"question":(H,"prepare",SHORT,COST,STOP)}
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
