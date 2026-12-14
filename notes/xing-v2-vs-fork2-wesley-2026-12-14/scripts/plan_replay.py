"""The question-plan prompts XING v2 sent on baskets of three goals and more, sent again unchanged in the variants
of fork3-v0-review.md, section 7: does a cheaper call return a plan, how long does it take, what does it cost,
and how close is its plan to the one the heavy model returned for the same prompt?

The prompts and the heavy model's answers are read from the logged runs (calls.jsonl). Each variant changes the
model, the reasoning setting and the token limit only; the messages are sent as they were logged. A paid call is
made only with --run; without it the script lists what it would send. The key is read from the key file and is
never printed or written.

Variants (fixed before any call):
  L-low   the light model, reasoning effort "low", limit 8,000 tokens: every prompt
  L-none  the light model, no reasoning field, limit 3,500 tokens:     every prompt
  L-off   the light model, reasoning off, limit 3,500 tokens:          every prompt (added before the run: the
          provider's documentation says a missing field means thinking at "medium" for this model, so L-none
          does not test a plan without thinking; this one does)
  H-low   the heavy model, reasoning effort "low", limit 3,500 tokens: prompts of four goals and more
  H-off   the heavy model, reasoning off, limit 3,500 tokens:          prompts of four goals and more. The
          documentation says the provider refuses this for the heavy model; when the first call is refused so,
          the rest of the variant is not sent

Read for each variant: prompts that returned a plan with at least one pick for every item; seconds and cost
(median, largest); against the logged plan of the same prompt, the share of picks in common, of hinted picks in
common, and of items with the same first pick. A variant "works" when all but at most one of its prompts return
such a plan and none takes more than 20 seconds.

With --read no call is made: the summary is printed from the log of an earlier run (OUT_DIR/replay.jsonl).

usage: python3 -I -B plan_replay.py SOURCE OUT_DIR KEY_FILE LIMIT_USD [--run | --read] RUN_ROOT [RUN_ROOT ...]
"""
import ast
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
source, out_dir, key_file, limit = args[0], args[1], args[2], float(args[3])
roots = args[4:]
URL = 'https://openrouter.ai/api/v1/chat/completions'
KEY_PATTERN = re.compile(r'sk-or-[A-Za-z0-9_-]{8,}')
tree = ast.parse(open(source, encoding='utf-8').read())
consts = {n.targets[0].id: n.value.value for n in tree.body
          if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Constant)}
HEAVY, LIGHT = consts['HEAVY'], consts['LIGHT']
HEAD = ' '.join(consts['KM_PLAN'].split())[:40]
VARIANTS = (('L-low', LIGHT, {'effort': 'low', 'exclude': True}, 8000, 3), ('L-none', LIGHT, None, 3500, 3), ('L-off', LIGHT, {'enabled': False}, 3500, 3),
            ('H-low', HEAVY, {'effort': 'low', 'exclude': True}, 3500, 4), ('H-off', HEAVY, {'enabled': False}, 3500, 4))
WORST = {LIGHT: 0.006, HEAVY: 0.05}            # the most one call of a variant can cost, for the spend limit


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


def picks_of(content):
    """The plan's picks, read as the source reads a model's JSON answer: the whole text, else the span from the first
    brace to the last, else the last object of several."""
    text = content.strip()
    got = None
    for candidate in (text, text[text.find('{'):text.rfind('}') + 1] if 0 <= text.find('{') < text.rfind('}') else ''):
        try:
            got = json.loads(candidate) if candidate else None
        except ValueError:
            got = None
        if isinstance(got, dict):
            break
    if not isinstance(got, dict):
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
    asks = got.get('ask') if isinstance(got, dict) else None
    return [a for a in asks if isinstance(a, dict)] if isinstance(asks, list) else None


def shape(picks):
    """(all picks, hinted picks, the first pick of each item), as (item, label) in lower case"""
    key = lambda a: (str(a.get('item')), ' '.join(str(a.get('label') or '').lower().split()))
    first = {}
    for a in picks:
        first.setdefault(str(a.get('item')), key(a)[1])
    return {key(a) for a in picks}, {key(a) for a in picks if str(a.get('hint') or '').strip()}, first


prompts = []
for root in roots:
    for folder in sorted(glob.glob(os.path.join(root, '*-s[0-9]*/'))):
        if not os.path.exists(folder + 'summary.json'):
            continue
        for line in open(folder + 'calls.jsonl'):
            r = json.loads(line)
            q = r.get('request') or {}
            goals = len(r['episode'].split(':', 1)[1].split('+'))
            if goals < 3 or r.get('model') != HEAVY or not ' '.join(text_of((q.get('messages') or [{}])[0])[:200].split()).startswith(HEAD):
                continue
            resp = r.get('response') if isinstance(r.get('response'), dict) else {}
            logged = picks_of(text_of(((resp.get('choices') or [{}])[0] or {}).get('message') or {}))
            prompts.append(dict(name=os.path.basename(folder.rstrip('/')) + ':' + r['episode'].split(':', 1)[1], goals=goals, messages=q['messages'], logged=logged,
                                logged_cost=r.get('cost') or 0.0, logged_seconds=r.get('elapsed') or 0.0))
jobs = [(v, p) for v in VARIANTS for p in prompts if p['goals'] >= v[4]]
print(f"prompts {len(prompts)} (by goals {dict(sorted(collections.Counter(p['goals'] for p in prompts).items()))}); logged plans read {sum(p['logged'] is not None for p in prompts)}; "
      f"calls to make {len(jobs)}; the most they can cost ${sum(WORST[v[1]] for v, _ in jobs):.2f}; limit ${limit:.2f}")
