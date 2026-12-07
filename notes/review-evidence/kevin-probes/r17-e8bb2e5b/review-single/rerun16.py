"""Rerun Kevin r16 single probes on e8bb2e5b; outputs go to scratch only."""
import os, subprocess, sys, json, concurrent.futures as cf
S = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single"
OUT = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/r16rerun"
jobs = []
for f, args in [("r16_gates.py", ["mu"]), ("r16_gates.py", ["quote"]), ("r16_gates.py", ["buy"]), ("r16_gates.py", ["consent"]), ("r16_gates.py", ["desc"]),
                ("r16_gates2.py", []), ("r16_quote_control.py", []), ("r16_quote_transient.py", []), ("r16_facts_title.py", []),
                ("live_shape.py", []), ("live_gate.py", []), ("live_gate_decl.py", []), ("live_compile.py", []), ("live_decline.py", []), ("live_indiff.py", [])]:
    jobs.append(("probes", S + "/probes", f, args))
for f in sorted(os.listdir(S + "/anthony_patched")):
    if f.endswith(".py") and f != "alib.py":
        jobs.append(("anthony", S + "/anthony_patched", f, []))
env = dict(os.environ, PYTHONPATH="/tmp/oro-private-test-deps", PYTHONDONTWRITEBYTECODE="1")
def run(job):
    tag, d, f, args = job
    o = os.path.join(OUT, tag); os.makedirs(o, exist_ok=True)
    stem = f[:-3] + ("_" + "_".join(args) if args else "")
    try:
        p = subprocess.run([sys.executable, f, *args], cwd=d, env=env, capture_output=True, text=True, timeout=3000)
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        code, out, err = "timeout", "", ""
    open(os.path.join(o, stem + ".out"), "w").write(out); open(os.path.join(o, stem + ".err"), "w").write(err)
    return tag, stem, code
with cf.ThreadPoolExecutor(8) as ex: res = list(ex.map(run, jobs))
json.dump(res, open(os.path.join(OUT, "codes.json"), "w"), indent=1)
print(res)
