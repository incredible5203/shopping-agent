"""Reconstruct the controlled variants from the pinned working source, without editing it."""
from pathlib import Path
from hashlib import sha256
import ast,sys,runpy,json,subprocess

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
ROOT=FORK.parents[1]
COMMIT="1573798d73c5242af2b608c280a4c4bcafa6ada8"
PIN="d60c369b9e1aa457a122bc4c8a4d8049b52c6cfb2ea4b8a9daa99d58c54d9d47"
P=runpy.run_path(str(HERE.parent/"v28-plan/source-Codex.py"))
snap=P["snapshot"]
def module(name):
    return runpy.run_path(str(HERE/(name+"-Codex.py")))


def original():
    raw=subprocess.check_output(["git","show",COMMIT+":forks/fork_2/agent.py"],cwd=ROOT)
    dist=subprocess.check_output(["git","show",COMMIT+":forks/fork_2/dist/agent.py"],cwd=ROOT)
    assert raw==dist and len(raw)==899974 and sha256(raw).hexdigest()==PIN
    assert P["source"]().encode()==(FORK/"agent_v27.py").read_bytes()
    return raw.decode()


def generate(root,names):
    root.mkdir(exist_ok=False,parents=True)
    source=original()
    init,reply,amount,reserve=(module(k) for k in ("initial","reply","threshold","reserve"))
    ops={"i":init["change"],"r":reply["change"],"t":lambda s:amount["threshold"](s,"unchanged"),"s":reserve["change"]}
    ops["c"]=init["compact"]
    def public(tree):
        return [(n.name,ast.dump(n.args),ast.dump(n.returns) if n.returns else None)
                for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)]
    def bodies(tree):
        return [ast.dump(n) for n in ast.walk(tree) if isinstance(n,ast.JoinedStr)]
    tree=ast.parse(source)
    signatures=public(tree)
    formatted=bodies(tree)
    def apply(seq):
        text=source
        for op in seq:text=ops[op](text)
        return text
    records={}
    for name in names:
        seq="" if name=="base" else name
        text=apply(seq)
        if len(seq)>=2:
            assert text==apply(seq[::-1]),name
        t=ast.parse(text)
        assert public(t)==signatures and bodies(t)==formatted
        compile(text,"<trial>","exec")
        path=root/(name+".py")
        path.write_text(text)
        assert path.read_text()==text
        records[name]=snap(text)
    return dict(commit=COMMIT,control=snap(source),frozen=snap(P["source"]()),signatures=len(signatures),
                formatted=len(formatted),trials=records)


if __name__=="__main__":
    print(json.dumps(generate(Path(sys.argv[1]),sys.argv[2].split(",")),indent=2))
