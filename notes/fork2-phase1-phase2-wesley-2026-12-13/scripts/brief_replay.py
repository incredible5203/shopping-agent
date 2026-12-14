"""How steady the first reading of one request is: the recorded brief call of an episode, sent again N times.

Written for one question (v18 briefing, section 2.3). On a four-goal basket two arms whose code is the same up to
the first spend gate read the same request differently in their first call: one arm gave the first item's budget
to that item, the other gave it to the whole order in five runs of eight, and declined for it. The request, the
prompt and the call's parameters were byte for byte the same. This sends the recorded request again and counts
the readings, to see whether the difference needs a cause in the arm or is the call's own variation.

The request is taken from a run's calls.jsonl as it was sent (model, messages, max_tokens, temperature, reasoning).
The key is read from the key file and never printed. Replies are saved as JSON lines.

usage: python3 -I -B brief_replay.py RUN_DIR TASK_PREFIX N OUT_JSONL        (then again with --report OUT_JSONL)
"""
import collections
import concurrent.futures
import json
import sys
import urllib.error
import urllib.request

sys.dont_write_bytecode = True
HEAD = 'You prepare a shopping task for an agent'


def reading(text):
    try:
        j = json.loads(text[text.index('{'):text.rindex('}') + 1])
    except ValueError:
        return 'unreadable'
    items = [i.get('budget') for i in j.get('items') or [] if isinstance(i, dict)]
    return ('whole order' if j.get('budget') else 'each item') + f" (budget {j.get('budget')}, scope {j.get('budget_scope')}, item budgets {items})"


def report(path):
    rows = [json.loads(line) for line in open(path)]
    kinds = collections.Counter(reading(r['text']).split(' (')[0] if r['status'] == 200 else f"status {r['status']}" for r in rows)
    full = collections.Counter(reading(r['text']) for r in rows if r['status'] == 200)
    print(f"{len(rows)} replies; cost ${sum(r['cost'] for r in rows):.4f}; readings: {dict(kinds)}")
    for k, v in full.most_common():
        print(f'   {v:3d}  {k}')


if sys.argv[1] == '--report':
    report(sys.argv[2])
    sys.exit(0)
run, prefix, n, out = sys.argv[1].rstrip('/'), sys.argv[2], int(sys.argv[3]), sys.argv[4]
request = None
for line in open(run + '/calls.jsonl'):
    c = json.loads(line)
    msgs = (c.get('request') or {}).get('messages') or []
    if c['episode'].split(':', 1)[1].startswith(prefix) and msgs and isinstance(msgs[-1].get('content'), str) and msgs[-1]['content'].startswith(HEAD):
        request = c['request']
        break
assert request, 'no brief call found'
body = json.dumps({**request, 'usage': {'include': True}}).encode()
key = open('/home/wesley/.oro-openrouter-key').read().strip()


def one(k):
    req = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', data=body, headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=180) as reply:
            data, status = json.loads(reply.read().decode()), 200
    except urllib.error.HTTPError as err:
        data, status = {}, err.code
    except Exception:
        data, status = {}, 0
    usage = data.get('usage') or {}
    text = (((data.get('choices') or [{}])[0].get('message') or {}).get('content')) or ''
    return {'n': k, 'status': status, 'text': text, 'cost': usage.get('cost') or 0, 'out': usage.get('completion_tokens') or 0, 'provider': data.get('provider')}


with concurrent.futures.ThreadPoolExecutor(8) as pool, open(out, 'w') as sink:
    for row in pool.map(one, range(n)):
        sink.write(json.dumps(row) + '\n')
report(out)
