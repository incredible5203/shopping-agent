"""Compact dump of one agent's run on a task: python3 -I dump.py AGENT TASK VALPREFIX [from_step] [to_step]"""
import pickle, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/scripts')
from trace import *
ACC, PASSED = pickle.load(open(BASE + 'acc_mine.pkl', 'rb'))
agent, task, val = sys.argv[1], sys.argv[2], sys.argv[3]
lo = int(sys.argv[4]) if len(sys.argv) > 4 else 0
hi = int(sys.argv[5]) if len(sys.argv) > 5 else 10**9
for e in eps:
    if e['agent'] != agent or e['task'] != task or not e['val'].startswith(val): continue
    b = e['body']; acc = ACC.get(task, set())
    calls = calls_of(b); rows = track(calls)
    print(agent, task, e['val'][:8], 'passed', b['passed'], b['termination_code'], 'steps', b['step_count'], 'fail', b['failure_category'], 'acc', sorted(acc))
    for c, r in zip(calls, rows):
        if not (lo <= c['step'] <= hi): continue
        o, notes = unwrap(c['obs'])
        a = json.dumps(c['args'])
        if r['role'] in ('search',):
            hits = []
            if isinstance(o, dict):
                for k in ('page_hits', 'entries', 'search_rows'):
                    for h in (o.get(k) or [])[:40]:
                        hid = h.get('id') or h.get('key') if isinstance(h, dict) else (h.split('|')[0].replace('id:', '').strip() if isinstance(h, str) else '')
                        hits.append(hid + ('*' if hid in acc else ''))
            s = f"hits={len(hits)} acc_hits={[h for h in hits if h.endswith('*')]}"
        elif r['role'] == 'cart':
            s = f"cart {list(r['before'])} -> {r['after']}  acc_after={[l for l in (r['after'] or {}) if l in acc]}"
        elif r['role'] == 'open':
            s = json.dumps(o)[:260]
        elif r['role'] == 'ask':
            s = 'REPLY: ' + json.dumps(o)[:300]
        else:
            s = json.dumps(o)[:300]
        print(f"  {c['step']:>3} {c['name']:<15} {a[:160]:<60} | {r['status']} | {s}" + (f" | NOTES {notes}" if notes else ''))
