"""Follow the state intervention with three bounded parser changes on disposable sources."""
from itertools import combinations
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"source-Codex.py"))
PINS=M["read"](HERE/"approval-Codex.json")["trials"]


def apply(code,flags):
    def edit(a,b):
        nonlocal code
        assert code.count(a)==1,a
        code=code.replace(a,b)
    for k in flags:
        if k=="i":
            a="r'(?:never|do not) pay|cancel my request|"
            edit(a,a+"(?:i (?:like|prefer)|the recipient (?:likes|prefers)) [a-z]+|")
        if k=="t":
            a="                    pass\n                elif limit in ('hold','stop') and q and not asking"
            edit(a,"                    if ceiling: self.pay_term=ceiling\n"+a.split("\n",1)[1])
            a="                if q and not property_reply and (not self.shopper_words or limit is None):"
            edit(a,"                if ceiling and q and asking and not property_reply and w in ('yes','yes, proceed','yes proceed','go ahead','i approve'):\n                    self.pay_term=ceiling\n"+a)
        if k=="v":
            a="self.mandate=None if q and not self.shopper_words and w in ('yes','go ahead','i approve','please pay now','please check out now') else ''"
            edit(a,"self.mandate=None if q and (not self.shopper_words and w in ('yes','go ahead','i approve') or w in ('please pay now','please check out now')) else ''")
    return code


def main(root):
    original=(root/"sprh.py").read_text()
    assert M["snapshot"](original)["sha256"]==PINS["sprh"]["sha256"]
    signature,prompts,bodies=M["shape"](original)
    result={}
    for n in range(1,4):
        for seq in combinations("itv",n):
            name="".join(seq)
            text=apply(original,seq)
            assert text==apply(original,reversed(seq))
            sig,fmt,new=M["shape"](text)
            changes=sorted(k for k in new if new[k]!=bodies[k])
            expected=set("Request.read_budget" if k=="i" else "Interview.note_reply" for k in seq)
            assert changes==sorted(expected) and signature==sig and prompts==fmt
            compile(text,"<trial>","exec")
            result[name]=dict(**M["snapshot"](text),methods=changes)
            assert result[name]["room"]>0
            (root/(name+".py")).write_text(text)
    return dict(control=PINS["sprh"]["sha256"],trials=result)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
