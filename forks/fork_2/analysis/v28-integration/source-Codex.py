"""Reproduce the two independent reductions and check their composition in scratch."""
import ast, json, runpy, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
AUTH=HERE.parent/"v28-authority"
PREV=HERE.parent/"v28-followup"
load=lambda d,k:runpy.run_path(str(d/(k+"-Codex.py")))
trial=load(AUTH,"trial")
snapshot=trial["snapshot"]
shared=load(HERE,"base")["reduce_source"]
checkout=load(HERE,"compact-authority")["change"]
PINS={
    "lean":"5742fb0ecf6588ffd2afeb40b5c36c7eb39c6adb174be7162522655e86df6999",
    "compact":"526a2aa98ba1a866218520b10282525b060a5f4490cec3884511fd0a7cc56b25",
    "combined":"47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08",
}


def regions(text):
    lines=text.splitlines(keepends=True)
    names={"_Limits","Request.read_budget","Request.record_spending","Request.request_scope",
           "Interview.note_reply","Ending.purchase_hold"}
    result={}
    for cls in ast.parse(text).body:
        if isinstance(cls,ast.ClassDef):
            for name,node in [(cls.name,cls)]+[(cls.name+"."+fn.name,fn) for fn in cls.body if isinstance(fn,ast.FunctionDef)]:
                if name in names:
                    result[name]="".join(lines[node.lineno-1:node.end_lineno])
    assert result.keys()==names
    return result


def transplant(original,reduced,feature):
    left,right=regions(original),regions(feature)
    def renamed(regions):
        body=regions["Interview.note_reply"]
        call="answer = _observation(reply)"
        assert body.count(call)==1
        return {**regions,"Interview.note_reply":body.replace(call,"answer = _obs(reply)")}
    lean,updated=renamed(left),renamed(right)
    assert lean==regions(reduced)
    combined=reduced
    for name,before in left.items():
        assert before!=right[name] and original.count(before)==combined.count(lean[name])==1
        original=original.replace(before,right[name])
        combined=combined.replace(lean[name],updated[name])
    assert original==feature and regions(combined)==updated
    return combined


def reapply(text):
    for folder,name,operation in [
            (PREV,"reserve","change"),(PREV,"initial","compact"),(PREV,"reply","change"),
            (AUTH,"original-trial","change"),(AUTH,"dialogue-trial","change"),
            (AUTH,"amount-trial","change"),(AUTH,"trial","now"),(AUTH,"original-trial","coexist")]:
        text=load(folder,name)[operation](text)
    return checkout(text)


def generate(work):
    manifest=trial["generate"](work,["odank"])
    pinned=json.loads((AUTH/"trial-Codex.json").read_bytes())
    for k,item in manifest["trials"].items():
        assert item==pinned["trials"][k]
    base,expanded=[(work/(k+".py")).read_text() for k in ("base","odank")]
    lean,stats=shared(base)
    compact=checkout(expanded)
    combined,again=shared(compact)
    assert stats==again
    alternate,third=shared(expanded)
    assert third==stats and checkout(alternate)==combined
    assert transplant(base,lean,compact)==combined==reapply(lean)
    for name,text in (("lean",lean),("compact",compact),("combined",combined)):
        compile(text,"<scratch>","exec")
        summary=snapshot(text)
        assert summary["sha256"]==PINS[name]
        manifest["trials"][name]=summary
        with (work/(name+".py")).open("xb") as file:
            file.write(text.encode())
    size=lambda k:manifest["trials"][k]["bytes"]
    return dict(**manifest,common=stats,checkout_saved=size("odank")-size("compact"),
                saved_from_expanded=size("odank")-size("combined"),net_from_base=size("base")-size("combined"),
                identical=["reduce after checkout changes","reverse reductions",
                           "replace six regions in lean","reapply all eight original operations on lean"])


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    print(json.dumps(generate(Path(sys.argv[1])),indent=2))
