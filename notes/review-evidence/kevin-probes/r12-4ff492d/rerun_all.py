import os, subprocess, sys, json, concurrent.futures as cf
D = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782"
OUT = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/rerun"
HELPERS = {"harness.py","base.py","common.py","worlds.py","model.py","tf6_contract.py"}
os.makedirs(OUT, exist_ok=True)
jobs = []
for slot in ["S0","S1","M0","M1","X0","X1"]:
    for f in sorted(os.listdir(os.path.join(D, slot))):
        if f.endswith(".py") and f not in HELPERS:
            jobs.append((slot, f))
env = dict(os.environ, PYTHONPATH="/tmp/oro-private-test-deps")
def run(job):
    slot, f = job
    os.makedirs(os.path.join(OUT, slot), exist_ok=True)
    try:
        p = subprocess.run([sys.executable, os.path.join(D, slot, f)], cwd=OUT, env=env,
                           capture_output=True, text=True, timeout=900)
        code = p.returncode; out, err = p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        code = "timeout"; out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""); err = ""
    open(os.path.join(OUT, slot, f[:-3] + ".new.out"), "w").write(out)
    open(os.path.join(OUT, slot, f[:-3] + ".new.err"), "w").write(err)
    return slot, f, code
with cf.ThreadPoolExecutor(12) as ex:
    res = list(ex.map(run, jobs))
json.dump(res, open(os.path.join(OUT, "codes.json"), "w"), indent=1)
bad = [r for r in res if r[2] != 0]
print(len(res), "scripts;", len(bad), "nonzero:", bad)
