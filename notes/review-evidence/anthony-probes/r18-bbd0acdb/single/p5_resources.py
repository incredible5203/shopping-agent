"""P5: resources from REAL recorded usage (run1-run3 calls.jsonl) and a per-episode / per-run estimate.

(a) Per single-family call: model, purpose (initial / typed repair / compile repair), prompt and completion
    tokens and cost exactly as returned in the response usage; finish_reason vs the requested cap.
(b) Per-model price fit from the recorded usage (least squares on cost = a*prompt + b*completion).
(c) Offline end-to-end call mix (S0 v24 / S1 v21, scripted honest contract, p2 control worlds): every
    engine payload is measured in bytes; bytes -> tokens with the ratio observed on the recorded real
    requests; scripted output bytes -> tokens with the recorded real output ratio, times the real/scripted
    verbosity ratio observed on the single.request outputs (upper bound). Shopper-model spend is excluded.
"""
import json, statistics, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
import rlib
import p2_chain as P
L = rlib.L

rows = []
for run in ("run1", "run2", "run3"):
    for line in open(rlib.REPRO / run / "calls.jsonl"):
        r = json.loads(line)
        if r.get("capped"):
            continue
        rows.append((run, r))

# ---------------- (a) single-family table
print("## (a) recorded single-family calls (real usage)")
single = [(run, r) for run, r in rows if r["episode"].startswith(("S0", "S1"))]
for run, r in single:
    u = r["response"].get("usage", {})
    user = json.loads(r["request"]["messages"][-1]["content"])
    purpose = "compile-repair" if "previous_contract" in user and "previous_output" not in user else "typed-repair" if "previous_output" in user else "initial"
    ch = r["response"]["choices"][0]
    content = ch["message"].get("content") or ""
    try:
        parsed = isinstance(json.loads(content), dict)
    except ValueError:
        parsed = False
    r["_purpose"], r["_parsed"] = purpose, parsed
    print(f"{r['episode']:16s} c{r['call']} {r['model'].split('/')[-1]:16s} {purpose:14s} cap={r['request']['max_tokens']:5d} in={u.get('prompt_tokens'):6d} out={u.get('completion_tokens'):5d} finish={ch.get('finish_reason'):6s} json={parsed!s:5s} chars={len(content):5d} cost=${u.get('cost'):.6f} reasoning={(u.get('completion_tokens_details') or {}).get('reasoning_tokens')}")

def agg(sel):
    us = [r["response"]["usage"] for _, r in sel]
    return len(sel), sum(u["prompt_tokens"] for u in us), sum(u["completion_tokens"] for u in us), sum(u["cost"] for u in us)

print("\n## (a2) totals by engine x model x purpose")
keys = sorted({(r["episode"][:2], r["model"].split("/")[-1], r["_purpose"]) for _, r in single})
for k in keys:
    sel = [(run, r) for run, r in single if (r["episode"][:2], r["model"].split("/")[-1], r["_purpose"]) == k]
    n, pi, po, c = agg(sel)
    print(f"{k[0]} {k[1]:16s} {k[2]:14s} n={n:2d} in={pi:6d} out={po:6d} cost=${c:.6f} mean_cost=${c/n:.6f}")
for eng in ("S0", "S1"):
    sel = [(run, r) for run, r in single if r["episode"].startswith(eng)]
    n, pi, po, c = agg(sel)
    eps = len({r["episode"] for _, r in sel})
    lengths = [r for _, r in sel if r["response"]["choices"][0]["finish_reason"] == "length"]
    print(f"{eng}: calls={n} episodes={eps} in={pi} out={po} cost=${c:.4f} per-episode=${c/eps:.4f} finish=length {len(lengths)}/{n} (caps {sorted({r['request']['max_tokens'] for r in lengths})})")
sonnet = [r for _, r in single if "sonnet" in r["model"]]
print("Sonnet calls:", len(sonnet), "length:", sum(r["response"]["choices"][0]["finish_reason"] == "length" for r in sonnet),
      "| of the length ones, content parses as one closed JSON object:", sum(r["_parsed"] for r in sonnet if r["response"]["choices"][0]["finish_reason"] == "length"))
ok_rep = [r for _, r in single if r["_purpose"] != "initial" and r["_parsed"] and r["response"]["choices"][0]["finish_reason"] == "stop"]
print("repairs that returned a closed JSON with finish=stop: out tokens", sorted(r["response"]["usage"]["completion_tokens"] for r in ok_rep),
      "| Sonnet repairs (any finish) out tokens:", sorted(r["response"]["usage"]["completion_tokens"] for r in sonnet))
all_s = [(run, r) for run, r in rows]
def fin(r):
    resp = r.get("response")
    return ((resp.get("choices") or [{}])[0].get("finish_reason") if isinstance(resp, dict) else None)
lens_all = [r for _, r in all_s if fin(r) == "length"]
print("rows without choices:", [(r["episode"], r["call"], r.get("status")) for _, r in all_s if not isinstance(r.get("response"), dict) or "choices" not in r["response"]])
print(f"all six engines: calls={len(all_s)} finish=length={len(lens_all)} ({', '.join(sorted({r['episode'][:2]+':'+r['model'].split('/')[-1]+'@'+str(r['request']['max_tokens']) for r in lens_all}))})")

