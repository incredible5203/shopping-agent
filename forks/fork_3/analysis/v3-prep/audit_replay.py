"""The light model's decline reviews (AUDIT), sent again unchanged at reasoning effort "low": does the review come back
where it came back empty at the source's "high", and does it say the same where it did not?

The prompts are every light AUDIT call in the logged runs (calls.jsonl under each run folder). Each is sent with the
messages as logged; only the reasoning setting changes, to {"effort": "low", "exclude": true}, with the logged token
limit (8,000). Baskets (two goals or more) are sent three times each, one-item prompts once. A paid call is made only
with --run; without it the script lists what it would send; with --read the summary is printed from the log of an
earlier run (OUT_DIR/replay.jsonl). The key is read from the key file and is never printed or written.

A review is read as the source reads a JSON answer (the whole text, else the span from the first brace to the last,
else the last object of several). Its decision is "something to check" when it names any listing under "fits" or
"open", else "nothing fits". For one-item prompts the decision, the listings under "fits" and those under "open" are
compared with the logged review at "high". The measure of chance is the same comparison between two logged "high"
reviews of identical requests, where the logs hold such pairs.

usage: python3 -I -B audit_replay.py OUT_DIR KEY_FILE LIMIT_USD [--run | --read] RUN_ROOT [RUN_ROOT ...]
"""
import collections
import glob
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.request

args = sys.argv[1:]
run, read = '--run' in args, '--read' in args
args = [a for a in args if a not in ('--run', '--read')]
out_dir, key_file, limit = args[0], args[1], float(args[2])
roots = args[3:]
URL = 'https://openrouter.ai/api/v1/chat/completions'
KEY_PATTERN = re.compile(r'sk-or-[A-Za-z0-9_-]{8,}')
LIGHT = 'anthropic/claude-haiku-5.5'
HEAD = 'A shopping agent wants to end without buying'
WORST = 0.007
REPEAT_BASKET = 3


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


def review_of(content):
    text = (content or '').strip()
    for candidate in (text, text[text.find('{'):text.rfind('}') + 1] if 0 <= text.find('{') < text.rfind('}') else ''):
        try:
            got = json.loads(candidate) if candidate else None
        except ValueError:
            got = None
        if isinstance(got, dict):
            return got
    got, end, reader = None, 0, json.JSONDecoder()
    while True:
        at = text.find('{', end)
        if at < 0:
            break
        try:
            value, end = reader.raw_decode(text, at)
        except ValueError:
            break
        got = value if isinstance(value, dict) else got
    return got


def ids(review, key):
    v = (review or {}).get(key)
    if isinstance(v, dict):
        return {str(x) for xs in v.values() if isinstance(xs, list) for x in xs}
    if isinstance(v, list):
        return {str(x) for x in v}
    return set()


def decision(review):
    return 'something' if ids(review, 'fits') or ids(review, 'open') else 'nothing'


prompts, heavy_pairs = [], collections.defaultdict(list)
for root in roots:
    for folder in sorted(glob.glob(os.path.join(root, '*-s[0-9]*/'))):
        if not os.path.exists(folder + 'calls.jsonl'):
            continue
        for line in open(folder + 'calls.jsonl'):
            r = json.loads(line)
            q = r.get('request') or {}
            if not ' '.join(text_of((q.get('messages') or [{}])[0])[:200].split()).startswith(HEAD) or r.get('model') != LIGHT:
                continue
            resp = r.get('response') if isinstance(r.get('response'), dict) else {}
            choice = ((resp.get('choices') or [{}])[0] or {})
            content = text_of(choice.get('message') or {})
            goals = len(r['episode'].split(':', 1)[1].split('+'))
            prompts.append(dict(name=os.path.basename(folder.rstrip('/')) + ':' + r['episode'].split(':', 1)[1] + f"#{r['call']}", goals=goals,
                                messages=q['messages'], max_tokens=q.get('max_tokens') or 8000, logged=review_of(content),
                                logged_finish=choice.get('finish_reason'), logged_seconds=r.get('elapsed') or 0.0, logged_cost=r.get('cost') or 0.0))
            heavy_pairs[json.dumps(q['messages'], sort_keys=True)].append(review_of(content) if choice.get('finish_reason') == 'stop' else None)
jobs = [p for p in prompts for _ in range(REPEAT_BASKET if p['goals'] > 1 else 1)]
print(f"prompts {len(prompts)} (by goals {dict(sorted(collections.Counter(p['goals'] for p in prompts).items()))}; logged finish "
      f"{dict(collections.Counter(p['logged_finish'] for p in prompts))}); calls to make {len(jobs)}; the most they can cost ${WORST * len(jobs):.2f}; limit ${limit:.2f}")
if not run and not read:
    print('not run: give --run to make the calls')
    sys.exit(0)

