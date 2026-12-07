import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
t = json.load(open("/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2/todo-hist-single.json"))
KEY = {r["key"]: r for r in H.C["records"]}
for k in t:
    r = KEY[k]; idx = r["index"]
    if r["category"] == "changed":
        continue
    d = H.console_diff(idx)
    minus = [H.norm(l[1:]) for l in d["stdout"] + d["stderr"] if l.startswith("-")]
    plus = [H.norm(l[1:]) for l in d["stdout"] + d["stderr"] if l.startswith("+")]
    rem_m = collections.Counter(minus) - collections.Counter(plus)
    rem_p = collections.Counter(plus) - collections.Counter(minus)
    print(idx, r["category"], len(minus), len(plus), "residual", len(rem_m), len(rem_p))
    for l in list(rem_m)[:3]: print("   -", l[:250])
    for l in list(rem_p)[:3]: print("   +", l[:250])
