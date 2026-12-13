# Race 52, train (v13) and sasu_v8: shopper messages sent after the last successful cart write and at or before the
# finishing call; plus, for runs with no cart write, messages after the last search/open call before the finishing call.
import json, gzip, glob, collections, re, sys
RAW = '/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
CART = {'hold_item', 'HoldToBasket', 'stash_to_basket'}
MSG = {'ask_shopper', 'BuyerSay', 'message'}
END = {'order_item', 'pass_request', 'TaskWrapUp', 'order_end'}
LOOK = {'query_listings', 'sift_inventory', 'match_up_items', 'show_item', 'ItemsQuery', 'DataFullSpecs', 'ItemDescribe',
        'OptionsLineUp', 'listings_query', 'shelf_narrow', 'item_examine'}
WRAP = {('busabe', 'mupi'), ('fobudu', 'lozo'), ('pito', 'fuba')}
def unwrap(obs):
    if isinstance(obs, dict) and len(obs) == 2:
        for pk, nk in WRAP:
            if pk in obs and nk in obs:
                return obs[pk]
        if set(obs) == {'observation', 'refusal'}:
            return obs['observation']
    return obs
def is_err(obs):
    if not isinstance(obs, dict) or not obs:
        return True
    ks = set(obs)
    return bool(ks & {'error', 'fault_text', 'complaint'})
def cart_ok(tool, args, obs):
    obs = unwrap(obs)
    if is_err(obs):
        return False
    if tool == 'HoldToBasket':
        return obs.get('was_fine') is True
    return True
def text_of(args):
    return ' '.join(str(v) for v in (args or {}).values() if isinstance(v, str))
def kind_of(msg):
    m = msg.strip()
    if re.search(r'\bwhat\b[^?]*\b(would you like|do you (want|prefer|need))', m, re.I) or re.search(r'\bwhich\b[^?]*\?', m, re.I):
        return 'question'
    if '?' in m:
        return 'other-question'
    return 'statement'
sel = json.load(open(RAW + '/race-selection.json'))['agents']
rows = []
for a in sel:
    if a['agent_name'] not in ('train', 'sasu_v8'):
        continue
    doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            eid = it['episode_result_id']
            b = json.load(gzip.open(glob.glob(f"{RAW}/feedback/{eid[:2]}/{eid}.json.gz")[0]))['body']
            calls = []
            for st in b['interaction']:
                cs = st.get('calls') or []
                for c in cs:
                    calls.append(dict(step=st['step_index'], tool=c['tool_name'], args=c.get('args') or {}, obs=c.get('observation'),
                                      reply=st.get('shopper_message') if c['tool_name'] in MSG else None))
            last_cart = max([i for i, c in enumerate(calls) if c['tool'] in CART and cart_ok(c['tool'], c['args'], c['obs'])] or [-1])
            ends = [i for i, c in enumerate(calls) if c['tool'] in END]
            fin = ends[-1] if ends else len(calls)
            last_look = max([i for i, c in enumerate(calls[:fin]) if c['tool'] in LOOK] or [-1])
            msgs = [(i, c) for i, c in enumerate(calls) if c['tool'] in MSG]
            after_cart = [(i, c) for i, c in msgs if last_cart >= 0 and last_cart < i <= fin]
            no_cart_tail = [(i, c) for i, c in msgs if last_cart < 0 and last_look < i <= fin]
            fin_args = calls[fin]['args'] if fin < len(calls) else None
            rows.append(dict(agent=a['agent_name'], task=b['task_id'], family=b['family'], validator=it['validator_hotkey'][:6],
                             passed=bool(b.get('passed')), cat=b.get('failure_category'), term=b.get('termination_code'),
                             n_msgs=len(msgs), last_cart=last_cart, fin=fin, n_calls=len(calls), fin_tool=calls[fin]['tool'] if fin < len(calls) else None,
                             fin_args=fin_args, n_end_ends=len(ends),
                             end_msgs=[(c['step'], text_of(c['args'])[:200], kind_of(text_of(c['args'])), str(c['reply'])[:120]) for i, c in after_cart],
                             tail_msgs=[(c['step'], text_of(c['args'])[:200], kind_of(text_of(c['args'])), str(c['reply'])[:120]) for i, c in no_cart_tail]))
json.dump(rows, open('/tmp/claude-1001/s/316611170844/scratchpad/v15wf/smoke/out/r52_end_msgs.json', 'w'), indent=1)
for ag in ('train', 'sasu_v8'):
    R = [r for r in rows if r['agent'] == ag]
    E = [r for r in R if r['end_msgs']]
    T = [r for r in R if r['tail_msgs']]
    print(f'== {ag}: runs {len(R)}; runs with a message after the last cart write (<= finishing call): {len(E)} '
          f'(messages {sum(len(r["end_msgs"]) for r in E)}; passed {sum(r["passed"] for r in E)}); '
          f'no-cart runs with a message after the last search/open: {len(T)} (passed {sum(r["passed"] for r in T)})')
    kinds = collections.Counter(k for r in E for _, _, k, _ in r['end_msgs'])
    print('   kinds of after-cart messages:', dict(kinds))
    cats = collections.Counter((r['passed'], r['cat']) for r in E)
    print('   grading of those runs:', dict(cats))
    for r in E + T:
        for s, t, k, rep in r['end_msgs'] + r['tail_msgs']:
            print(f"   {r['family'][:6]} {r['task']} {r['validator']} {'PASS' if r['passed'] else 'fail'} {str(r['cat'])[:26]:26s} step {s} [{k}] {t[:110]!r} -> {rep[:70]!r}")
