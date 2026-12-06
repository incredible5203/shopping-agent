import os, subprocess, sys, json, concurrent.futures as cf
K = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes"
OUT = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun"
HELPERS = {"harness.py","base.py","common.py","worlds.py","model.py","tf6_contract.py","common7.py","h7.py","lib.py","a7lib.py","exp_crash_lib.py","h0.py","h1.py","hx1.py","rc.py"}
SPECIAL = {"t_tf6_red2.py": [["x0"],["x1"]], "p2_basket_total.py": [["--old"]], "p6b_noapproval.py": [["--old"]],
           "p7_preposed_fresh.py": [["--old"]], "t0_price.py": [["new","v16"]],
           "t_trig.py": [["x0:new"],["x0:v16"],["x1:new"],["x1:v14"]]}
jobs = []
r11 = os.path.join(K, "r11-7a65782")
for slot in ["S0","S1","M0","M1","X0","X1"]:
    for f in sorted(os.listdir(os.path.join(r11, slot))):
        if f.endswith(".py") and f not in HELPERS: jobs.append(("r11/"+slot, os.path.join(r11, slot), f, []))
for rnd, subs in [("r12-4ff492d", ["review-single/probes","review-multi/own","review-multi/fork_a","review-multi/fork_b","review-mixed/x1new","review-mixed/both","review-mixed/x0probes","review-mixed/x1probes"]),
                  ("r13-11fa34d", ["review-single/probes","review-multi","review-mixed/probes"]),
                  ("r14-5963aa9", ["review-single/probes","review-multi","review-mixed"])]:
    for sub in subs:
        d = os.path.join(K, rnd, sub)
        for f in sorted(os.listdir(d)):
            if not f.endswith(".py") or f in HELPERS or f.startswith(("old_","prev_")): continue
            for args in SPECIAL.get(f, [[]]):
                jobs.append((rnd[:3]+"/"+sub, d, f, args))
env = dict(os.environ, PYTHONPATH="/tmp/oro-private-test-deps", PYTHONDONTWRITEBYTECODE="1")
def run(job):
    tag, d, f, args = job
    o = os.path.join(OUT, tag); os.makedirs(o, exist_ok=True)
    stem = f[:-3] + ("_" + "_".join(a.strip("-").replace(":","-") for a in args) if args else "")
    try:
        p = subprocess.run([sys.executable, f, *args], cwd=d, env=env, capture_output=True, text=True, timeout=1500)
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        code, out, err = "timeout", "", ""
    open(os.path.join(o, stem+".new.out"), "w").write(out)
    open(os.path.join(o, stem+".new.err"), "w").write(err)
    return tag, stem, code
with cf.ThreadPoolExecutor(12) as ex: res = list(ex.map(run, jobs))
json.dump(res, open(os.path.join(OUT, "codes.json"), "w"), indent=1)
bad = [r for r in res if r[2] != 0]
print(len(res), "runs;", len(bad), "nonzero:", bad[:20])
