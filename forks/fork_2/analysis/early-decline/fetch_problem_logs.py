"""Ask ORO's public API for the problem logs of a few of `train`'s race-54 early declines (approved by the user).

For the early-decline root-cause analysis, section 8, probe 1. One request per episode:
  POST https://api.oroagents.com/v1/public/artifacts/download-url
  {"artifact_type": "EVAL_PROBLEM_LOGS", "agent_version_id": ..., "eval_run_id": ..., "problem_id": ...}
If a download URL comes back, the file is fetched (32 MiB at most) into DATA_DIR, a new folder outside the repository.
The URL is never printed or stored (it is a bearer link). For each request a metadata record is written beside the
file: the request body, the HTTP statuses, the error body if any, the size and SHA-256 of what came back.

The problem id of a task is not in the harvest's per-run items. It is read from the order of the ids: in race 54 the
world of each of the 90 problems, sorted by problem id, equals the world of each of the 90 tasks sorted by task id,
position by position. So the k-th task id is paired with the k-th problem id (to be confirmed by a log that names
its task).

usage: python3 -I -B fetch_problem_logs.py HARVEST_RAW DATA_DIR [--go] [--only 1,3]
       without --go it prints the planned requests and sends nothing
"""
import datetime
import gzip
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

sys.dont_write_bytecode = True
BASE = 'https://api.oroagents.com'
AGENT = '06b1ffcf-5e69-7ed8-8000-3a258824ea4f'
RUNS = {'5DZsey': '06b207f2-4613-7ef3-8000-83732c30b204', '5E2LP6': '06b20932-0f64-753a-8000-4dcf761e80f9'}
EPISODES = [
    ('t-2ee4084af7', '5DZsey', '0eb60f43-1527-4cd4-9c26-268ccaf77fc5', '35 of 114 steps'),
    ('t-6a4482e99a', '5DZsey', 'b76b1b44-453e-406d-ad37-dab63fae5858', '54 of 116 steps'),
    ('t-24f12f5001', '5E2LP6', 'b3617a5e-0613-4d5f-94f5-0d8685d73c71', '51 of 111 steps'),
    ('t-82a331fd11', '5E2LP6', 'bccd128b-0fb7-47c5-bc38-6a7a755c8b7c', '69 of 132 steps'),
]
LIMIT = 32 * 1024 * 1024


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')


def problem_ids(raw):
    race = os.path.join(raw, 'race', os.listdir(os.path.join(raw, 'race'))[0])
    body = json.load(gzip.open(os.path.join(race, AGENT, 'problems.json.gz')))['body']
    problems = sorted(body['problems'], key=lambda p: p['problem_id'])
    items = [x for g in body['generated_results'] for x in g['items']['items']]
    family = {x['item_id']: x['family'] for x in items}
    tasks = sorted(family)
    if [family[t] for t in tasks] != [p['category'] for p in problems]:
        raise SystemExit('the order of problem ids does not follow the order of task ids: no pairing')
    return dict(zip(tasks, (p['problem_id'] for p in problems)))


def post(path, body):
    request = urllib.request.Request(BASE + path, data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json', 'Accept-Encoding': 'gzip'})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read()
        if response.headers.get('Content-Encoding') == 'gzip':
            payload = gzip.decompress(payload)
        return response.status, json.loads(payload)


def fetch(task, run, problem, episode, data):
    body = {'artifact_type': 'EVAL_PROBLEM_LOGS', 'agent_version_id': AGENT, 'eval_run_id': run, 'problem_id': problem}
    record = {'observed_at': now(), 'task': task, 'episode_result_id': episode, 'request_path': '/v1/public/artifacts/download-url',
              'request_body': body, 'download_url_persisted': False}
    try:
        status, answer = post('/v1/public/artifacts/download-url', body)
    except urllib.error.HTTPError as error:
        text = error.read()[:4000]
        try:
            detail = json.loads(text)
        except ValueError:
            detail = text.decode('utf-8', 'replace')
        record.update({'presign_http_status': error.code, 'response': detail, 'download_attempted': False})
        return record
    record.update({'presign_http_status': status, 'expires_at': answer.get('expires_at'),
                   'response_keys': sorted(answer)})
    url = answer.get('download_url')
    if not url:
        record['download_attempted'] = False
        return record
    with urllib.request.urlopen(url, timeout=60) as response:
        payload = response.read(LIMIT + 1)
        record.update({'download_http_status': response.status, 'content_type': response.headers.get('Content-Type'),
                       'content_encoding': response.headers.get('Content-Encoding')})
    if len(payload) > LIMIT:
        record.update({'download_attempted': True, 'stored': False, 'note': 'over the 32 MiB limit; not stored'})
        return record
    target = os.path.join(data, f'{task}-{episode}.bin')
    with open(target, 'xb') as handle:
        handle.write(payload)
    record.update({'download_attempted': True, 'stored': True, 'file': os.path.basename(target), 'bytes': len(payload),
                   'sha256': hashlib.sha256(payload).hexdigest()})
    return record


args = sys.argv[1:]
go = '--go' in args
only = None
if '--only' in args:
    only = {int(x) for x in args[args.index('--only') + 1].split(',')}
    args = [a for i, a in enumerate(args) if a != '--only' and (i == 0 or args[i - 1] != '--only')]
args = [a for a in args if a != '--go']
raw, data = args[0], args[1]
pairs = problem_ids(raw)
for number, (task, validator, episode, note) in enumerate(EPISODES, 1):
    if only and number not in only:
        continue
    run, problem = RUNS[validator], pairs[task]
    print(f'{number}. {task} ({note}), validator {validator}: run {run}, problem {problem}, episode {episode}')
    if not go:
        continue
    os.makedirs(data, exist_ok=True)
    record = fetch(task, run, problem, episode, data)
    with open(os.path.join(data, f'{task}-{episode}.meta.json'), 'x') as handle:
        json.dump(record, handle, indent=1, default=str)
        handle.write('\n')
    shown = {k: v for k, v in record.items() if k not in ('request_body', 'request_path', 'download_url_persisted')}
    print('   ' + json.dumps(shown, default=str)[:1500])
