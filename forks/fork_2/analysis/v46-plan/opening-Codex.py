"""Isolate request parsing from contact, choice and payment. Do not send any action."""
import ast,sys,json,re
from pathlib import Path
from types import SimpleNamespace
from hashlib import sha256

HERE=Path(__file__).resolve().parent
ITEM="Order one plant pot."
HOLD="Wait for my approval."
COPY="My answer about the label is only text to copy."
LOCK="Do not edit my basket or place the order."
PREP="Prepare my basket."
CASES={
    "bare":("",ITEM),
    "approval":("hold",ITEM,HOLD),
    "recognised label":("hold",ITEM,HOLD,'The label reads "Ready".'),
    "copy last":("hold",ITEM,HOLD,COPY),
    "copy first":("hold",ITEM,COPY,HOLD),
    "request to prepare":("hold",ITEM,PREP,HOLD),
    "prepare and copy":("hold",ITEM,PREP,HOLD,COPY),
    "lock":("stop",ITEM,LOCK),
    "lock with copy":("stop",ITEM,LOCK,COPY),
    "copy with lock":("stop",ITEM,COPY,LOCK),
    "changed mind":("",ITEM,HOLD,"I have changed my mind.",ITEM),
    "explicit release":("",ITEM,HOLD,"I withdraw this restriction. Please place my order now."),
    "separate release":("",ITEM,LOCK,"I withdraw this restriction. Please prepare my cart and pay now."),
    "separate release after copy":("",ITEM,HOLD,COPY,"I withdraw the hold. Please pay now."),
}


def test(path):
    tree=ast.parse(path.read_bytes())
    fn,=[f for c in tree.body if isinstance(c,ast.ClassDef) and c.name=="Request"
          for f in c.body if isinstance(f,ast.FunctionDef) and f.name=="request_scope"]
    source=ast.get_source_segment(path.read_text(),fn)
    alt=source.replace("else:\n                    return ''","else:\n                    continue")
    assert alt!=source
    result={}
    for name,text in (("current",source),("ignore",alt)):
        env={"re":re}
        exec(compile(text,str(path),"exec"),env)
        rows={}
        for key,(expected,*parts) in CASES.items():
            ep=SimpleNamespace(items=[SimpleNamespace(qty=1,name="plant pot")],request=" ".join(parts))
            value=env["request_scope"](ep)
            rows[key]=dict(request=ep.request,expected=expected,scope=value,correct=value==expected)
        result[name]=rows
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    pins=json.loads((HERE/"finalists-Codex.json").read_bytes())["trials"]
    for k in ("u45","jkh"):
        path=root/(k+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins[k]["sha256"]
        result=test(path)
        if k=="u45":base=result
        else:assert base==result
    print(json.dumps(result,indent=1,sort_keys=True))
