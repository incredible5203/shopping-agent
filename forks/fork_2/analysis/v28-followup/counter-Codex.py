"""Audit three private write-only metrics and omit their updates in a disposable arm."""
import ast
from collections import Counter
import json
from pathlib import Path
import re
import sys
from hashlib import sha256

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "d60c369b9e1aa457a122bc4c8a4d8049b52c6cfb2ea4b8a9daa99d58c54d9d47"
REMOVED = {
    ("_EnvLane","open_groups"): "        self.grouped = self.unused = 0\n",
    ("_EnvLane","drop"): "            self.unused += len(gone)\n",
    ("_EnvLane","keep_group"): "        self.grouped += 1\n",
    ("Interview","_state"): "        self.list_asks = 0\n",
    ("Interview","count_ask"): "        self.list_asks += 1\n",
}
FIELDS = {"grouped","unused","list_asks"}


def change(source: str) -> str:
    for old in REMOVED.values():
        assert source.count(old)==1
        source = source.replace(old,"")
    return source


def verify(source):
    tree = ast.parse(source)
    raw = source.splitlines(keepends=True)
    targets = {}
    for c in tree.body:
        if not isinstance(c,ast.ClassDef):
            continue
        for f in c.body:
            pair = (c.name,getattr(f,"name",None))
            if pair not in REMOVED:
                continue
            hits = [n for n in ast.walk(f) if isinstance(n,(ast.Assign,ast.AugAssign))
                    and n.lineno==n.end_lineno and raw[n.lineno-1]==REMOVED[pair]]
            assert len(hits)==1
            targets[hits[0].lineno] = pair
    assert len(targets)==len(REMOVED)
    counts,indirect = Counter(),Counter()
    for n in ast.walk(tree):
        if isinstance(n,ast.Attribute) and n.attr in FIELDS:
            assert n.lineno in targets and isinstance(n.ctx,ast.Store)
            assert isinstance(n.value,ast.Name) and n.value.id=="self"
            counts[n.attr] += 1
        if isinstance(n,ast.Constant) and isinstance(n.value,str):
            assert n.value not in FIELDS
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in {
                "getattr","hasattr","delattr","setattr","vars","dir"}:
            assert len(n.args)>=2 and isinstance(n.args[1],ast.Constant) and n.args[1].value not in FIELDS
            indirect[n.func.id] += 1
        if isinstance(n,ast.Attribute) and n.attr=="__dict__":
            assert re.search(r"self\.__dict__\.(get|setdefault)\(['\"]",raw[n.lineno-1])
            indirect["__dict__"] += 1
    assert counts==Counter({k:2 for k in FIELDS})
    assert all(len(re.findall(r"\b"+k+r"\b",source))==2 for k in FIELDS)
    class Drop(ast.NodeTransformer):
        def visit_Assign(self,n):
            return None if n.lineno in targets else n
        visit_AugAssign=visit_Assign
    out = change(source)
    assert ast.dump(Drop().visit(tree))==ast.dump(ast.parse(out))
    restored = out.splitlines(keepends=True)
    for line,pair in sorted(targets.items()):
        restored.insert(line-1,REMOVED[pair])
    assert "".join(restored)==source
    return dict(lines={str(i):".".join(fn) for i,fn in sorted(targets.items())},
                initializations_and_increments=counts,reflective_uses_checked=indirect,
                original=sha256(source.encode()).hexdigest(),trial=sha256(out.encode()).hexdigest(),
                bytes=len(out.encode()),saved=len(source.encode())-len(out.encode()))


if __name__=="__main__":
    path = Path(sys.argv[1]) if len(sys.argv)>1 else FORK/"agent.py"
    source = path.read_text()
    assert sha256(source.encode()).hexdigest()==PIN
    result = verify(source)
    if len(sys.argv)>2:
        with Path(sys.argv[2]).open("x") as f:
            f.write(change(source))
    print(json.dumps(result,indent=2))
