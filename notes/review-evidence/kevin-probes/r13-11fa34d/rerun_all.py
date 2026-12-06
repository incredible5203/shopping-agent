import os, subprocess, sys, json, concurrent.futures as cf
K = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes"
OUT = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/rerun"
HELPERS = {"harness.py","base.py","common.py","worlds.py","model.py","tf6_contract.py","common7.py","h7.py"}
jobs = []
r11 = os.path.join(K, "r11-7a65782")
for slot in ["S0","S1","M0","M1","X0","X1"]:
    for f in sorted(os.listdir(os.path.join(r11, slot))):
        if f.endswith(".py") and f not in HELPERS: jobs.append(("r11/"+slot, os.path.join(r11, slot), f))
r12 = os.path.join(K, "r12-4ff492d")
for sub in ["review-single/probes","review-multi/own","review-multi/fork_a","review-multi/fork_b","review-mixed/x1new","review-mixed/both","review-mixed/x0probes","review-mixed/x1probes"]:
    d = os.path.join(r12, sub)
    for f in sorted(os.listdir(d)):
        if f.endswith(".py") and f not in HELPERS and not f.startswith("old_"):
            jobs.append(("r12/"+sub, d, f))
env = dict(os.environ, PYTHONPATH="/tmp/oro-private-test-deps")
def run(job):
    tag, d, f = job
    o = os.path.join(OUT, tag); os.makedirs(o, exist_ok=True)
    try:
        p = subprocess.run([sys.executable, f], cwd=d, env=env, capture_output=True, text=True, timeout=900)
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        code, out, err = "timeout", "", ""
    open(os.path.join(o, f[:-3]+".new.out"), "w").write(out)
    open(os.path.join(o, f[:-3]+".new.err"), "w").write(err)
    return tag, f, code
with cf.ThreadPoolExecutor(12) as ex: res = list(ex.map(run, jobs))
json.dump(res, open(os.path.join(OUT, "codes.json"), "w"), indent=1)
bad = [r for r in res if r[2] != 0]
print(len(res), "scripts;", len(bad), "nonzero:", bad)
