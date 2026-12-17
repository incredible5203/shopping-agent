"""An offline, reversible source trial limited to adjacent numeric defaults of _Limits."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "d60c369b9e1aa457a122bc4c8a4d8049b52c6cfb2ea4b8a9daa99d58c54d9d47"
START = "class _Limits:\n"
END = "MODEL_LANES = "


def number(node):
    if not (isinstance(node, ast.Assign) and len(node.targets) == 1
            and node.lineno == node.end_lineno and isinstance(node.value, ast.Constant)
            and type(node.value.value) in (int, float)):
        return None
    target = node.targets[0]
    if (isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
            and target.value.id == "self"):
        return type(node.value.value)
    return None


def reduce_limits(source):
    assert source.count(START) == source.count(END) == 1
    old = source[source.index(START):source.index(END)]
    tree = ast.parse(old)
    assert len(tree.body) == 1 and isinstance(tree.body[0], ast.ClassDef)
    raw = old.splitlines(keepends=True)
    sites = []
    for fn in tree.body[0].body:
        assert isinstance(fn, ast.FunctionDef)
        i = 0
        while i < len(fn.body):
            a = fn.body[i]
            i += 1
            kind = number(a)
            if kind is None:
                continue
            group = [a]
            while (i < len(fn.body) and len(group) < 4 and number(fn.body[i]) is kind
                   and fn.body[i].lineno == group[-1].lineno + 1):
                group.append(fn.body[i])
                i += 1
            if len(group) < 2:
                continue
            names = [row.targets[0].attr for row in group]
            values = [row.value.value for row in group]
            assert len(set(names)) == len(names)
            original = "".join(raw[a.lineno-1:group[-1].lineno])
            assert original == "".join(f"        self.{k} = {v!r}\n" for k,v in zip(names,values,strict=True))
            revised = "        "+", ".join("self."+k for k in names)+" = "+", ".join(map(repr,values))+"\n"
            assert len(revised) <= 116
            sites.append((a.lineno, fn.name, names, values, original, revised))
    out = raw.copy()
    for start,_,names,_,original,revised in reversed(sites):
        assert "".join(out[start-1:start-1+len(names)]) == original
        out[start-1:start-1+len(names)] = [revised]
    new = "".join(out)
    restored = new.splitlines(keepends=True)
    metadata = []
    dropped = 0
    for start,method,names,values,original,revised in sites:
        assert restored[start-1] == revised
        restored[start-1:start] = original.splitlines(keepends=True)
        metadata.append(dict(method=method, before=start, after=start-dropped, names=names, values=values))
        dropped += len(names)-1
    assert "".join(restored) == old
    verify_ast(old, new, metadata)
    return source.replace(old,new,1), metadata


def verify_ast(old,new,metadata):
    lines = {r["after"] for r in metadata}
    class Expand(ast.NodeTransformer):
        def visit_Assign(self,node):
            if node.lineno not in lines:
                return node
            lines.remove(node.lineno)
            assert len(node.targets) == 1 and isinstance(node.targets[0],ast.Tuple)
            assert isinstance(node.value,ast.Tuple)
            return [ast.Assign(targets=[target],value=value,type_comment=None)
                    for target,value in zip(node.targets[0].elts,node.value.elts,strict=True)]
    assert ast.dump(Expand().visit(ast.parse(new))) == ast.dump(ast.parse(old)) and not lines


def change(source: str) -> str:
    return reduce_limits(source)[0]


def digest(s):
    return sha256(s.encode()).hexdigest()


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv)>1 else FORK/"agent.py"
    source = path.read_text()
    assert digest(source) == PIN
    out,sites = reduce_limits(source)
    if len(sys.argv)>2:
        with Path(sys.argv[2]).open("x") as f:
            f.write(out)
    print(json.dumps(dict(original=PIN, trial=digest(out), size=len(out.encode()),
                          saved=len(source.encode())-len(out.encode()), groups=len(sites)),indent=2))
