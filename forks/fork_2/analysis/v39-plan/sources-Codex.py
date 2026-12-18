"""Temporary source construction from the v38 freeze. Never writes the live agent."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json,runpy,sys,subprocess

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PLAN=HERE.parent/"v38-plan"
S=runpy.run_path(str(PLAN/"sources-Codex.py"))
A=S["A"]
B=S["V"]
once=S["once"]
PIN="add1b2d7d7e90b5048821443d629613a93220404cd8fb7691c26e33078ba6aa1"
POINT=S["POINT"]
KEYS="vote"
VETO=r"""            if direct and topic and not self.order_events and self.chosen and not limit and re.fullmatch(r"(?:no,? |please )?(?:do not|don't|never) (?:pay|check out|place (?:my|the) order)(?: now)?|i will (?:pay|handle payment) myself",instruction):
                self.mandate='hold'
                if active:self.pay_term=active
"""
HUE=r"(?:(?:soft|pale|muted|deep|dark|light|warm|cool|bright|rich|dusty|silky|frosted|antique|satin|burnt|sunlit|mint|moss|fern|olive|leaf|sea|glass|ocean|lake|sky|silver|forest|pearl|rust|navy|charcoal|plum|blue|red|yellow|orange|green) ){3,7}(?:black|white|blue|red|yellow|brown|green|purple|pink|orange|teal|gr[ae]y)"
COLOR=r"""explicit and key in ('color','colour') and re.fullmatch(r'HUE',hits[0],re.I) and re.fullmatch(r'i (?:prefer|like|want) '+re.escape(hits[0])+r'(?:,? please)?[.! ]*',answer.strip(),re.I) or """.replace("HUE",HUE)
WOOD="|alder|chestnut|poplar)"
WOOD_MORE="|alder|chestnut|poplar|sycamore|sandalwood|ebony|larch|cypress|redwood)"
PLACE="ordinal or explicit and key in ('finish','color','colour','material')"
PACK="and not self.order_events and limit in ('hold','stop') and "+S["YES"]
CANCEL="and self.cancelled_order and limit=='stop' and direct and topic and "+S["YES"]


def control():
    data=(FORK/"agent_v38.py").read_bytes()
    assert len(data)==899739 and sha256(data).hexdigest()==PIN
    meta=json.loads((FORK/"agent_v38.json").read_bytes())
    assert meta["artifact"]==dict(bytes=len(data),sha256=PIN) and meta["gates"]["ok"]
    for path in ("agent.py","dist/agent.py"):
        assert subprocess.check_output(["git","show","4b695d61b:forks/fork_2/"+path],cwd=FORK)==data
    return data.decode()


def apply(text,keys):
    if "v" in keys:text=once(text,POINT,VETO+POINT)
    if "o" in keys:
        text=once(text,WOOD,WOOD_MORE)
        text=once(text,PLACE,COLOR+PLACE)
    if "t" in keys:
        text=once(text,PACK,PACK[:-1]+""",'yes, that’s fine',"yes, that's fine",'yes please','yes, please')""")
        text=once(text,"(?:matte|glossy|satin|black|white|off-white|ivory",
                  "(?:matte|glossy|satin|velvet|recycled|embossed|textured|silk|linen|metallic|black|white|off-white|ivory")
    if "e" in keys:
        text=once(text,CANCEL,CANCEL[:-1]+""",'maybe','perhaps','not sure','i am not sure',"i'm not sure","i'm not certain",'i am not certain','undecided')""")
    return text


def make(dest):
    text=control()
    room,layout=A["compact"](text,2)
    arms=dict(base=B["control"](),u38=text,room=room)
    for n in range(1,len(KEYS)+1):
        for letters in combinations(KEYS,n):
            key="".join(letters)
            arms[key]=apply(room,key)
            assert all(apply(arms[key.replace(k,"") or "room"],k)==arms[key] for k in key)
    proof=S["structure"](room,arms[KEYS],["Interview.note_reply","Interview.offer_choices"])
    return dict(B["save"](dest,arms),selected=KEYS,components={},structure=proof,layout=layout,frozen=PIN)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
