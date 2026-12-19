"""Temporary comparisons after the v57 freeze. Never install an arm."""
from hashlib import sha256
from pathlib import Path
import sys,runpy,json

A=Path("forks/fork_2/analysis")
F=A.parent
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
PIN="efaf2523ffd99d63e86d7e71bd57e3efb8b9fb082bc657623e77ee98bcee78dd"
ARMS=("a","b","t","ab","at","bt","abt","c","ac","bc","abc","abct","ct","bct")


def once(src,left,right):
    assert src.count(left)==1,left
    return src.replace(left,right)


def change(src,op):
    if op=="a":
        return once(src,"elif re.fullmatch(r'do not check out if the (cost|total) exceeds",
                    "elif re.fullmatch(r'do not (?:check out|pay) if the (cost|total) exceeds")
    if op=="b":
        return once(src,"us )?cents',p) for p in entries]",
                    "us )?cents',p) for p in entries if plan or p not in ('prepare my cart','prepare my basket')]")
    if op=="t":
        prior="(?:pay(?: for (?:it|this|the order))?|settle the bill|cover the (?:bill|cost)) myself"
        src=once(src,"|i(?:'ll| will) arrange my own payment|","|")
        return once(src,prior,"(?:arrange my own payment|"+prior+")")
    if op=="c":
        return once(src,'grant=re.fullmatch(r"(?:please |you may )?(?:check out|pay|buy|',
                    r'grant=re.fullmatch(r"(?:i approve this order\. )?(?:please |you may )?(?:check out|pay|buy|')
    raise ValueError(op)


def build(src,arm):
    for op in arm:src=change(src,op)
    return src


def main(root):
    raw=(F/"agent_v57.py").read_bytes()
    assert len(raw)==899897 and sha256(raw).hexdigest()==PIN
    if "--working" in sys.argv:assert raw==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    src=raw.decode()
    arms=dict(base=B["control"](),u57=src)
    for k in ARMS:
        temp=build(src,k)
        assert temp==build(src,k[::-1])
        arms[k]=temp
    return dict(B["save"](root,arms),reference=PIN)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
