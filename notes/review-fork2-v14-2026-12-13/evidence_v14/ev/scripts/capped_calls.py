"""For each capped (refused) call in a run: the runner's reserve estimate (same formula as
notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py:125-129), the spend before it, the cap, and the agent's call
kind from the episode's 'calls' event (llm_fail events mark the refusals)."""
import json, sys
EVAL = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
PRICE = {'anthropic/claude-haiku-5.5': (1.5e-6, 7.5e-6)}
SONNET = (4.5e-6, 2.25e-5)


def estimate(payload):
    pi, po = PRICE.get(payload.get('model'), SONNET)
    return len(json.dumps(payload, ensure_ascii=False).encode()) / 3.0 * pi + int(payload.get('max_tokens') or 4096) * po


for run in sys.argv[1:]:
    s = json.load(open(f'{EVAL}/{run}/summary.json'))
    cap = s['limit_usd']
    spent = 0.0
    print('==', run, 'cap', cap, 'spent', s['spent_usd'], 'refused', s['refused_by_limit'])
    n = 0
    ests = []
    for l in open(f'{EVAL}/{run}/calls.jsonl'):
        d = json.loads(l)
        e = estimate(d['request'])
        if d.get('capped'):
            n += 1
            msgs = d['request'].get('messages') or []
            first = str(msgs[0].get('content'))[:70] if msgs else ''
            print(f"  REFUSED ep={d['episode'][:50]} model={d['model'][10:]} max_tokens={d['request'].get('max_tokens')} est={e:.4f} spent_before={spent:.4f} spent+est={spent+e:.4f} > cap {cap}: {spent+e>cap} | {first!r}")
        else:
            ests.append((e, d['model']))
            spent += d.get('cost') or 0.0
    big = [x for x in ests if x[0] > 0.1]
    print('  allowed calls with est > 0.10:', len(big), 'max est', max(ests)[0] if ests else None, 'final spent', round(spent, 6))
