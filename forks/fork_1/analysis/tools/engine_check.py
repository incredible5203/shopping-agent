"""Offline check of the R5 evidence engine against released qualifying outcomes.

Feeds every released observation of an episode into the agent's own Shelf,
builds the task's visible requirements from the public goal specs, and asks
the agent's Assessor whether the purchased listing is eligible. Model calls
are disabled: binding falls back to exact/spelling keys and value judgement
to the deterministic rules, so this checks the deterministic engine only.

Usage: python3 -I engine_check.py AGENT_PATH [--detail]
"""
import collections
import importlib.util
import json
import re
import sys

S = '/tmp/claude-1001/s/316611170844'
sys.path.insert(0, S + '/scratchpad/stub')
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as r  # noqa: E402

spec_ = importlib.util.spec_from_file_location('agent', sys.argv[1])
a = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(a)
DETAIL = '--detail' in sys.argv

goals = {t['task_id']: t['goal_text'] for t in json.load(open(S + '/venus-problems/v10q.json'))['qualifying_tasks']}


def bought(fb):
    last = None
    for st in fb.get('interaction') or []:
        for c in st.get('calls') or []:
            o = c.get('observation')
            if isinstance(o, dict):
                for k, v in o.items():
                    if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) and any(any(re.search(r'qty|units|count|how_many|held', kk) for kk in x) for x in v):
                        last = [x.get('id') or x.get('item_id_code') or x.get('item_product_id') for x in v]
                    elif isinstance(v, list) and not v and re.search(r'line|selection|content', k):
                        last = []
    return [i for i in (last or []) if i]


def need_of(c):
    op = {'ge': 'min', 'le': 'max'}.get(c['op'], c['op'])
    value = c['value']
    if op in ('min', 'max'):
        found = a.figures(value)
        value = a.number(value) if a.number(value) is not None else (found[0][0] if found else value)
    return a.Need(c['field'].replace('_', ' '), op, value, c.get('unit') or '', c.get('quote') or '')


def episode_for(task, observations):
    spec = r.GOAL_SPECS[task]
    goal = goals.get(task, '')
    ep = a.Episode({'environment': {'policy_view': {'query': goal, 'tools': [], 'max_steps': 40}}})
    ep.gateway.no_credit = True
    ep.kit.roles = {'detail': 'detail', 'search': 'search'}
    named = all(any(a.alike(w, x) for x in a.words(goal)) for w in a.keyform(spec['aisle']).split())
    ep.brief.items = [a.Item(spec['kind'], spec['aisle'] if named else '', 1, [need_of(c) for c in spec['constraints']])]
    ep.brief.budget = spec.get('budget')
    ep.brief.pick = 'cheapest' if spec.get('cheapest') else 'any'
    for n, obs in enumerate(observations, 1):
        ep.shelf.absorb(obs, n, True)
    return ep


rows = []
for label, path in (('cruz', S + '/cruz/feedback-problems.json'), ('venus', S + '/venus-problems/feedback-v10q.json')):
    for key, rr in json.load(open(path)).items():
        fb = rr.get('feedback') or {}
        observations = [c.get('observation') for st in fb.get('interaction') or [] for c in st.get('calls') or []]
        ep = episode_for(rr['item'], observations)
        outcome = 'passed' if fb.get('passed') or (fb.get('failure_category') is None and fb.get('termination_code') == 'placed_order') else (fb.get('failure_category') or fb.get('termination_code') or 'failed')
        cart = bought(fb) if fb.get('termination_code') == 'placed_order' else []
        eligible_seen = [l.ident for l in ep.candidates(1) if ep.assessor.standing(l, 1)[0] == 'eligible']
        if not cart:
            rows.append((label, rr['item'], outcome, 'declined', None, [], eligible_seen))
            continue
        listing = ep.shelf.listings.get(cart[0])
        if listing is None:
            rows.append((label, rr['item'], outcome, 'bought-unknown', None, [], eligible_seen))
            continue
        state, reasons, cells = ep.assessor.standing(listing, 1)
        if state == 'weak':
            state = 'weak+proven' if ep.proven_choice(1, listing.ident) is not None else 'weak-only'
        rows.append((label, rr['item'], outcome, 'bought', state, reasons, eligible_seen))

table = collections.Counter()
for label, task, outcome, end, state, reasons, seen in rows:
    table[(end, 'passed' if outcome == 'passed' else 'failed', state)] += 1
for k in sorted(table, key=str):
    print(k, table[k])
print()
for label, task, outcome, end, state, reasons, seen in sorted(rows, key=str):
    surprising = (end == 'bought' and outcome == 'passed' and state != 'eligible') or (end == 'bought' and outcome != 'passed' and state == 'eligible')
    if surprising or (DETAIL and end != 'bought'):
        print('CHECK' if surprising else 'DECL ', label, task, outcome, end, state, reasons[:4], 'eligible seen:', seen[:3])