# ---------------- (b) price fit
print("\n## (b) per-model price fit from recorded usage (all six engines' calls)")
price = {}
for model in sorted({r["model"] for _, r in rows}):
    pts = [(r["response"]["usage"]["prompt_tokens"], r["response"]["usage"]["completion_tokens"], r["response"]["usage"]["cost"]) for _, r in rows if r["model"] == model and isinstance(r.get("response"), dict) and r["response"].get("usage")]
    sxx = sum(a * a for a, b, c in pts); syy = sum(b * b for a, b, c in pts); sxy = sum(a * b for a, b, c in pts)
    sxc = sum(a * c for a, b, c in pts); syc = sum(b * c for a, b, c in pts)
    det = sxx * syy - sxy * sxy
    a = (sxc * syy - syc * sxy) / det; b = (sxx * syc - sxy * sxc) / det
    resid = max(abs(a * x + b * y - c) for x, y, c in pts)
    price[model] = (a, b)
    print(f"{model:30s} n={len(pts):3d} input=${a*1e6:.3f}/M output=${b*1e6:.3f}/M max_residual=${resid:.6f}")

# ---------------- calibration ratios
req_bytes = [(len(json.dumps(r["request"]["messages"]).encode()), r["response"]["usage"]["prompt_tokens"]) for _, r in single]
in_ratio = statistics.median(b / t for b, t in req_bytes)
out_pairs = [(len(r["response"]["choices"][0]["message"]["content"].encode()), r["response"]["usage"]["completion_tokens"]) for _, r in single
             if r["_parsed"] and r["response"]["choices"][0]["finish_reason"] == "stop" and "haiku" in r["model"]]
out_ratio = statistics.median(b / t for b, t in out_pairs)
print(f"\ncalibration: request bytes/prompt token = {in_ratio:.2f}; Haiku output bytes/completion token = {out_ratio:.2f}")

# ---------------- (c) offline call mix and estimate
print("\n## (c) offline end-to-end call mix (scripted honest contract) and estimated real cost per episode")
H = "anthropic/claude-haiku-5.5"; S = "anthropic/claude-sonnet-5"
est = {}
for version in ("S0-v24", "S1-v21"):
    slot = version[:2]
    real_req_out = [r["response"]["usage"]["completion_tokens"] for _, r in single if r["episode"].startswith(slot) and r["_purpose"] == "initial" and "haiku" in r["model"]]
    for task in rlib.GOALS:
        world = L.LiveWorld(task, search="complete")
        P.QUERY.clear()
        outs = []
        base = P.scripted_for(world)

        def resp(payload, proxy, base=base):
            o = base(payload, proxy); outs.append((rlib.task_of(payload), len(json.dumps(o).encode()))); return o
        r = rlib.run(version, task, rows=[], scripted=resp, world=world, script_requests=True, trace=False)
        mix = {}
        cost_lo = cost_hi = 0.0
        scripted_req_out = next((b for t, b in outs if t == "single.request"), 1)
        verbosity = statistics.median(real_req_out) * out_ratio / scripted_req_out if real_req_out else 1.0
        for payload, (task_name, ob) in zip(r.proxy.requests, outs):
            model = payload["model"]
            ptok = len(json.dumps(payload["messages"]).encode()) / in_ratio
            otok = ob / out_ratio
            a, b = price[model]
            mix[task_name] = mix.get(task_name, 0) + 1
            if task_name == "single.request":       # use the measured real initial-call usage
                reqs = [rr for _, rr in single if rr["episode"] == f"{slot}:{task}" and rr["_purpose"] == "initial" and rr["model"] == model]
                if reqs:
                    u = reqs[0]["response"]["usage"]; cost_lo += u["cost"]; cost_hi += u["cost"]; continue
            cost_lo += a * ptok + b * otok
            cost_hi += a * ptok + b * otok * max(1.0, verbosity)
        est[(version, task)] = (len(r.proxy.requests), cost_lo, cost_hi)
        print(f"{version} {rlib.GOAL_NAME[task]:8s} verdict={r.verdict.category:8s} calls={len(r.proxy.requests):2d} mix={json.dumps(mix)} "
              f"est_cost=${cost_lo:.4f}..${cost_hi:.4f} (verbosity x{verbosity:.1f} on non-request outputs for the upper bound)")

print("\n## (d) per 30-episode run (miner key only; shopper model excluded)")
for version in ("S0-v24", "S1-v21"):
    vals = [est[(version, t)] for t in rlib.GOALS]
    lo = statistics.mean(v[1] for v in vals); hi = statistics.mean(v[2] for v in vals)
    sonnet_add = statistics.mean(r["response"]["usage"]["cost"] for r in sonnet)
    print(f"{version}: mean/episode ${lo:.4f}..${hi:.4f}; x30 = ${30*lo:.3f}..${30*hi:.3f}; "
          f"+ up to 2 Sonnet specialist calls/episode at the measured mean ${sonnet_add:.4f} each -> x30 worst ${30*(hi+2*sonnet_add):.3f} vs cap $2.00")
    fails = [c for (run, r) in single if r["episode"].startswith(version[:2]) for c in [r["response"]["usage"]["cost"]]]
    eps = len({r["episode"] for _, r in single if r["episode"].startswith(version[:2])})
    print(f"   measured failing first stage: ${sum(fails)/eps:.4f}/episode -> x30 = ${30*sum(fails)/eps:.3f}")
