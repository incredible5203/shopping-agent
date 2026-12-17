"""Build disposable v29 planning arms. Never overwrite a version or a live source."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import ast,json,runpy,subprocess,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
OLD=HERE.parent/"v28-residual"
load=lambda k,d=HERE:runpy.run_path(str(d/(k+"-Codex.py")))
read=lambda p:json.loads(p.read_bytes())
SRC=load("source",OLD)
snapshot=SRC["snapshot"]
PIN=SRC["PIN"]
PARENT="ff5386cdecb73aa34df0854583a8752974c6e33632a127f7b1e2e980e32bdba0"


def base():
    raw=(FORK/"agent_v28.py").read_bytes()
    record=read(FORK/"agent_v28.json")
    assert len(raw)==record["artifact"]["bytes"]==893601
    assert sha256(raw).hexdigest()==PIN==record["artifact"]["sha256"]
    assert record["gates"]["ok"] and record["version"]==28
    assert raw.decode()==SRC["original"]()
    for path in ("agent.py","dist/agent.py"):
        assert subprocess.check_output(["git","show",record["build_commit"]+":forks/fork_2/"+path],cwd=FORK)==raw
    return raw.decode()


def bridge(text):
    for k in ("scope","price","reply"):
        text=load(k,OLD)["change"](text)
    return load("refine",OLD)["apply"](text,"itv")


def package(text):
    return load("price")["change"](bridge(text))


def describe(text):
    tree=ast.parse(text)
    result={}
    for cls in [tree]+[x for x in tree.body if isinstance(x,ast.ClassDef)]:
        for fn in cls.body:
            if isinstance(fn,ast.FunctionDef):
                result[getattr(cls,"name","module")+"."+fn.name]=(
                    ast.dump(fn.args),sha256(ast.dump(fn).encode()).hexdigest())
    return result,[ast.dump(x) for x in ast.walk(tree) if isinstance(x,ast.JoinedStr)]


def generate(root):
    root.mkdir(exist_ok=False,parents=True)
    src=base()
    assert snapshot(bridge(src))["sha256"]==PARENT
    ops=dict(e=load("edit-refine")["change"],p=package,c=load("coverage")["change"],
             t=load("reserve")["change"],u=bridge)
    def build(seq):
        code=src
        for k in seq:code=ops[k](code)
        return code
    original,prompts=describe(src)
    records={}
    names=["".join(row) for size in range(5) for row in combinations("epct",size)]+["u","eu"]
    names.sort(key=lambda name:"c" in name)
    for seq in names:
        key=seq or "base"
        text=build(seq)
        assert text==build(reversed(seq)),key
        shape,formatted=describe(text)
        assert formatted==prompts and all(v[0]==shape[k][0] for k,v in original.items())
        extra=set(shape)-set(original)
        assert len(extra)==int("e" in seq) and all(k.endswith(".reducing") for k in extra)
        changes=sorted(k for k in shape if original.get(k)!=shape[k])
        assert all(k.split(".")[-1] in ("act","request_scope","note_reply","reducing","read_budget",
                                         "refresh_checkout","proven_basket") for k in changes)
        compile(text,"<trial>","exec")
        pin=snapshot(text)
        records[key]=dict(**pin,methods=changes)
        (root/(key+".py")).write_text(text)
        print(key,pin["bytes"],pin["room"],file=sys.stderr,flush=True)
    assert len({v["sha256"] for v in records.values()})==len(names)
    return dict(control=PIN,source=SRC["COMMIT"],declarations=len(original),formatted_strings=len(prompts),
                reverse_equal=True,trials=records,
                note="Oversized sources are diagnostic only. u is the prior spr plus itv, without the gate shortcut. p includes u.")


if __name__=="__main__":
    print(json.dumps(generate(Path(sys.argv[1])),indent=1))
