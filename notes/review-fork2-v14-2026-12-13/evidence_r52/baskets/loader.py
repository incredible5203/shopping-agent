"""Compact per-run reconstruction of race-52-style bodies (three worlds), cached to runs.pkl.

Per run: agent, task, family, validator, passed, category, termination, steps, and a list of events:
  (step, tool, kind, arg_ids, obs_ids, cart_after or None, err)
kind in search/open/cart/view/msg/end/other. cart_after = whole cart {pid: qty>0} after a successful cart write
(w-8e8a hold_item contents_lines; w-0a1d HoldToBasket FullPicks when was_fine; w-b8a5 stash_to_basket selection),
or the cart shown by a cart view (SummaryMyItems / summary_my_items). Also a world-wide pid -> category map and
pid -> title, and message pairs (step, message, reply).
Usage: python3 -I -B loader.py RAW OUT.pkl
"""
import json, gzip, glob, sys, re, pickle, collections

PID = re.compile(r'p-[0-9a-f]{12}')
SEARCH = {'query_listings', 'sift_inventory', 'ItemsQuery', 'listings_query', 'shelf_narrow'}
OPEN = {'show_item', 'match_up_items', 'DataFullSpecs', 'ItemDescribe', 'OptionsLineUp', 'item_examine'}
CART = {'hold_item', 'HoldToBasket', 'stash_to_basket'}
VIEW = {'SummaryMyItems', 'summary_my_items'}
MSG = {'ask_shopper', 'BuyerSay', 'message'}
END = {'order_item', 'pass_request', 'TaskWrapUp', 'order_end'}
IDK = ('item_product_id', 'item_id', 'ref_ref')
CATK = ('category', 'product_group', 'product_class')
TITK = ('product_name_text', 'title')
ERRK = ({'error'}, {'fault_text'}, {'complaint'})
WRAP = {('busabe', 'mupi'), ('fobudu', 'lozo'), ('pito', 'fuba')}  # (payload key, shopper-note key)


def unwrap(obs):
    """(payload, notes): mid-episode shopper notes ride on a two-key wrapper; refusals on observation/refusal."""
    if isinstance(obs, dict) and len(obs) == 2:
        for pk, nk in WRAP:
            if pk in obs and nk in obs:
                return obs[pk], [str(x) for x in (obs[nk] or [])]
        if set(obs) == {'observation', 'refusal'}:
            return obs['observation'], [str(x) for x in (obs['refusal'] or [])]
    return obs, []


def text_record(s):
    out = {}
    for part in str(s).split(' | '):
        k, sep, v = part.partition(': ')
        if sep:
            out[k.strip()] = v.strip()
    return out


def records(obs):
    """Yield dict records found in an observation."""
    if isinstance(obs, str) and ('item_id:' in obs or 'item_product_id:' in obs):
        yield text_record(obs)
    if isinstance(obs, dict):
        if any(k in obs for k in IDK):
            yield obs
        for k in ('page_items', 'records', 'search_rows', 'value'):
            v = obs.get(k)
            if isinstance(v, list):
                for x in v:
                    if isinstance(x, dict):
                        yield x
                    elif isinstance(x, str):
                        yield text_record(x)
            elif isinstance(v, str) and ('item_id:' in v or 'item_product_id:' in v):
                yield text_record(v)
        if isinstance(obs.get('observation'), dict):
            yield from records(obs['observation'])


def is_err(obs):
    if not isinstance(obs, dict) or not obs:
        return True
    ks = set(obs.keys())
    return any(ks == e or ks >= e for e in ERRK)


def cart_from(tool, args, obs):
    if is_err(obs):
        return None
    if tool == 'hold_item' and isinstance(obs.get('contents_lines'), list):
        return {l['item_product_id']: int(l.get('line_count') or 0) for l in obs['contents_lines'] if int(l.get('line_count') or 0) > 0}
    if tool == 'HoldToBasket' and obs.get('was_fine') is True:
        out = {}
        for p in args.get('FullPicks') or []:
            q = int(p.get('QtyWanted') or 0)
            if q > 0:
                out[p.get('ChosenListingId')] = out.get(p.get('ChosenListingId'), 0) + q
        return out
    if tool in ('stash_to_basket', 'summary_my_items') and isinstance(obs.get('selection'), list):
        return {l['ref_ref']: int(l.get('item_pieces') or 0) for l in obs['selection'] if int(l.get('item_pieces') or 0) > 0}
    if tool == 'SummaryMyItems' and isinstance(obs.get('your_trolley'), list):
        return {l['item_id']: int(l.get('qty_total') or 0) for l in obs['your_trolley'] if int(l.get('qty_total') or 0) > 0}
    return None


def main():
    raw, out = sys.argv[1], sys.argv[2]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    runs, cat, title, price = [], {}, {}, {}
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for g in doc['body']['generated_results']:
            for it in g['items']['items']:
                eid = it['episode_result_id']
                p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if not p:
                    continue
                b = json.load(gzip.open(p[0]))['body']
                ev, pairs = [], []
                for st in b.get('interaction') or []:
                    for c in st.get('calls') or []:
                        t, args, raw_obs = str(c.get('tool_name')), c.get('args') or {}, c.get('observation')
                        obs, notes = unwrap(raw_obs)
                        for r in records(obs):
                            pid = next((r[k] for k in IDK if k in r and PID.fullmatch(str(r[k]))), None)
                            if not pid:
                                continue
                            cv = next((r[k] for k in CATK if r.get(k)), None)
                            if cv:
                                cat.setdefault(pid, cv)
                            tv = next((r[k] for k in TITK if r.get(k)), None)
                            if tv:
                                title.setdefault(pid, tv)
                            for k in ('item_amount', 'price', 'fee'):
                                if r.get(k) not in (None, ''):
                                    price.setdefault(pid, r[k])
                        kind = ('search' if t in SEARCH else 'open' if t in OPEN else 'cart' if t in CART else 'view' if t in VIEW
                                else 'msg' if t in MSG else 'end' if t in END else 'other')
                        aids = PID.findall(json.dumps(args))
                        oids = list(dict.fromkeys(PID.findall(json.dumps(obs))))
                        cart = cart_from(t, args, obs) if kind in ('cart', 'view') else None
                        ev.append((st['step_index'], t, kind, aids, oids, cart, is_err(obs), args if kind in ('cart', 'end', 'msg') else None,
                                   (json.dumps(raw_obs)[:300] if kind in ('end', 'msg') else None), notes, ('refusal' in raw_obs) if isinstance(raw_obs, dict) else False))
                    if st.get('shopper_message'):
                        text = ' '.join(str(v) for c in st.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        pairs.append((st['step_index'], text, str(st['shopper_message'])))
                runs.append({'agent': a['agent_name'], 'aid': a['agent_version_id'], 'task': b['task_id'], 'family': b['family'],
                             'validator': it['validator_hotkey'], 'eid': eid, 'passed': bool(b.get('passed')),
                             'category': b.get('failure_category') or ('correct' if b.get('passed') else None),
                             'term': b.get('termination_code'), 'steps': b.get('step_count'), 'events': ev, 'pairs': pairs,
                             'issues': b.get('observable_issues')})
    pickle.dump({'runs': runs, 'cat': cat, 'title': title, 'price': price}, open(out, 'wb'))
    print('runs', len(runs), 'pids with category', len(cat))


if __name__ == '__main__':
    main()
