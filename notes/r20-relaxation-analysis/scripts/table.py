import sys, json, re, types, importlib.util, statistics
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from load import *
from bought import REC
from matchers import prov, x0_strict, SPEC
from stats import ep_stats
from chains import chains
for _n in ["src", "src.agent", "src.agent.proxy_client"]: sys.modules[_n] = types.ModuleType(_n)
sys.modules["src.agent.proxy_client"].ProxyClient = object
spec = importlib.util.spec_from_file_location('x0agent', '/work/_tensor/oro/private/oro/implementations/mixed_adaptive/agent.py')
m = importlib.util.module_from_spec(spec); sys.modules['x0agent'] = m; spec.loader.exec_module(m)
G = goals()
x0 = load_dir(X0DIR); xrun = run_of(None, X0DIR + 'problems.json')
RUNS = {'06b19439': 'A', '06b1943a': 'B'}
NEEDRE = re.compile(r"only accept|locked to|stays fixed|ruled out everything but|or I'm not interested|settled|fixed at|closed, with", re.I)
def ge_check(facts, field, value):
    import re as _re
    n = float(_re.findall(r'[0-9.]+', value)[0]); unit = _re.sub(r'[^a-z]', '', value.lower())
    vals = [v for k, v in (facts or {}).items() if ' '.join(_re.findall(r'[a-z0-9]+', k.replace('_',' ').lower())) == field]
    if len(set(vals)) != 1: return None
    m_ = _re.match(r'\s*([0-9.]+)\s*([a-z]+)', str(vals[0]).lower())
    if not m_ or m_.group(2).rstrip('es') != unit.rstrip('es'): return None
    return float(m_.group(1)) >= n
def membership(aisle, kind, goal):
    if m._kind_fold(aisle) == m._kind_fold(kind, aisle): return 'fold'
    if m._label(aisle) in m._request_ranges(goal) and m._kind_words(kind) <= m._kind_words(aisle): return 'range'
    return 'unproven'
def chain_ids(e, q):
    out = set()
    for st_, c in calls(e):
        if c['tool_name'] == 'find_goods' and c['args'].get('free_search_for') == q:
            out |= {l['id'] for l in (c['observation'] or {}).get('listings_set') or []}
    return out
rows = []
for e in sorted(x0, key=lambda e: (e['task_id'], RUNS[xrun[e['episode_result_id']][:8]])):
    t = e['task_id']; s = SPEC[t]
    st, seen, opened, replies = ep_stats(e)
    ch = chains(e)
    acc = s.get('accepted', [])
    acc_seen = any(a in seen for a in acc); acc_opened = any(a in opened for a in acc)
    need_replies = sum(1 for q, r in replies if NEEDRE.search(str(r)))
    hidden_known = bool(s['hidden'])
    # complete chain containing an accepted listing
    full_scope = False
    for q, r in ch.items():
        if r['complete'] and (r['count'] or 0) > 0:
            ids = chain_ids(e, q)
            if not acc or any(a in ids for a in acc): full_scope = True
    attr = None
    if acc:
        f, op, v = s['req'][0]
        vals = [x0_strict((REC.get(a) or {}).get('facts'), f, op, v) if op != 'ge' else ge_check((REC.get(a) or {}).get('facts'), f, v) for a in acc]
        attr = True if True in vals else (None if None in vals else False)
        pvals = [prov((REC.get(a) or {}).get('facts'), f, op, v) for a in acc]
    memb = membership(s['aisle'], s['kind'], G[t])
    # blockers
    B = []
    if s.get('accepted_decline'):
        target = 'decline'
        if not any(r['complete'] and (r['count'] or 0) > 0 for r in ch.values()) or True:
            B.append('decline proof (complete scope + every listing fails)')
    elif acc:
        target = 'buy'
        if not acc_opened: B.append('correct listing not opened')
        if s['cheapest'] and not full_scope: B.append('cheapest certificate')
        if memb == 'unproven': B.append('membership')
        if attr is not True: B.append('attribute on noisy facts')
    else:
        target = 'unknown'
        if s['cheapest'] and not full_scope: B.append('cheapest certificate')
        if memb == 'unproven': B.append('membership')
    if need_replies: B.append('unresolved shopper condition')
    elif hidden_known: B.append('hidden need not elicited')
    letters = {'find_goods': 'S', 'detail_product': 'D', 'contact_customer': 'Q', 'trolley_contents': 'T'}
    acts = [('P' if c['tool_name'] == 'find_goods' and c['args'].get('token_token') else letters.get(c['tool_name'], '?')) for st_, c in calls(e)]
    last = ''.join(acts[-6:])
    primary = B[0] if B else ('no visible obligation (model budget / schedule)' if target != 'unknown' else 'correct answer unknown')
    rows.append(dict(task=t, run=RUNS[xrun[e['episode_result_id']][:8]], episode_result_id=e['episode_result_id'], steps=e['step_count'], step_limit=38,
                     searches=st['searches'], pages=st['pages'], details=st['details'], trolley_reads=st['trolley'], questions=st['questions'], need_replies=need_replies,
                     largest_result=st['maxcount'], complete_chains=sum(1 for r in ch.values() if r['complete'] and (r['count'] or 0) > 0), cheapest_scope_complete=full_scope,
                     cheapest_goal=s['cheapest'], hidden_need_known=hidden_known, target=target, accepted_seen=acc_seen if acc else None, accepted_opened=acc_opened if acc else None,
                     membership=memb, x0_attribute_on_accepted=attr, blockers=B, primary=primary, last_six_actions=last, action_string=''.join(acts)))
json.dump(rows, open(__import__('os').environ.get('R20_OUT', '.') + '/x0_episodes.json', 'w'), indent=1)
C = collections.Counter(r['primary'] for r in rows); print('primary', C)
A = collections.Counter(b for r in rows for b in r['blockers']); print('any', A)
buy = [r for r in rows if r['target'] == 'buy']
print('buy-target episodes', len(buy), 'accepted seen', sum(r['accepted_seen'] for r in buy), 'opened', sum(r['accepted_opened'] for r in buy))
print('target', collections.Counter(r['target'] for r in rows))
print('membership', collections.Counter((r['task'], r['membership']) for r in rows if r['run']=='A' and r['membership']!='fold'))
print('attr', collections.Counter(r['x0_attribute_on_accepted'] for r in buy))
for r in rows: print(r['task'], r['run'], r['steps'], r['searches'], r['pages'], r['details'], r['trolley_reads'], r['questions'], r['need_replies'], r['largest_result'], r['complete_chains'], r['target'], r['accepted_seen'], r['accepted_opened'], r['membership'], r['x0_attribute_on_accepted'], '|', '; '.join(r['blockers']))
