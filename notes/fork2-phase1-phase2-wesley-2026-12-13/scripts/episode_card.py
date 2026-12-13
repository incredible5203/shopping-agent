"""One episode of a matrix run as a readable card: what the task wanted, what the agent saw and did, how it ended.

From the run folder: the store's record (worlds/), the agent's trace (events/) and the verdict (episodes.jsonl); from
the replica: the goal text, the held-back needs, the accepted listings and their prices. Calls are shown in the
canonical contract, one line each, with the accepted listings marked (*).

usage: python3 -I -B episode_card.py RUN_DIR TASK [--full]
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

PID = re.compile(r'p-[0-9a-f]{12}')


def card(run, task, full=False, out=print):
    store = RW.Store.get()
    t = store.tasks[task]
    labels = t.get('labels') or {}
    acc = {json.loads(k)[0][0] for k, e in (labels.get('orders') or {}).items() if e.get('category') == 'correct' and len(json.loads(k)) == 1}
    price = lambda i: ((store.catalogue.get(i) or {}).get('row') or {}).get('price')
    name = lambda i: str(((store.catalogue.get(i) or {}).get('row') or {}).get('name') or '')[:60]
    ep = next((json.loads(l) for l in open(run + '/episodes.jsonl') if json.loads(l)['task'] == task), {})
    w = json.load(open(f'{run}/worlds/X0-{task}.json'))
    trace = [e for e in json.load(open(f'{run}/events/X0-{task}.json')) if isinstance(e, dict)]
    rules = labels.get('rules') or {}
    out(f"== {os.path.basename(run)} {task}: {ep.get('verdict', {}).get('category')} | {'; '.join(str(d)[:160] for d in ep.get('verdict', {}).get('details', [])[:2])}")
    out(f"   goal: {t['goal_text'][:520]}")
    out(f"   rules: budget {rules.get('budget')}, cheapest {rules.get('cheapest')}, constraints {[(c['field'], c['op'], c['value']) for c in rules.get('constraints') or []]}; decline label {((labels.get('decline') or {}).get('category'))}")
    out(f"   held-back needs: {[(n['field'], n.get('value')) for n in t.get('hidden_needs') or []]}")
    out(f"   accepted listings: {[(i, price(i), name(i)) for i in sorted(acc, key=lambda i: price(i) or 0)]}")
    labelled = {json.loads(k)[0][0]: e.get('category') for k, e in (labels.get('orders') or {}).items() if len(json.loads(k)) == 1}
    msgs = iter(zip(w.get('messages') or [], w.get('replies') or [], w.get('shopper_log') or []))
    shown = set()
    for i, (call, obs) in enumerate(zip(w.get('canonical_calls') or [], w.get('canonical_observations') or []), 1):
        n, a = call.get('name'), call.get('args') or {}
        if n == 'find_goods':
            rows = obs.get('listings_set') or [] if isinstance(obs, dict) else []
            ids = [r.get('id') for r in rows if isinstance(r, dict)]
            new = [x for x in ids if x not in shown]
            shown |= set(ids)
            mark = ' '.join(('*' if x in acc else '') + f"{x[-4:]}@{(r.get('price') if isinstance(r, dict) else '')}" for x, r in zip(ids, rows))
            out(f"   {i:2d} search {a.get('free_search_for')!r} token {a.get('token_token')}: count {obs.get('count_count') if isinstance(obs, dict) else '?'}; rows {len(ids)} (new {len(new)}): {mark[:260]}")
        elif n in ('detail_product', 'contrast_products'):
            ids = PID.findall(json.dumps(a))
            out(f"   {i:2d} open   {' '.join(('*' if x in acc else '') + x[-4:] + '@' + str(price(x)) + ('[' + labelled[x][:9] + ']' if x in labelled else '') for x in ids)}")
            if full:
                for rec in (obs.get('listings_set') if isinstance(obs, dict) and 'listings_set' in obs else [obs]):
                    if isinstance(rec, dict):
                        out(f"         {str(rec.get('id'))[-4:]} facts: {json.dumps(rec.get('facts'))[:300]}")
        elif n == 'contact_customer':
            q, r, log = next(msgs, ('', '', {}))
            out(f"   {i:2d} ask    {str(a.get('note_text'))[:150]!r} -> [{log.get('kind')}] {str(r)[:140]!r}")
        elif n == 'put_quantity':
            x = (PID.findall(json.dumps(a)) or ['?'])[0]
            out(f"   {i:2d} cart   {('*' if x in acc else '') + x[-4:]}@{price(x)} {a.get('verb_type')} {a.get('count_needed')} -> {json.dumps(obs)[:120]}")
        else:
            out(f"   {i:2d} {n} {json.dumps(a)[:160]} -> {json.dumps(obs)[:160]}")
    out(f"   orders {[(l['id'][-4:], price(l['id']), labelled.get(l['id'])) for o in w.get('orders') or [] for l in o['lines']]}; declines {len(w.get('declines') or [])}; steps {len(w.get('calls') or [])}/{w.get('max_steps')}; fallbacks {len(w.get('fallbacks') or [])}+{len(w.get('unrecorded_details') or [])}")
    keep = ('brief', 'plan', 'list_settled', 'rows_judged', 'audit', 'check', 'check_overruled', 'hunt', 'hunt_fits', 'value_search', 'decline_held', 'decline_filled', 'decline_judged_fill', 'decline_bought',
            'proven_order_refused', 'silent_search', 'spend_skip', 'plan_light', 'soft_crash', 'forced_buy', 'filled_empty_cart', 'late_unproven', 'review_unproven', 'heard_ungrounded', 'near_hold', 'gate', 'code_gate', 'dear_review_skipped', 'end')
    for e in trace:
        k = e.get('kind')
        if k in keep:
            body = {kk: v for kk, v in e.items() if kk not in ('kind', 'at')}
            if k == 'brief':
                b = body.get('brief') or {}
                body = {'items': b.get('items'), 'budget': b.get('budget'), 'pick': b.get('pick'), 'in_stock_only': b.get('in_stock_only'), 'process': b.get('process')}
            out(f"      [{k}] {json.dumps(body, ensure_ascii=False)[:(900 if full else 330)]}")
        elif k == 'turn' and e.get('text'):
            out(f"      [turn] {e['text'][:(600 if full else 260)]}")


if __name__ == '__main__':
    card(sys.argv[1].rstrip('/'), sys.argv[2], '--full' in sys.argv)
