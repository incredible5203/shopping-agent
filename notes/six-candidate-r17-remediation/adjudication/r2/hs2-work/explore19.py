import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
for l in open("verdicts-hist-r2-single.jsonl"):
    r = json.loads(l); idx = int(r["node"].split("::")[1])
    if idx != 56: continue
    for e in r["episodes"]:
        a, b, _, _ = H.ep_pair(idx, e["index"])
        if H.has_order(b) and not H.has_order(a) and e["verdict"] == "contract_valid_change":
            print(e["index"], H.outcome(a), "|", H.outcome(b), "|", b.get("terminal_calls"), (b.get("world") or {}).get("orders"), e["reason"][:250])