if not run and not read:
    for v in VARIANTS:
        print(f"   {v[0]:6s} {v[1]:28s} reasoning {v[2]} limit {v[3]} prompts {sum(p['goals'] >= v[4] for p in prompts)}")
    print('not run: give --run to make the calls')
    sys.exit(0)

log = os.path.join(out_dir, 'replay.jsonl')
spent, rows, refused = 0.0, [], set()
if read:
    by_name = {p['name']: p for p in prompts}
    for line in open(log):
        row = json.loads(line)
        rows.append((row, by_name[row['prompt']]))
        spent += row['cost']
else:
    key = open(key_file).read().strip()
    os.makedirs(out_dir, exist_ok=True)
    for (name, model, reasoning, tokens, _), p in jobs:
        if name in refused:
            continue
        if spent + WORST[model] > limit:
            print(f'stopped at the limit: ${spent:.4f} spent')
            break
        body = {'model': model, 'messages': p['messages'], 'max_tokens': tokens, 'temperature': 0, 'usage': {'include': True}}
        if reasoning is not None:
            body['reasoning'] = reasoning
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
        content = text_of(choice.get('message') or {})
        cost = float((usage or {}).get('cost') or 0.0)
        spent += cost
        row = dict(variant=name, prompt=p['name'], goals=p['goals'], model=model, status=status, seconds=round(seconds, 2), cost=cost,
                   out=(usage or {}).get('completion_tokens'), thought=((usage or {}).get('completion_tokens_details') or {}).get('reasoning_tokens'),
                   finish=choice.get('finish_reason'), content=content, error=data.get('error') if isinstance(data, dict) else None)
        line = json.dumps(row, ensure_ascii=False)
        assert not KEY_PATTERN.search(line)
        with open(log, 'a') as handle:
            handle.write(line + '\n')
        rows.append((row, p))
        if status == 400 and reasoning == {'enabled': False} and not any(r['variant'] == name and r['status'] == 200 for r, _ in rows):
            refused.add(name)                      # the provider refuses the setting itself: the other prompts would be refused alike
            print(f'{name}: refused by the provider ({str(row["error"])[:160]}); the rest of this variant is not sent')
print(f'calls made {len(rows)}; spent ${spent:.4f}; log {log}')
print('\nvariant  prompts  a plan for every item  seconds median / largest  cost median / largest  thinking tokens median  picks in common  hinted picks in common  same first pick of an item  works')
for name, model, reasoning, tokens, least in VARIANTS:
    mine = [(r, p) for r, p in rows if r['variant'] == name]
    if not mine:
        continue
    whole, common, hinted, firsts = 0, [], [], []
    for r, p in mine:
        picks = picks_of(r['content'] or '')
        if picks is None:
            continue
        got, got_hint, got_first = shape(picks)
        whole += len({str(a.get('item')) for a in picks}) >= p['goals']
        if p['logged']:
            ref, ref_hint, ref_first = shape(p['logged'])
            common.append(len(got & ref) / max(1, len(ref)))
            hinted.append(len(got_hint & ref_hint) / len(ref_hint) if ref_hint else 1.0)
            firsts.append(sum(got_first.get(k) == v for k, v in ref_first.items()) / max(1, len(ref_first)))
    seconds, costs = [r['seconds'] for r, _ in mine], [r['cost'] for r, _ in mine]
    works = whole >= max(1, len(mine) - 1) and len(mine) > 1 and max(seconds) <= 20
    mean = lambda v: f'{100 * statistics.mean(v):.0f}%' if v else '-'
    print(f"{name:7s} {len(mine):7d}  {whole:21d}  {statistics.median(seconds):6.1f} / {max(seconds):6.1f}          ${statistics.median(costs):.4f} / ${max(costs):.4f}      "
          f"{statistics.median([r['thought'] or 0 for r, _ in mine]):8.0f}              {mean(common):>6s}            {mean(hinted):>6s}                   {mean(firsts):>6s}              {'yes' if works else 'no'}")
print(f"\nthe logged plans of the heavy model, for comparison: cost median ${statistics.median(p['logged_cost'] for p in prompts):.4f}, seconds median {statistics.median(p['logged_seconds'] for p in prompts):.1f}")
print('\nby the number of goals: prompts; a plan for every item; picks in common; hinted picks in common; same first pick of an item')
for name, model, reasoning, tokens, least in VARIANTS:
    for goals in sorted({p['goals'] for _, p in rows}):
        mine = [(r, p) for r, p in rows if r['variant'] == name and p['goals'] == goals and r['status'] == 200]
        if not mine:
            continue
        whole, common, hinted, firsts = 0, [], [], []
        for r, p in mine:
            picks = picks_of(r['content'] or '')
            if picks is None:
                continue
            got, got_hint, got_first = shape(picks)
            whole += len({str(a.get('item')) for a in picks}) >= p['goals']
            ref, ref_hint, ref_first = shape(p['logged'])
            common.append(len(got & ref) / max(1, len(ref)))
            if ref_hint:
                hinted.append(len(got_hint & ref_hint) / len(ref_hint))
            firsts.append(sum(got_first.get(k) == v for k, v in ref_first.items()) / max(1, len(ref_first)))
        mean = lambda v: f'{100 * statistics.mean(v):3.0f}%' if v else '  - '
        print(f'   {name:7s} {goals} goals: {len(mine):2d}; {whole:2d}; {mean(common)}; {mean(hinted)}; {mean(firsts)}')
