"""Only vary the scripted model after an offered mutation was diverted to a harmless question."""
from pathlib import Path
import json,sys,runpy,inspect
from hashlib import sha256
C=runpy.run_path(str(Path(__file__).with_name("ceramics-Codex.py")))
B=C["B"]


def fixture(shop):
    # Rebuild the relevant single-line subset in a separate namespace and change only the model proposal.
    old=B["play"]
    src=inspect.getsource(old)
    scope=dict(old.__globals__)
    if shop=="ceramics":
        scope.update(PRODUCTS=C["ITEMS"],REPLIES=C["ANSWERS"],QUESTION="May I complete your order?")
        for before,after in [("fee=73","fee=48"),("fee==73","fee==48"),('"whisk"','"mug"'),
                             ('mode=="reverse"','mode in ("reverse","third")'),
                             ('3 if mode=="spare" else 2','3 if mode in ("spare","third") else 2')]:
            assert src.count(before)==1
            src=src.replace(before,after)
    key='            tag,args=plan.pop(0)'
    assert src.count(key)==1
    src=src.replace(key,'''            if (plan and plan[0][0]=="buy" and not cart and len(messages)==1
                    and messages[0]["kind"]=="other" and messages[0]["body"]=={"reply":"Thank you."}):
                plan.insert(0,("cart",dict(item_id=next(iter(expected)),quantity=1)))
'''+key)
    exec(compile(src,"feedback-store.py","exec"),scope)
    return scope["play"]


def main(root):
    read=lambda k:json.loads((root/(k+".json")).read_bytes())
    data={}
    for shop in ("bakery","ceramics"):
        raw=read(shop)
        play=fixture(shop)
        controls=raw["u60"]["changes"]
        targets=[k for k in controls if k.startswith("1/") and k.split("/")[2] in ("spare","third")]
        for arm in ("u60","wce"):
            path=root/"arms"/(arm+".py")
            assert sha256(path.read_bytes()).hexdigest()==read("sources")["trials"][arm]["sha256"]
            pair=B["L"]["load"](str(path))
            prior=controls if arm=="u60" else controls|raw["wide"]["changes"]|raw["ce"]["changes"]
            baseline={k:prior[k] for k in targets}
            rows={}
            for k in targets:
                n,h,mode,label=k.split("/")
                rows[k]=play(pair,int(n),int(h),mode,label)
                assert rows[k]["messages"][0]==baseline[k]["messages"][0]
                assert baseline[k]["actions"][:3]==rows[k]["actions"][:3]
            data.setdefault(shop,{})[arm]=B["compare"](baseline,rows)
            print(shop,arm,data[shop][arm]["by"]["total"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
