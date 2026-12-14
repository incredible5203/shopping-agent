"""Public qualifying record of an agent version: its status, the result of each task on each validator, and the
feedback of the episodes of the tasks named (all failed episodes when no task is named). Public API only; nothing
but the public version id is sent.

usage: python3 -I -B qualifying_fetch.py AGENT_VERSION_ID OUT_DIR [TASK ...]
"""
import gzip
import json
import sys
import urllib.request
from pathlib import Path

vid, out, tasks = sys.argv[1], Path(sys.argv[2]), set(sys.argv[3:])
BASE = 'https://api.oroagents.com/v1/public'


def get(path):
    req = urllib.request.Request(BASE + path, headers={'User-Agent': 'research-client/1', 'Accept-Encoding': 'gzip'})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        if r.headers.get('Content-Encoding') == 'gzip':
            raw = gzip.decompress(raw)
    body = json.loads(raw.decode())
    return body.get('body', body) if isinstance(body, dict) else body


(out / 'episodes').mkdir(parents=True, exist_ok=True)
status = get(f'/agent-versions/{vid}/status')
(out / 'status.json').write_text(json.dumps(status, indent=1))
probs = get(f'/agent-versions/{vid}/problems?phase=QUALIFYING')
(out / 'qualifying-problems.json').write_text(json.dumps(probs, indent=1))
print({k: status.get(k) for k in ('agent_name', 'suite_id', 'submitted_at', 'state', 'final_score')})
for g in probs.get('generated_results') or []:
    validator = g['identity']['validator_hotkey'][:8]
    items = g['items']['items']
    print(validator, 'score', g['identity'].get('score'), 'failed', [it['item_id'] for it in items if it.get('verdict_status') != 'passed'])
    for it in items:
        failed = it.get('verdict_status') != 'passed'
        if (it['item_id'] in tasks) if tasks else failed:
            path = out / 'episodes' / f"{it['item_id']}-{validator}-{it.get('verdict_status')}.json"
            if not path.exists():
                path.write_text(json.dumps(get(f"/episode-results/{it['episode_result_id']}/feedback"), indent=1))
