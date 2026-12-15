"""Fetch the public problem lists of `train` (v18) and `sasu_v8` again (approved by the user, December 15, 2026).

For the early-decline root-cause analysis, section 8, probe 2. Two requests:
  GET https://api.oroagents.com/v1/public/agent-versions/{agent_version_id}/problems
Each problem's `validator_results` has fields for the sandbox execution time (seconds) and the number of model calls
(`execution_time`, `inference_total`, `inference_failure_count`). In the harvest of 03:52 UTC they were empty.

The answers are written, as received, into DATA_DIR (a new folder outside the repository); nothing else is sent.

usage: python3 -I -B fetch_problems.py DATA_DIR
"""
import datetime
import gzip
import json
import os
import sys
import urllib.error
import urllib.request

sys.dont_write_bytecode = True
BASE = 'https://api.oroagents.com'
VERSIONS = {'train': '06b1ffcf-5e69-7ed8-8000-3a258824ea4f', 'sasu_v8': '06b18422-cab0-7988-8000-c61201e76116'}
data = sys.argv[1]
os.makedirs(data, exist_ok=True)
for name, version in VERSIONS.items():
    path = f'/v1/public/agent-versions/{version}/problems'
    record = {'observed_at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'), 'request': 'GET ' + path}
    request = urllib.request.Request(BASE + path, headers={'Accept-Encoding': 'gzip'})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = response.read()
            if response.headers.get('Content-Encoding') == 'gzip':
                payload = gzip.decompress(payload)
            record.update({'http_status': response.status, 'body': json.loads(payload)})
    except urllib.error.HTTPError as error:
        record.update({'http_status': error.code, 'body': error.read()[:4000].decode('utf-8', 'replace')})
    with open(os.path.join(data, f'{name}-problems.json'), 'x') as handle:
        json.dump(record, handle)
    body = record['body'] if isinstance(record['body'], dict) else {}
    problems = body.get('problems') or []
    filled = [p for p in problems if p.get('validator_results')]
    print(f'{name}: HTTP {record["http_status"]}; problems {len(problems)}; with validator results {len(filled)}')