log = os.path.join(out_dir, 'replay.jsonl')
rows, spent = [], 0.0
by_name = {p['name']: p for p in prompts}
if read:
    for line in open(log):
        row = json.loads(line)
        rows.append((row, by_name[row['prompt']]))
        spent += row['cost']
else:
    key = open(key_file).read().strip()
    os.makedirs(out_dir, exist_ok=True)
    for p in jobs:
        if spent + WORST > limit:
            print(f'stopped at the limit: ${spent:.4f} spent')
            break
        body = {'model': LIGHT, 'messages': p['messages'], 'max_tokens': p['max_tokens'], 'temperature': 0, 'usage': {'include': True},
                'reasoning': {'effort': 'low', 'exclude': True}}
        request = urllib.request.Request(URL, data=json.dumps(body).encode(), method='POST', headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        began = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=120) as reply:
                status, data = reply.status, json.loads(reply.read().decode())
        except urllib.error.HTTPError as error:
            status, data = error.code, {'error': error.read().decode()[:400]}
        except Exception as error:
            status, data = None, {'error': repr(error)[:400]}
        seconds = time.monotonic() - began
        usage = data.get('usage') if isinstance(data, dict) else None
        choice = ((data.get('choices') or [{}])[0] or {}) if isinstance(data, dict) else {}
        cost = float((usage or {}).get('cost') or 0.0)
        spent += cost
        row = dict(prompt=p['name'], goals=p['goals'], status=status, seconds=round(seconds, 2), cost=cost, out=(usage or {}).get('completion_tokens'),
                   thought=((usage or {}).get('completion_tokens_details') or {}).get('reasoning_tokens'), finish=choice.get('finish_reason'),
                   content=text_of(choice.get('message') or {}), error=data.get('error') if isinstance(data, dict) else None)
        line = json.dumps(row, ensure_ascii=False)
        assert not KEY_PATTERN.search(line)
        with open(log, 'a') as handle:
            handle.write(line + '\n')
        rows.append((row, p))
print(f'calls made {len(rows)}; spent ${spent:.4f}; log {log}')

for label, keep in (('baskets', lambda p: p['goals'] > 1), ('one item', lambda p: p['goals'] == 1)):
    mine = [(r, p) for r, p in rows if keep(p)]
    if not mine:
        continue
    usable = [(r, p) for r, p in mine if r['status'] == 200 and r['finish'] == 'stop' and isinstance(review_of(r['content']), dict)]
    seconds, costs = [r['seconds'] for r, _ in mine], [r['cost'] for r, _ in mine]
    print(f"\n{label}: calls {len(mine)}; a usable review {len(usable)}; finish {dict(collections.Counter(r['finish'] for r, _ in mine))}; "
          f"seconds median {statistics.median(seconds):.1f}, largest {max(seconds):.1f}; cost median ${statistics.median(costs):.4f}, largest ${max(costs):.4f}; "
          f"thinking tokens median {statistics.median([r['thought'] or 0 for r, _ in mine]):.0f}")
    if label == 'baskets':
        for r, p in mine:
            got = review_of(r['content'])
            print(f"   {p['name'][:70]:70s} finish {r['finish']}, {r['seconds']} s, ${r['cost']:.4f}, decision {decision(got) if got else '-'}, "
                  f"fits {sorted(ids(got, 'fits'))[:4]}, open {len(ids(got, 'open'))}; logged at high: {p['logged_finish']}")
    else:
        same, fits_j, open_j = [], [], []
        for r, p in usable:
            if p['logged'] is None:
                continue
            got = review_of(r['content'])
            same.append(decision(got) == decision(p['logged']))
            a, b = ids(got, 'fits'), ids(p['logged'], 'fits')
            fits_j.append(len(a & b) / len(a | b) if a | b else 1.0)
            a, b = ids(got, 'open'), ids(p['logged'], 'open')
            open_j.append(len(a & b) / len(a | b) if a | b else 1.0)
        pct = lambda v: f'{100 * statistics.mean(v):.0f}%' if v else '-'
        print(f"   against the logged review at high ({len(same)} pairs): same decision {sum(same)} of {len(same)}; fits ids, mean Jaccard {pct(fits_j)}; open ids, mean Jaccard {pct(open_j)}")
        print(f"   decisions at low {dict(collections.Counter(decision(review_of(r['content'])) for r, _ in usable))}; at high {dict(collections.Counter(decision(p['logged']) for _, p in usable if p['logged'] is not None))}")
chance = [(a, b) for reviews in heavy_pairs.values() for i, a in enumerate(reviews) for b in reviews[i + 1:] if a is not None and b is not None]
print(f"\nthe measure of chance: pairs of logged 'high' reviews of identical requests: {len(chance)}"
      + (f"; same decision {sum(decision(a) == decision(b) for a, b in chance)} of {len(chance)}" if chance else ''))
