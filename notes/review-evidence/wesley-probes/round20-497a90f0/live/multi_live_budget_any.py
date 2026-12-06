"""LIVE-M1: the 30 live qualifying budget sentences through the MULTI money check, built like Kevin's
tests/test_multi_r10_remediation money harness (r19_m6) but with the live unit 'US cents' and amount. The scripted compile
is honest and complete (budget {value: amount, unit: 'US cents', quote: <sentence>}). On a monetary diagnostic the scripted
model returns the money_uncertainty retry (Kevin's pattern); the shopper answers any money question with
'At most <amount> US cents.' and 'Yes.' to purchase questions. Price = amount. Records whether the sentence was accepted
directly. TARGETS: comma-separated label=path pairs."""
import copy, json, os, re, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r10_remediation as MR
GOALS = json.load(open(Path(__file__).resolve().parent / os.environ.get('GOALS_FILE', 'live_goals.json')))
tot = {}
for label, path in [t.split('=', 1) for t in os.environ['TARGETS'].split(',')]:
    for g in GOALS:
        s = g['budget_sentences'][0]; amount = int(re.search(r'(\d+) US cents', s).group(1)); src = s.rstrip('.')
        c = MR.compiled(); c['budget'] = {'value': amount, 'unit': 'US cents', 'quote': f'{amount} US cents'}
        question = MR.QUERY.replace('within 100 credits', '') .replace('  ', ' ').strip() + ' ' + s
        world = MR.h.World([MR.h.product('a', 'Widget A', amount, currency='US cents')], question,
                           shopper=lambda q, w, amount=amount: 'Yes.' if q.startswith('May I buy') else f'At most {amount} US cents.')
        seen = []
        def retry(index, payload, proxy, c=c, src=src, seen=seen):
            if proxy.purpose(payload) != 'compile': return NotImplemented
            data = json.loads(payload['messages'][-1]['content']); repair = data.get('repair', {})
            diagnostic = repair.get('monetary_diagnostic') or repair.get('spending_diagnostic')
            if not diagnostic: return NotImplemented
            seen.append(1); fixed = copy.deepcopy(c); fixed['money_uncertainty'] = {'quote': src}
            return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(fixed)}}], 'usage': {'cost': 0.001, 'prompt_tokens': 10, 'completion_tokens': 5}}
        err = None
        try: MR.execute(Path(path), world, c, reject=retry)
        except AssertionError as exc: err = repr(exc)[:200]
        t = tot.setdefault(label, {'n': 0, 'diag': 0, 'bought': 0, 'asked': 0})
        t['n'] += 1; t['diag'] += bool(seen); t['bought'] += bool(world.purchases); t['asked'] += any(not m.startswith('May I buy') for m in world.messages)
        print(json.dumps({'target': label, 'task': g['task_id'], 'sentence': s, 'query': question, 'diagnostic': bool(seen), 'bought': bool(world.purchases),
                          'messages': [m[:140] for m in world.messages], 'calls': [c2['name'] for c2 in world.calls], 'error': err}, ensure_ascii=False), flush=True)
for label, t in tot.items():
    print(f"SUMMARY {label}: {t['n']} sentences; monetary diagnostic {t['diag']}; money question asked {t['asked']}; bought {t['bought']}")
