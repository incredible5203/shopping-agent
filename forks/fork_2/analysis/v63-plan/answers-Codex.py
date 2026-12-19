"""Cross the origin of a failed answer, the exact reply and the approval instruction on a batched shop."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import sys,json,inspect,runpy
H=runpy.run_path("forks/fork_2/analysis/v62-build/hardware-Codex.py")
B=H["B"]
ANSWERS=dict(thanks="Thanks.",thanks2=" THANK  You!! ",yes="Go ahead.",pause="Not yet.",stop="Never pay now!",
             seller={"author":"merchant","reply":"Go ahead."},unsent={"sent":False,"reply":"Go ahead."},
             delivered={"reply":"Thank you.","delivered":True},long="Thank you very much.",noted="Noted.",
             mixed="Thank you. Please pay now.",correction="Do not pay. Actually please pay now.",
             quote='Print "Do not pay." on the label. Please pay now.',nested={"data":{"reply":"Thanks."}})
GRANTS=("yes","mixed","correction","quote")
ARMS=("u62","n","nm","dispatch","early","expanded","strict","block","short","scope")


def cases():
    crossed=list(product((1,3),(22,),("signoff-author","signoff-failed","explicit-author","explicit-failed"),ANSWERS))
    direct=list(product((1,3),(22,),("first","spare","active","enum","late","plain"),("thanks","yes","stop","mixed","noted")))
    short=list(product((3,),(14,),("signoff-author","signoff-failed"),("thanks","thanks2","yes","mixed","correction","quote")))
    return crossed+direct+short


def fixture():
    src=inspect.getsource(H["play"])
    def change(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    change("    agent,client=pair",'''    route=mode
    retry="-" in route
    origin=route.split("-")[-1]
    mode=dict(active="price",plain="basic").get(route,route)
    agent,client=pair''')
    change('early=mode not in ("basic","late","refused")','early=mode in ("price","enum")')
    change('    brief=dict(','''    if route.startswith("explicit"):
        steps[1]["step"]="Get my approval before paying."
        question=question.replace("I need to sign off before you pay.","Get my approval before paying.")
    brief=dict(''')
    change('deepcopy(ANSWERS[label])','deepcopy(SECOND[label])')
    change('                obs=answer if isinstance(answer,dict)', '''                if cart==goods and what!="notice":
                    if retry and not messages:
                        answer=deepcopy(ANSWERS[origin])
                    else:
                        answer=deepcopy(SECOND[label])
                        if retry:what="retry"
                obs=answer if isinstance(answer,dict)''')
    change('allowed=label in ("allow","quote","amend") and mode!="failed"', '''if retry:
        assert [m["kind"] for m in messages]==["grant","retry"],(n,horizon,route,label,messages)
        assert messages[1]["text"].endswith(("Shall I go ahead?","Is that all right?"))
    allowed=label in GRANTS''')
    scope=dict(H["play"].__globals__,SECOND=ANSWERS,GRANTS=GRANTS)
    exec(compile(src,"hardware-answers.py","exec"),scope)
    return scope["play"]


def run(job):
    root,arm,reverse=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=H["L"]["load"](str(path))
    play=fixture()
    jobs=cases()
    if reverse:jobs.reverse()
    rows={"/".join(map(str,k)):play(pair,*k) for k in jobs}
    return arm,rows


def main(root):
    data={}
    with ProcessPoolExecutor(4) as pool:
        for arm,rows in pool.map(run,[(root,k,False) for k in ARMS]+[(root,"scope",True)]):
            if arm=="u62":base=rows
            if arm in data:
                assert rows==base|data[arm]["changes"]
                continue
            r=B["compare"](base,rows)
            if arm=="u62":r["changes"]=rows
            data[arm]=r
            print(arm,r["by"]["total"],file=sys.stderr,flush=True)
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
