"""Compact cache of race-49/50 episodes (read-only on the harvest).
Per episode: agent, run index, validator, task, family, passed, category, termination, steps, events.
Event: (step_index, tool, role, argtext, shopper_reply, error_code, obs_small)
obs_small kept only for cart/cart-view/buy/refuse calls (truncated JSON)."""
import json, gzip, os, pickle, sys
ROLES = {
 'message': {'say','userSay','message','shopperSay','UserAsk','MessageUser'},
 'cart': {'stashToCart','addToCart','set_selection','StashItem','stashToBasket','AddToCart'},
 'view': {'listBag','bagItems','my_items_summary','BagList','ItemsBag','summaryBag'},
 'buy': {'finalizeOrder','finalize_order','finalizeNow','CheckoutNow','BuySelection','orderNow'},
 'refuse': {'abstainOrder','orderStandDown','refuse','standDownNow','Refuse','PassOrder'},
 'search': {'hunt_items','itemsSeek','hunt','SearchListings','itemsQuery','ItemsHunt'},
 'open': {'inspectOffer','offerRead','examine_offer','itemRead','DataProperties','ExaminePage','ItemInspect'},
 'compare': {'match_up_items','optionsLineUp','WeighItems','RangeScreen'},
}
ROLE = {t: r for r, ts in ROLES.items() for t in ts}
def argtext(args):
    out = []
    def walk(x):
        if isinstance(x, str): out.append(x)
        elif isinstance(x, dict):
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(args or {})
    return ' '.join(out)
def load(raw):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    eps = []
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        for run_i, g in enumerate(doc.get('generated_results') or []):
            for it in g['items']['items']:
                eid = it.get('episode_result_id')
                p = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                if not p or not os.path.exists(p):
                    eps.append({'agent': a['agent_name'], 'run': run_i, 'task': it['item_id'], 'passed': it['verdict_status']=='passed', 'missing': True}); continue
                b = json.load(gzip.open(p))['body']
                ev = []
                for st in b.get('interaction') or []:
                    for c in st.get('calls') or []:
                        role = ROLE.get(c['tool_name'], 'other')
                        obs = None
                        if role in ('cart','view','buy','refuse'):
                            obs = json.dumps(c.get('observation'))[:1500]
                        ev.append((st['step_index'], c['tool_name'], role, argtext(c.get('args')),
                                   st.get('shopper_message') if role == 'message' else None, c.get('error_code'), obs,
                                   json.dumps(c.get('args'))[:600] if role in ('cart','buy','refuse') else None))
                eps.append({'agent': a['agent_name'], 'aid': a['agent_version_id'], 'run': run_i,
                            'validator': g['identity']['validator_hotkey'], 'task': b['task_id'], 'family': b.get('family'),
                            'passed': bool(b['passed']), 'cat': b.get('failure_category'), 'term': b.get('termination_code'),
                            'steps': b.get('step_count'), 'ev': ev, 'missing': False})
    return eps
if __name__ == '__main__':
    raw, out = sys.argv[1], sys.argv[2]
    eps = load(raw)
    pickle.dump(eps, open(out, 'wb'))
    print(len(eps), sum(e['missing'] for e in eps))
