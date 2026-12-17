"""Restrict a zero-contact fallback to an affirmative approval duty with no other action."""
from pathlib import Path
import ast,json,runpy,sys

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"source-Codex.py"))
GRAMMAR=r"""                and re.fullmatch(r'(?:ask me to approve (?:the |my )?(?:order|purchase)(?: before (?:buying|ordering))?|(?:get|obtain|wait for) my (?:approval|permission|consent)(?: before (?:buying|ordering))?)(?:\. only (?:buy|order) if i say yes)?[.!]?',steps[0]['step'].strip(),re.I)
"""


def change(text):
    gate=M["gate"](text)
    at="                and self.approval_hold(steps) and not self.checkout_quote_pending and not self.checkout_pending):"
    assert gate.count(at)==1
    return gate.replace(at,GRAMMAR+at)


def main(root):
    data=M["read"](HERE/"source-Codex.json")
    trials=data["trials"]
    src=M["original"]()
    for name in ("base","s","p","r","sp","sr","pr","spr"):
        text=(root/(name+".py")).read_text()
        assert M["snapshot"](text)["sha256"]==trials[name]["sha256"]
        result=change(text)
        key="h" if name=="base" else name+"h"
        reverse=change(src)
        for flag,kind in [("r","reply"),("p","price"),("s","scope")]:
            if name!="base" and flag in name:
                reverse=M["module"](kind)["change"](reverse)
        assert result==reverse
        compile(result,"<trial>","exec")
        a,b=M["shape"](text),M["shape"](result)
        assert a[:2]==b[:2] and {k for k in a[2] if a[2][k]!=b[2][k]}=={"CartGate.gate"}
        trials[key]=dict(**M["snapshot"](result),methods=sorted([*trials[name]["methods"],"CartGate.gate"]))
        assert trials[key]["room"]>0
        (root/(key+".py")).write_text(result)
    return data


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
