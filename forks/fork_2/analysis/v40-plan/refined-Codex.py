"""Bind a buyer's compound grant to a verified selection in the same turn."""
from itertools import combinations
from pathlib import Path
import runpy,json,sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
T=S["T"]
B=T["B"]
once=T["once"]
KEYS="rqev"


def refine(text):
    text=once(text,"                if waive:command=waive[1] or waive[2]\n",
r"""                if waive:command=waive[1] or waive[2]
                if limit=='stop' and direct and not topic and not self.held_cart() and self.choice_due() and (m:=re.fullmatch(r'i (?:prefer|like|want) ([\w-]+(?: [\w-]+){0,7})\. (?:please |you (?:may|can) |i authorize you to )'+both,instruction)):
                    self.basket_choice=self.msg_used,m[1]
""")
    text=once(text,"                need = key + ': ' + hits[0]",
"""                if not earlier and explicit and prior_scope=='stop' and key in ('color','colour','finish','material','size') and hits[0] in values[:4] and getattr(self,'basket_choice',None)==(self.msg_used,hits[0].lower()):self.mandate=''
                need = key + ': ' + hits[0]""")
    return text


def apply(raw,letters):
    raw=S["apply"](raw,letters.replace("r","l"))
    return refine(raw) if "r" in letters else raw


def make(dest):
    text=T["control"]()
    room,layout=T["compact"](text)
    arms=dict(base=B["control"](),u39=text,room=room)
    for n in range(1,len(KEYS)+1):
        for letters in combinations(KEYS,n):
            key="".join(letters)
            arms[key]=apply(room,key)
            assert all(apply(arms[key.replace(k,"") or "room"],k)==arms[key] for k in key)
    proof=T["S"]["S"]["structure"](room,arms[KEYS],["Interview.note_reply","Interview.offer_choices","Request.read_budget"])
    return dict(B["save"](dest,arms),selected=KEYS,components={},structure=proof,layout=layout,frozen=T["PIN"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
