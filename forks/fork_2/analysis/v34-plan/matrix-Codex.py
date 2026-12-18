"""Use the v29 comparison without assigning the reserved v28 fixture name to v33."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json, runpy, sys

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE.parent/"v29-plan/matrix-Codex.py"))
READ = lambda p: json.loads(p.read_bytes())


def execute(job):
    path, paid, pin = job
    assert path.stem != "base" and sha256(path.read_bytes()).hexdigest() == pin["sha256"]
    return M["evaluate"](job)


def main(root, paid, manifest, workers):
    info = READ(manifest)
    prior = READ(HERE.parent/"v33-plan/matrix-final-Codex.json")["arms"]["reop"]
    pins = info["trials"] if "trials" in info else info["sources"]
    assert pins["base"]["sha256"] == prior["sha256"]
    jobs = []
    for key,pin in pins.items():
        path = root/(key+".py")
        if key == "base":
            assert (root/"v33.py").read_bytes() == path.read_bytes()
            path = root/"v33.py"
        jobs.append((path,paid,dict(bytes=pin["bytes"],sha256=pin["sha256"],room=899999-pin["bytes"])))
    arms = {}
    with ProcessPoolExecutor(workers) as pool:
        for name,rows in pool.map(execute,jobs):
            if name == "v33":
                name, base = "base", rows
            assert rows.keys() == base.keys()
            groups = {k:M["compare"](v,base[k]) for k,v in rows.items()}
            if name == "base": assert groups == prior["groups"]
            flags = {f:sum(len(r[f]) for r in groups.values()) for f in
                     ("gains","losses","changed_success","increases","changed_contacts")}
            changes = {k:v for k,v in groups.items() if v != prior["groups"][k]}
            arms[name] = dict(sha256=pins[name]["sha256"], flags=flags,
                              passed=sum(v["after"] for v in groups.values()), changes=changes)
            print(name,flags,file=sys.stderr,flush=True)
    return dict(control=prior["sha256"], groups=prior["groups"], arms=arms)


if __name__ == "__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:4]),int(sys.argv[4])),indent=1))
