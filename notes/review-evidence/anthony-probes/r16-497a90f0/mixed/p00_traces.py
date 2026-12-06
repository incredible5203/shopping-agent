"""Compact dump of the 60 released mind traces: per task, per run, steps and calls."""
import json, glob, collections, os
RAW = "/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/mind"
probs = json.load(open(f"{RAW}/problems.json"))["response"]
goals = {t["task_id"]: t["goal_text"] for t in probs["qualifying_tasks"]}
# episode -> run map
ep2run = {}
for p in probs.get("problems", []) or []:
    pass
print("problems keys sample:", json.dumps(probs["problems"][0])[:400] if probs.get("problems") else None)
print("generated_results sample:", json.dumps(probs["generated_results"][0])[:600] if probs.get("generated_results") else None)
rows = collections.defaultdict(list)
replies = []
for fn in sorted(glob.glob(f"{RAW}/feedback/*.json")):
    r = json.load(open(fn))["response"]
    calls = []
    for st in r["interaction"]:
        for c in st["calls"]:
            a = c["args"]; o = c["observation"]
            if c["tool_name"] == "find_goods":
                calls.append(f"S({a.get('free_search_for')!r}{',tok' if a.get('token_token') else ''})->{o.get('count_count')}")
            elif c["tool_name"] == "detail_product":
                calls.append(f"D({a.get('chosen_item_id')},p={o.get('price')},st={o.get('stock_ok')})")
            elif c["tool_name"] == "contact_customer":
                calls.append(f"M({a.get('note_text')!r} => {o.get('value')!r})")
                replies.append((r["task_id"], a.get("note_text"), o.get("value")))
            else:
                calls.append(f"{c['tool_name']}({a})->{json.dumps(o)[:120]}")
    rows[r["task_id"]].append((r["episode_result_id"][:8], r["step_count"], r["termination_code"], r["end_reason"], calls))
zero_by_task = collections.Counter()
for tid in sorted(rows):
    eps = rows[tid]
    z = sum(1 for e in eps if e[1] == 0)
    zero_by_task[z] += 1
    print(f"\n### {tid} zero_eps={z}/2 :: {goals[tid][:160]!r}")
    for e in eps:
        print(f"  ep {e[0]} steps={e[1]} term={e[2]} end={e[3]}")
        for c in e[4]:
            print("     ", c[:260])
print("\nTasks by number of zero-step episodes (0/1/2):", dict(zero_by_task))
print("\nAll shopper replies:")
for t, q, a in replies:
    print(f"  {t}: Q={q[:120]!r}\n        A={a!r}")

# ---- verification of the headline live facts
c = collections.Counter(); zero = 0; ends = collections.Counter(); terms = collections.Counter(); maxsteps = 0
for fn in sorted(glob.glob(f"{RAW}/feedback/*.json")):
    r = json.load(open(fn))["response"]
    zero += r['step_count'] == 0; ends[r['end_reason']] += 1; terms[r['termination_code']] += 1; maxsteps = max(maxsteps, r['step_count'])
    for st in r['interaction']:
        for cl in st['calls']:
            c[cl['tool_name']] += 1
print('\n## VERIFY: episodes=%d zero-step=%d max steps=%d calls=%s total=%d ends=%s terms=%s' % (sum(ends.values()), zero, maxsteps, dict(c), sum(c.values()), dict(ends), dict(terms)))
for r in json.load(open(RAW + '/runs.json'))['response']:
    md = r['sandbox_metadata']
    print('run', r['eval_run_id'][-12:], 'cost', md.get('inference_cost_usd'), 'key_exhausted', md.get('_miner_inference_key_exhausted'), 'exit', md.get('exit_code'), 'duration', md.get('duration_seconds'), 'inference_total', r['inference_total'], 'failures', r['inference_failure_count'])
