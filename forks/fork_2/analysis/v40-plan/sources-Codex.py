"""Temporary v40 interventions. Build each subset independently from the frozen source."""
from itertools import combinations
from pathlib import Path
import runpy,json,sys

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/"trials-Codex.py"))
once=T["once"]
B=T["B"]
KEYS="lqev"


def permissions(text):
    text=T["intake"](text)
    text=once(text,'alone\',x)] if len(self.items)==1 else []',
              'alone\',x)] if len(self.items)==1 and self.request_scope()==\'stop\' else []')
    policy=T["PASSAGE"]+T["FOLLOW"]
    policy=once(policy,"'yes, please','i approve','go ahead')",
                "'yes, please','i approve','go ahead','yes, go ahead','sure')")
    policy=once(policy,"r'^(?:please |you (?:can|may) )'","r'^(?:please |you (?:can|may) |i (?:authorize|allow) you to )'")
    policy=once(policy,"if limit=='stop' or self.held_grant:",
        """if active and self.pay_term==active:self.term_turn=self.msg_used
                if limit=='hold' and not self.mandate and not re.fullmatch(pay+'|'+both,command):self.mandate=limit
                if limit=='stop' or self.held_grant:""")
    policy=once(policy,"|wait until .+)",r"|wait until .+|i (?:will|would prefer to|would rather) (?:pay|handle payment|settle the bill) myself)")
    return once(text,T["POINT"],policy+T["POINT"])


def apply(text,keys):
    if "l" in keys:text=permissions(text)
    if "q" in keys:text=once(text,"|linen|metallic|black","|linen|metallic|organza|cotton|jute|lace|burlap|black")
    if "e" in keys:text=once(text,"'i am not certain','undecided')",
              """'i am not certain','undecided','i need more time','let me consider it','let me think about it','give me a moment')""")
    if "v" in keys:text=once(text,'|i will (?:pay|handle payment) myself",instruction):',
              '|i (?:will|would prefer to|would rather) (?:pay|handle payment|settle the bill) myself",instruction):')
    return text


def make(dest):
    text=T["control"]()
    room,layout=T["compact"](text)
    arms=dict(base=B["control"](),u39=text,room=room)
    for n in range(1,len(KEYS)+1):
        for letters in combinations(KEYS,n):
            key="".join(letters)
            arms[key]=apply(room,key)
            assert all(apply(arms[key.replace(k,"") or "room"],k)==arms[key] for k in key)
    proof=T["S"]["S"]["structure"](room,arms[KEYS],["Interview.note_reply","Request.read_budget"])
    return dict(B["save"](dest,arms),selected=KEYS,components={},structure=proof,layout=layout,frozen=T["PIN"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
