"""Public qualifying record of one agent version: status, problems, and the feedback of each failed episode.

usage: python3 -I -B fetch_qualifying.py AGENT_VERSION_ID OUT_DIR   (public API only; feedback is served gzipped)
"""
import gzip
import json
import sys
import time
import urllib.request
from pathlib import Path

vid, out = sys.argv[1], Path(sys.argv[2])
base = 'https://api.oroagents.com/v1/public'


def get(path):
    req = urllib.request.Request(base + path, headers={'User-Agent': 'replica-research/1', 'Accept-Encoding': 'gzip'})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        if r.headers.get('Content-Encoding') == 'gzip':
            raw = gzip.decompress(raw)
        b = json.loads(raw.decode())
    return b.get('body', b) if isinstance(b, dict) else b


stamp = time.strftime('%Y-%m-%dT%H%MZ', time.gmtime())
out.mkdir(parents=True, exist_ok=True)
status = get(f'/agent-versions/{vid}/status')
(out / f'status-{stamp}.json').write_text(json.dumps(status, indent=1))
probs = get(f'/agent-versions/{vid}/problems?phase=QUALIFYING')
(out / f'qualifying-problems-{stamp}.json').write_text(json.dumps(probs, indent=1))
print('status', {k: status.get(k) for k in ('state', 'success_count', 'final_score', 'is_active_qualifier', 'release_state')})
fail = []
tot = passed = 0
for g in probs.get('generated_results', []):
    ident = g['identity']
    items = g['items']['items']
    print('run', ident['eval_run_id'], ident['status'], ident.get('score'), 'validator', ident['validator_hotkey'][:8], 'items', len(items))
    for it in items:
        tot += 1
        if it.get('verdict_status') == 'passed':
            passed += 1
        else:
            fail.append(it)
print('passed', passed, 'of', tot)
fe = out / 'failed-episodes'
fe.mkdir(exist_ok=True)
lines = []
for it in fail:
    eid = it['episode_result_id']
    fb = get(f'/episode-results/{eid}/feedback')
    (fe / f"{it['item_id']}-{eid}.json").write_text(json.dumps(fb, indent=1))
    cat = None
    for k in ('failure_category', 'category', 'verdict_category'):
        if fb.get(k):
            cat = fb[k]
    if cat is None:
        v = fb.get('verdict') or fb.get('evaluation') or {}
        cat = v.get('category') or v.get('failure_category') if isinstance(v, dict) else None
    lines.append(f"== {it['item_id']} {eid[:8]} {cat} {fb.get('termination_code')} end {fb.get('end_reason')} steps {fb.get('step_count')} verdict {it.get('verdict_status')}")
    for st in fb.get('interaction') or []:
        for c in st.get('calls') or []:
            a = c.get('args') or {}
            if st.get('shopper_message') is not None or any(isinstance(v, str) and '?' in v for v in a.values()):
                lines.append(f"   Q: {a}")
                lines.append(f"   A: {st.get('shopper_message') or c.get('observation')}")
    last = (fb.get('interaction') or [{}])[-1]
    for c in last.get('calls') or []:
        lines.append(f"   last call: {c.get('tool_name')} {json.dumps(c.get('args'))[:200]}")
(out / 'qualifying-feedback-summary.txt').write_text('\n'.join(lines) + '\n')
print('\n'.join(lines))
