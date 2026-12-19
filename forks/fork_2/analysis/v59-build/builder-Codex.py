"""Cache pure structural comparisons by content within this study and run the stock builder."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
import io,json,runpy,sys,tempfile,gzip,time
from functools import lru_cache
B=runpy.run_path("forks/fork_1/build_fork.py")
features=B["features"]
F=Path("forks/fork_2")
digest=lambda p:sha256(p.read_bytes()).hexdigest()


def extract(job):
    path,folder=job
    h=digest(path)
    name=folder/(h+".json.gz")
    if not name.exists():
        a,b,c=features(path)
        assert h==digest(path)
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as out:
            out.write(gzip.compress(json.dumps([sorted(a),b,sorted(c)]).encode(),compresslevel=1))
        Path(out.name).replace(name)
    return h


def prepare(folder):
    folder.mkdir(parents=True,exist_ok=True)
    spec=B["LINES"]["fork_2"]
    files=[Path(spec["control"]),Path(spec["ancestor"])]
    files.extend(Path(e["artifact"]) for e in json.loads(B["SIX"].read_bytes())["candidates"])
    for other in B["LINES"]:
        if other=="fork_2":continue
        parent=Path("forks")/other
        files.extend(parent.glob("agent_v*.py"))
        if (parent/"dist/agent.py").exists():files.append(parent/"dist/agent.py")
    unique={digest(p):p for p in files}
    with ProcessPoolExecutor(4) as pool:
        for i,h in enumerate(pool.map(extract,[(p,folder) for p in unique.values()]),1):
            if i%10==0 or i==len(unique):print("Indexed",i,"of",len(unique),file=sys.stderr,flush=True)


@lru_cache(None)
def decode(item):
    a,b,c=json.loads(gzip.decompress(item.read_bytes()))
    return set(map(tuple,a)),b,set(map(tuple,c))


def check(folder,path,installed):
    assert len(path.read_bytes())<900000 and path.read_text(encoding="utf-8").encode()==path.read_bytes()
    sig=digest(path)
    def lookup(p):
        key=digest(p)
        item=folder/(key+".json.gz")
        if not item.is_file() or key==sig:return features(p)
        return decode(item)
    entry=B["main"]
    entry.__globals__["features"]=lookup
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
        dest=F/"dist/agent.py" if installed else Path(temp).resolve()/"agent.py"
        if installed:assert path.resolve()==(F/"agent.py").resolve()
        def select(line):
            B["use_line"](line)
            if not installed:entry.__globals__.update(SOURCE=path.resolve(),DIST=dest)
        entry.__globals__["use_line"]=select
        sys.argv=["build_fork.py","--line","fork_2"]
        with redirect_stdout(io.StringIO()) as buff:entry()
        report=json.loads(buff.getvalue())
        assert digest(dest)==digest(path)==sig==report["artifact_sha256"] and report["ok"]
        if not installed:report["artifact"]="scratch/"+path.name
        print(json.dumps(report,indent=2))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    cache=Path(sys.argv[1])
    if "--prepare" in sys.argv:prepare(cache)
    elif "--pair" in sys.argv:
        work=cache.parent
        for report in ("development","checked-freeze"):
            if report=="checked-freeze":
                while not (work/"verified-implementation").is_file():time.sleep(2)
            assert digest(F/"agent.py")=="18c26f49e829db492aae60e662458411b8fe289c0757f81e6eb03590558ea66a"
            with (work/(report+".json")).open("w") as out,redirect_stdout(out):check(cache,F/"agent.py",True)
            print("Verified",report,flush=True)
    else:check(cache,Path(sys.argv[2]),"--installed" in sys.argv)
