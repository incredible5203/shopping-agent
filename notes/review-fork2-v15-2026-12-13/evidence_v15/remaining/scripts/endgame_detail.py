"""Per-run detail of the endgame runs: query/brief, every message pair, every cart/end call with full observation."""
import json, gzip, glob, sys, os
RAW = '/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
RACE = glob.glob(RAW + '/race/*')[0]
AG = {'train': '06b1d546-b2a6-7e6d-8000-5092ead76fef', 'sasu': '06b18422-cab0-7988-8000-c61201e76116'}
TASKS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['t-2a1f5b1683', 't-427b025a79', 't-88b1a1a9da']
CART = {'hold_item', 'HoldToBasket', 'stash_to_basket', 'summary_my_items', 'SummaryMyItems'}
END = {'order_item', 'pass_request', 'TaskWrapUp', 'order_end'}
MSG = {'ask_shopper', 'BuyerSay', 'message'}
def items(agent):
    p = json.load(gzip.open(f'{RACE}/{agent}/problems.json.gz'))
    b = p.get('body', p)
    for g in b['generated_results']:
        for it in g['items']['items']:
            yield it
def fb(eid):
    f = f'{RAW}/feedback/{eid[:2]}/{eid}.json.gz'
    d = json.load(gzip.open(f))
    return d.get('body', d)
def j(x, n=700):
    s = json.dumps(x, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + '...'
for name, agent in AG.items():
    for it in items(agent):
        if it['item_id'] not in TASKS:
            continue
        b = fb(it['episode_result_id'])
        steps = b.get('interaction') or []
        print('=' * 100)
        print(name, it['item_id'], it['validator_hotkey'][:6], it['verdict_status'], it.get('family'), 'steps', len(steps), 'step_count', b.get('step_count'), 'tool_calls', b.get('tool_call_count'))
        print('  end_reason', j(b.get('end_reason')), 'termination', j(b.get('termination_code')), 'failure', j(b.get('failure_category')))
        print('  issues', j(b.get('observable_issues'), 600))
        print('  diag', j(b.get('diagnostics_state'), 600))
        print('  query', j(b.get('query'), 1500))
        cart_writes_before_first_end = 0; first_end = None
        for i, s in enumerate(steps):
            for c in s.get('calls') or []:
                t = c.get('tool_name')
                if t in END and first_end is None:
                    first_end = i + 1
                if t in CART and first_end is None and t not in ('summary_my_items', 'SummaryMyItems'):
                    cart_writes_before_first_end += 1
                if t in CART or t in END or t in MSG:
                    print(f'  [{i+1}] {t} {j(c.get("args"), 400)}')
                    print(f'       -> {j(c.get("observation"), 700)}')
            if s.get('shopper_message'):
                print(f'  [{i+1}] SHOPPER: {j(s.get("shopper_message"), 400)}')
        print('  first end call at step', first_end, 'cart writes before it', cart_writes_before_first_end)
