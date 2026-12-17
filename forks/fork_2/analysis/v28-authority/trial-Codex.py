"""Generate diagnostic copies of scr. Every source is compiled outside the working agent."""
import ast, json, runpy, sys
from pathlib import Path
from hashlib import sha256

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/"v28-followup"
read=lambda file:json.loads(file.read_bytes())
control=read(PREV/"source-Codex.json")
source=runpy.run_path(str(PREV/"source-Codex.py"))


def now(text):
    # A time modifier on a whole negative imperative cannot authorize immediate payment.
    token='(?:pay|buy|check out|place the order)",w)'
    assert text.count(token)==1
    return text.replace(token,token.replace(')",w)',')( now)?",w)'))


def hearing(text):
    token="if (limit!='wait' or asking and"
    assert text.count(token)==1
    return text.replace(token,"if (limit!='wait' or q or asking and")


def snapshot(text):
    raw=text.encode()
    return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),room=899999-len(raw))


def generate(work,names):
    work.mkdir(parents=True,exist_ok=False)
    source["generate"](work/"pins",["base","scr"])
    for name in ("base","scr"):
        text=(work/"pins"/(name+".py")).read_text()
        assert snapshot(text)==control["trials"][name]
        (work/(name+".py")).write_text(text)
    ops={"n":now,"w":hearing}
    if any("f" in k for k in names):
        ops["f"]=runpy.run_path(str(HERE/"dialogue-trial-Codex.py"))["compact"]
    if any("k" in k for k in names):
        ops["k"]=runpy.run_path(str(HERE/"original-trial-Codex.py"))["coexist"]
    for letter,kind in [("o","original"),("d","dialogue"),("a","amount")]:
        if any(letter in k for k in names):
            module=runpy.run_path(str(HERE/(kind+"-trial-Codex.py")))
            ops[letter]=module["change"]
    def apply(seq):
        code=text
        for c in seq:
            code=ops[c](code)
        return code
    entries={k:control["trials"][k] for k in ("base","scr")}
    def prompts(code):
        return [ast.dump(n) for n in ast.walk(ast.parse(code)) if isinstance(n,ast.JoinedStr)]
    template=prompts(text)
    for name in names:
        code=apply(name)
        assert code==apply(name[::-1])
        compile(code,"<research>","exec")
        assert template==prompts(code)
        (work/(name+".py")).write_text(code)
        entries[name]=snapshot(code)
    return dict(parent=control["commit"],frozen=control["frozen"],trials=entries)


if __name__=="__main__":
    print(json.dumps(generate(Path(sys.argv[1]),sys.argv[2].split(",")),indent=2))
