"""Run the canonical builder with its independent per-file feature computations scheduled in parallel.

From private/oro. Only this process holds the cache. Stale or new inputs always go to the
original function. The builder still enumerates all peers and performs every comparison.
"""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json, runpy, sys, time

builder=runpy.run_path("forks/fork_1/build_fork.py")
features=builder["features"]
F=Path("forks/fork_2")
PIN="6b740174b35e234b89927021e1f383bae91fbc212053003d7befc6ecb4a0e163"


def digest(path):
    return sha256(path.read_bytes()).digest()


def extract(path):
    h=digest(path)
    result=features(path)
    assert h==digest(path),path
    return h,result


def main(work):
    assert digest(F/"agent.py").hex()==PIN
    assert (F/"dist/agent.py").read_bytes()==(F/"agent.py").read_bytes()
    line=builder["LINES"]["fork_2"]
    files=[F/"agent.py",Path(line["control"]),Path(line["ancestor"])]
    files.extend(Path(e["artifact"]) for e in json.loads(builder["SIX"].read_bytes())["candidates"])
    for other in builder["LINES"]:
        if other=="fork_2":continue
        folder=Path("forks")/other
        files.extend(folder.glob("agent_v*.py"))
        if (folder/"dist/agent.py").exists():files.append(folder/"dist/agent.py")
    unique={digest(p):p for p in files}
    cache={}
    with ProcessPoolExecutor(3) as pool:
        for i,(h,result) in enumerate(pool.map(extract,unique.values()),1):
            cache[h]=result
            print("Extracted",i,"of",len(unique),file=sys.stderr,flush=True)
    ready=work/"features-ready"
    ready.write_text(str(len(cache)))
    while not (work/"verified-implementation").is_file():time.sleep(3)
    assert digest(F/"agent.py").hex()==PIN
    def current(path):
        h=digest(path)
        if h not in cache:return features(path)
        return cache[h]
    # The only scheduling change is the location of each independent, pure features call.
    builder["main"].__globals__["features"]=current
    sys.argv=["build_fork.py","--line","fork_2","--json",str(work/"checked-freeze.json")]
    builder["main"]()


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main(Path(sys.argv[1]))
