"""Disposable trials only. Start from the immutable v37 distribution."""
from hashlib import sha256
from pathlib import Path
from itertools import combinations
import ast,json,runpy,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
P=HERE.parent/"v36-residual"
A=runpy.run_path(str(P/"amount-Codex.py"))
V=A["SOURCE"]["B"]
once=A["once"]
PIN="5712d5125cf766a238f999954f699a75b87fe45d6af5124be80db79d11ce7922"
POINT="            if self.held_grant and direct and topic and ("
YES="instruction in ('yes','yes, proceed','go ahead','i approve')"
ATTR="(?:(?:dark|light|pale|bright|deep|soft|warm|cool|pearl|rust|forest|navy|sky) ){0,2}(?:matte|glossy|satin|black|white|off-white|ivory|gr[ae]y|navy|blue|red|green|purple|pink|gold|silver|yellow|brown|orange|teal)"
Q=r"""            if simple and not active and not self.order_events and limit in ('hold','stop') and YES and re.fullmatch(r'(?:should|can|may|shall|could) (?:the |your )?(?:outer |gift )?(?:box|wrapper|wrapping|ribbon|packaging|envelope|bag|paper|card) be ATTR\?',text.strip(),re.I):self.mandate=limit
""".replace("YES",YES).replace("ATTR",ATTR)
E="""            if self.order_events and self.cancelled_order and limit=='stop' and direct and topic and YES:self.mandate='stop'
""".replace("YES",YES)
WOOD="spruce|maple|ash|cedar|birch|teak|beech"
WIDTH=r"i (?:prefer|like|want) [\w-]+(?: [\w-]+){0,4}\. (leave"
EXTRA="|cherry|rosewood|acacia|elm|hickory|alder|chestnut|poplar"
KEYS="qemw"


def control():
    data=(FORK/"agent_v37.py").read_bytes()
    assert len(data)==898940 and sha256(data).hexdigest()==PIN
    metadata=json.loads((FORK/"agent_v37.json").read_bytes())
    assert metadata["artifact"]==dict(bytes=len(data),sha256=PIN)
    assert metadata["gates"]["ok"] and metadata["build_commit"].startswith("bcc02d3d1")
    return data.decode()


def apply(text,keys):
    if "q" in keys:text=once(text,POINT,Q+POINT)
    if "e" in keys:text=once(text,POINT,E+POINT)
    if "m" in keys:text=once(text,WOOD,WOOD+EXTRA)
    if "w" in keys:text=once(text,WIDTH,WIDTH.replace("{0,4}","{0,7}"))
    return text


def structure(before,after,methods):
    old,new=map(ast.parse,(before,after))
    first,src,_=A["T"]["index"](old)
    last,dst,_=A["T"]["index"](new)
    changed=sorted(k for k in src if ast.dump(src[k])!=ast.dump(dst[k]))
    assert first==last and set(changed)==set(methods)
    for k in changed:dst[k].body=src[k].body
    assert ast.dump(old)==ast.dump(new)
    return dict(signatures=len(first),changed=changed)


def make(dest):
    text=control()
    arms=dict(base=V["control"](),u37=text)
    for n in range(1,len(KEYS)+1):
        for keys in combinations(KEYS,n):
            key="".join(keys)
            arms[key]=apply(text,key)
            assert all(apply(arms[key.replace(k,"") or "u37"],k)==arms[key] for k in keys if k not in "qe" or "q" not in key or "e" not in key or k=="e")
    proof=structure(text,arms[KEYS],["Interview.note_reply","Interview.offer_choices"])
    return dict(V["save"](dest,arms),selected=KEYS,components={},structure=proof,frozen=PIN)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
