"""Download published agent sources from the public ORO API, one new folder per version. Nothing is imported or run.

usage: python3 -I -B fetch_published.py OUT_DIR VERSION_ID [VERSION_ID ...]
Writes OUT_DIR/<version id>/agent.py and metadata.json; skips versions that are not released.
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

BASE = 'https://api.oroagents.com'
UA = {'User-Agent': 'research-client/1', 'Content-Type': 'application/json'}


def call(route, payload=None):
    req = urllib.request.Request(BASE + route, data=json.dumps(payload).encode() if payload is not None else None, headers=UA)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(15)
                continue
            return {'_error': e.code, '_body': e.read(300).decode(errors='replace')}


out = sys.argv[1]
for vid in sys.argv[2:]:
    time.sleep(0.9)
    meta = call('/v1/public/agent-versions/' + vid)
    if meta.get('_error'):
        print(vid, 'metadata error', meta)
        continue
    name = re.sub(r'[^A-Za-z0-9_.-]', '_', str(meta.get('agent_name')))
    folder = os.path.join(out, vid)
    path = os.path.join(folder, 'agent.py')
    if os.path.exists(path):
        print(vid, 'present', folder)
        continue
    time.sleep(0.9)
    art = call('/v1/public/artifacts/download-url', {'artifact_type': 'AGENT_CODE', 'agent_version_id': vid})
    if art.get('_error') or not art.get('download_url'):
        print(vid, name, 'v%s' % meta.get('version_number'), 'not released:', {k: v for k, v in art.items() if k != 'download_url'}, 'submitted', meta.get('submitted_at'), 'released', meta.get('released_at'))
        continue
    with urllib.request.urlopen(urllib.request.Request(art['download_url'], headers={'User-Agent': UA['User-Agent']}), timeout=120) as r:
        src = r.read(8_000_001)
    if len(src) > 8_000_000:
        print(vid, 'too large, skipped')
        continue
    src.decode('utf-8')
    os.makedirs(folder, exist_ok=False)
    open(path, 'wb').write(src)
    meta.update(sha256=hashlib.sha256(src).hexdigest(), bytes=len(src), downloaded_at_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    json.dump(meta, open(os.path.join(folder, 'metadata.json'), 'w'), indent=1)
    print(vid, name, 'v%s' % meta.get('version_number'), len(src), meta['sha256'][:12], 'submitted', meta.get('submitted_at'), 'released', meta.get('released_at'))
