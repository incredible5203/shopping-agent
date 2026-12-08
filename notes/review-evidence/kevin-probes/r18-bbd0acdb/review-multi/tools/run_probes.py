import os, subprocess, sys, json, concurrent.futures as cf, time
K = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes"
S = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi"
env = dict(os.environ, PYTHONPATH="/tmp/oro-private-test-deps", PYTHONDONTWRITEBYTECODE="1")
jobs = []
g16 = K + "/r16-497a90f0/review-multi"
for f, args, stem in [("live/p1_dining.py", [], "p1_dining"), ("live/p2_nopref.py", [], "p2_nopref"), ("live/p4_followups.py", [], "p4"),
                      ("live/p3_sweep30.py", ["best", "M0cur", "M1cur"], "p3_best"), ("live/p3_sweep30.py", ["trolley", "M0cur", "M1cur"], "p3_trolley"),
                      ("live/p3_sweep30.py", ["plain", "M0cur", "M1cur"], "p3_plain"), ("live/p3_sweep30.py", ["false", "M0cur", "M1cur"], "p3_false"),
                      ("gates/g1_conditionals.py", [], "g1"), ("gates/g2_objectives.py", [], "g2"), ("gates/g3_preposed_desc.py", [], "g3"), ("gates/g5_explain_money.py", [], "g5")]:
    jobs.append(("rerun16", os.path.join(g16, os.path.dirname(f)), os.path.basename(f), args, stem))
g17 = K + "/r17-e8bb2e5b/review-multi/gates"
for f in sorted(os.listdir(g17)):
    if f.startswith("g_") and f.endswith(".py") and f not in ("g_compat_check.py", "g_n1acts.py"):
        jobs.append(("rerun17", g17, f, [], f[:-3]))
t17 = K + "/r17-e8bb2e5b/review-multi/team"
for r in ["a_unit_complete_direct", "a_unit_plain_direct", "b_nounit_complete_direct", "c_trolley_wesley_complete", "c_trolley_kevin_complete", "c_trolley_wesley_plain", "f_false_complete_direct"]:
    jobs.append(("rerun17/team", t17, "teamlive.py", [r, "M0cur", "M1cur"], r))
jobs.append(("rerun17/team", t17, "declines.py", [], "declines"))
def run(job):
    tag, d, f, args, stem = job
    o = os.path.join(S, tag); os.makedirs(o, exist_ok=True)
    t = time.time()
    try:
        p = subprocess.run([sys.executable, f, *args], cwd=d, env=env, capture_output=True, text=True, timeout=3000)
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        code, out, err = "timeout", (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), ""
    open(os.path.join(o, stem + ".out"), "w").write(out); open(os.path.join(o, stem + ".err"), "w").write(err[-20000:])
    return tag, stem, code, round(time.time() - t)
with cf.ThreadPoolExecutor(14) as ex: res = list(ex.map(run, jobs))
json.dump(res, open(os.path.join(S, "probe_codes.json"), "w"), indent=1)
print(res)
