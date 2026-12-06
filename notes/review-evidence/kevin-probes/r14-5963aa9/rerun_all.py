import os, subprocess, sys, json, concurrent.futures as cf
K = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes"
OUT = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r14-5963aa9/rerun"
HELPERS = {"harness.py","base.py","common.py","worlds.py","model.py","tf6_contract.py","common7.py","h7.py","lib.py","a7lib.py","exp_crash_lib.py"}
jobs = []
r11 = os.path.join(K, "r11-7a65782")
for slot in ["S0","S1","M0","M1","X0","X1"]:
    for f in sorted(os.listdir(os.path.join(r11, slot))):
        if f.endswith(".py") and f not in HELPERS: jobs.append(("r11/"+slot, os.path.join(r11, slot), f, []))
for rnd, subs in [("r12-4ff492d", ["review-single/probes","review-multi/own","review-multi/fork_a","review-multi/fork_b","review-mixed/x1new","review-mixed/both","review-mixed/x0probes","review-mixed/x1probes"]),
                  ("r13-11fa34d", ["review-single/probes","review-multi","review-mixed/probes"])]:
    for sub in subs:
        d = os.path.join(K, rnd, sub)
        for f in sorted(os.listdir(d)):
            if not f.endswith(".py") or f in HELPERS or f.startswith(("old_","prev_")): continue
            if f == "t_tf6_red2.py":
                jobs.append((rnd[:3]+"/"+sub, d, f, ["x0"])); jobs.append((rnd[:3]+"/"+sub, d, f, ["x1"])); continue
            jobs.append((rnd[:3]+"/"+sub, d, f, []))
env = dict(os.environ, PYTHONPATH="/tmp/oro-private-test-deps")
def run(job):
    tag, d, f, args = job
    o = os.path.join(OUT, tag); os.makedirs(o, exist_ok=True)
    stem = f[:-3] + ("_" + args[0] if args else "")
    try:
        p = subprocess.run([sys.executable, f, *args], cwd=d, env=env, capture_output=True, text=True, timeout=1200)
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        code, out, err = "timeout", "", ""
    open(os.path.join(o, stem+".new.out"), "w").write(out)
    open(os.path.join(o, stem+".new.err"), "w").write(err)
    return tag, stem, code
with cf.ThreadPoolExecutor(12) as ex: res = list(ex.map(run, jobs))
json.dump(res, open(os.path.join(OUT, "codes.json"), "w"), indent=1)
bad = [r for r in res if r[2] != 0]
print(len(res), "scripts;", len(bad), "nonzero:", bad[:20])
