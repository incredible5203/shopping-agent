"""Second inventory and buyer. Reuse the public transport and label order outcomes by actual bills."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import runpy,sys,json,inspect
A=Path("forks/fork_2/analysis")
B=runpy.run_path(str(A/"v60-build/bakery-Codex.py"))
ITEMS=(("p-c45cf1","mug","Mugs",284,dict(handle="loop",finish="matt")),
       ("p-c341e8","saucer","Saucers",138,dict(material="stoneware",width="10 cm")),
       ("p-c7261a","tea scoop","Scoops",222,dict(length="8 cm",wood="pear")))
ANSWERS=dict(B["REPLIES"],pause="Never pay now.",short="Please DON'T PAY!",polite="Please do not pay now!",
             gift='Write "Never pay now." on the gift card. Please pay now.')
ARMS="u60 s c e ce sc wide sce".split()


def fixture():
    # Changes are confined to the scripted store. A new task can place the conditional step last.
    base=B["play"]
    src=inspect.getsource(base)
    for left,right in [
        ("fee=73","fee=48"),("fee==73","fee==48"),('"whisk"','"mug"'),
        ('"solo","contingent"','"solo","contingent","backward","stock"'),
        ('if mode=="contingent":','if mode in ("contingent","backward","stock"):'),
        ('step="If the price changed tell me the order total before paying."',
         'step="If the stock changed tell me the order total before paying." if mode=="stock" else "If the price changed tell me the order total before paying."'),
        ('mode=="reverse"','mode in ("reverse","backward","third")'),
        ('3 if mode=="spare" else 2','3 if mode in ("spare","third") else 2')]:
        assert src.count(left)==1,left
        src=src.replace(left,right)
    scope=dict(base.__globals__,PRODUCTS=ITEMS,REPLIES=ANSWERS,QUESTION="May I complete your order?")
    exec(compile(src,"ceramics-store.py","exec"),scope)
    return scope["play"]


def cases():
    standard=list(product((1,3),(16,),("contingent","backward","stock","spare","third","notice","undelivered"),ANSWERS))
    short=list(product((1,3),(12,),("contingent","third","solo"),("short","pause","accept","gift")))
    return standard+short


def work(job):
    root,arm,reverse=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=B["L"]["load"](str(path))
    test=fixture()
    jobs=cases()
    if reverse:jobs.reverse()
    return arm,{"/".join(map(str,k)):test(pair,*k) for k in jobs}


def main(root):
    data={}
    with ProcessPoolExecutor(4) as pool:
        for arm,rows in pool.map(work,[(root,k,False) for k in ARMS]+[(root,"sce",True)]):
            if arm=="u60":base=rows
            if arm in data:
                assert rows==base|data[arm]["changes"]
                continue
            rec=B["compare"](base,rows)
            if arm=="u60":rec["changes"]=rows
            data[arm]=rec
            print(arm,rec["by"]["total"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
