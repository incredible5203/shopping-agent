"""Factor the failures in the mixed edit and amount panel. Keep order consent unchanged."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
once=S["load"]("price")["edit"]


def intake(text):
    pattern="r'(?:never|do not) pay|cancel my request|"
    return once(text,pattern,pattern+"(?:please )?(?:leave (?:the|my) (?:cart|basket) alone|do not add anything to (?:the|my) (?:cart|basket))|")


def denial(text):
    key="            if actions and w:\n"
    entry="            if self.edit_rule and limit=='' and re.fullmatch(r'(?:please )?do not (?:pay|check out)',words.strip().lower().rstrip('.!')) and re.fullmatch(r'any (?:final |further )?instructions\\?',text.strip(),re.I) and answer in (words,{'reply':words},{'value':words}): self.mandate='hold'\n"
    return once(text,key,entry+key)


def main(root,previous):
    ref=S["read"](HERE/"selection-Codex.json")["trials"]
    root.mkdir(parents=True,exist_ok=False)
    trials={}
    for name in ("base","amount","full"):
        text=(previous/(name+".py")).read_text()
        assert S["snapshot"](text)["sha256"]==ref[name]["sha256"]
        trials[name]=text
        if name=="base":continue
        assert denial(intake(text))==intake(denial(text))
        trials[name+"I"]=intake(text)
        trials[name+"D"]=denial(text)
        trials[name+"ID"]=intake(denial(text))
    for key,text in trials.items():
        compile(text,"<compound>","exec")
        (root/(key+".py")).write_text(text)
    return dict(control=S["PIN"],trials={k:S["snapshot"](v) for k,v in trials.items()})


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),indent=1))
