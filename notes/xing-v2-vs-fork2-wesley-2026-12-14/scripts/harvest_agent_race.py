"""Harvest one agent version's public race bodies into the layout the race readers use (race-selection.json,
race/<race id>/<version id>/problems.json.gz, feedback/<xx>/<episode id>.json.gz, each an envelope with 'body').

usage: python3 -I -B harvest_agent_race.py RAW_OUT RACE_ID RACE_NUMBER VERSION_ID AGENT_NAME
Public routes only; about 75 requests a minute; files already present are kept. Feedback bodies are served
only to clients that accept gzip.
"""
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = 'https://api.oroagents.com'
UA = {'User-Agent': 'research-client/1', 'Accept-Encoding': 'gzip'}
raw, race_id, race_number, vid, name = sys.argv[1:6]
last = [0.0]


def get(route):
    for attempt in range(5):
        time.sleep(max(0.0, 0.8 - (time.monotonic() - last[0])))
        last[0] = time.monotonic()
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE + route, headers=UA), timeout=60) as r:
                data = r.read()
                if r.headers.get('Content-Encoding') == 'gzip':
                    data = gzip.decompress(data)
                return r.status, json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 4:
                time.sleep(20)
                continue
            return e.code, {'_body': e.read(300).decode(errors='replace')}
        except Exception as e:  # network hiccup: retry
            if attempt < 4:
                time.sleep(5)
                continue
            return 0, {'_body': repr(e)}


def keep(path, route):
    if os.path.exists(path):
        return json.load(gzip.open(path))['body']
    status, body = get(route)
    if status != 200:
        print('failed', status, route, str(body)[:200])
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    env = {'request': 'GET ' + BASE + route, 'http_status': status, 'observed_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'body': body}
    with gzip.open(path + '.tmp', 'wt') as f:
        json.dump(env, f)
    os.replace(path + '.tmp', path)
    return body


os.makedirs(raw, exist_ok=True)
sel_path = os.path.join(raw, 'race-selection.json')
sel = json.load(open(sel_path)) if os.path.exists(sel_path) else {'agents': []}
if not any(a['agent_version_id'] == vid and a['race_id'] == race_id for a in sel['agents']):
    sel['agents'].append({'race_id': race_id, 'race_number': int(race_number), 'agent_version_id': vid, 'agent_name': name,
                          'added': 'harvest_agent_race ' + time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
    json.dump(sel, open(sel_path, 'w'), indent=1)
doc = keep(f'{raw}/race/{race_id}/{vid}/problems.json.gz', f'/v1/public/agent-versions/{vid}/problems?race_id={race_id}')
ids = [it.get('episode_result_id') for g in (doc or {}).get('generated_results') or [] for it in (g.get('items') or {}).get('items') or []]
ids = [e for e in ids if e]
print(name, 'race', race_number, 'episodes listed', len(ids), 'detail released', [g.get('identity', {}).get('detail_released') for g in (doc or {}).get('generated_results') or []])
done = 0
for n, e in enumerate(ids):
    if keep(f'{raw}/feedback/{e[:2]}/{e}.json.gz', f'/v1/public/episode-results/{e}/feedback') is not None:
        done += 1
    if n % 60 == 59:
        print('  feedback', n + 1, 'of', len(ids), flush=True)
print(name, 'race', race_number, 'feedback bodies', done, 'of', len(ids))
