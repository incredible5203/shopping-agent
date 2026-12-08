import os, subprocess, sys, json, concurrent.futures as cf
K = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes"
S = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb"
OUT = S + "/rerun"
HELPERS = {"harness.py","base.py","common.py","worlds.py","model.py","tf6_contract.py","common7.py","h7.py","lib.py","a7lib.py","exp_crash_lib.py","h0.py","h1.py","hx1.py","rc.py","lib13.py","r14lib.py","lib15.py","ah.py"}
SPECIAL = {"t_tf6_red2.py": [["x0"],["x1"]], "p2_basket_total.py": [["--old"]], "p6b_noapproval.py": [["--old"]],
           "p7_preposed_fresh.py": [["--old"]], "t0_price.py": [["new","v16"]], "q1_preposed_fresh.py": [["--old"]],
           "t_trig.py": [["x0:new"],["x0:v16"],["x1:new"],["x1:v14"]],
           "p_trig.py": [["x0:v18"],["x1:v16"]], "p_conflict.py": [["x0:v18"],["x1:v16"]], "s0_sweeps.py": [["v18"]], "s1_sweeps.py": [["v16"]], "p0_events_search.py": [["v18"]], "p_bool.py": [["X0","new"],["X1","new"]], "p_appr.py": [["X0","new"],["X1","new"]], "p_money.py": [["new"]], "p_refuse.py": [["new"]], "p_another.py": [["x0:v18"],["x1:v16"]], "p_trig2.py": [["x0:v18"],["x1:v16"]]}
jobs = []
def add(tag, d, f):
    if not f.endswith(".py") or f in HELPERS or f.startswith(("old_","prev_","dbg")): return
    for args in SPECIAL.get(f, [[]]): jobs.append((tag, d, f, args))
r11 = K + "/r11-7a65782"
for slot in ["S0","S1","M0","M1","X0","X1"]:
    for f in sorted(os.listdir(f"{r11}/{slot}")): add("r11/"+slot, f"{r11}/{slot}", f)
for rnd, subs in [("r12-4ff492d", ["review-single/probes","review-multi/own","review-multi/fork_a","review-multi/fork_b","review-mixed/x1new","review-mixed/both","review-mixed/x0probes","review-mixed/x1probes"]),
                  ("r13-11fa34d", ["review-single/probes","review-multi","review-mixed/probes"]),
                  ("r14-5963aa9", ["review-multi","review-mixed"]),
                  ("r15-62b7640", ["review-multi/own","review-multi/money","review-multi/tf6","review-mixed"])]:
    for sub in subs:
        d = f"{K}/{rnd}/{sub}"
        for f in sorted(os.listdir(d)): add(rnd[:3]+"/"+sub, d, f)
d = K + "/r15-62b7640/rerun/r14single_patched"
for f in sorted(os.listdir(d)): add("r14/review-single(patched)", d, f)
d = K + "/r16-497a90f0/rerun/r15single_patched/probes"
for f in sorted(os.listdir(d)): add("r15/review-single(patched)", d, f)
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
    open(os.path.join(o, stem+".new.out"), "w").write(out); open(os.path.join(o, stem+".new.err"), "w").write(err)
    return tag, stem, code
with cf.ThreadPoolExecutor(12) as ex: res = list(ex.map(run, jobs))
json.dump(res, open(os.path.join(OUT, "codes.json"), "w"), indent=1)
bad = [r for r in res if r[2] != 0]
print(len(res), "runs;", len(bad), "nonzero:", bad[:30])
