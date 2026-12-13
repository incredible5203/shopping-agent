"""Parse a public race harvest into one structured record per run (every agent in the field), cached as JSONL.gz.

Read-only over the harvest; nothing downloaded is executed. Roles are assigned per tool name (each race has three
worlds with their own tool names); the table ROLE below was built from a full scan of races 50, 51 and 52.

Per run: agent, task, validator, world, passed, failure category, termination code, step count, and an event list:
  search  {q: query identity (non-page args), page: page arg present, ids: listing ids shown}
  compare {ids}
  open    {ids}
  msg     {text, reply}
  cart    {lines: [[id, qty], ...] full cart after the call, or None; kind: set/view}
  order   {refusal: [...] or [], last: is the episode's last call}
  decline {note, refusal, last}
Each event also carries notes: injected world notes (lists of strings under a non-tool key) in its observation.
Final order: the cart state reconstructed from full-cart observations, whole-selection arguments and single-line
updates, in call order.

Usage: python3 -I load.py RAW_DIR OUT.jsonl.gz
"""
import gzip
import json
import os
import re
import sys

ROLE = {
    # race 50
    'hunt_items': 'search', 'itemsSeek': 'search', 'hunt': 'search',
    'match_up_items': 'compare', 'optionsLineUp': 'compare',
    'inspectOffer': 'open', 'offerRead': 'open', 'examine_offer': 'open',
    'message': 'msg', 'userSay': 'msg', 'say': 'msg',
    'stashToCart': 'cart_set', 'addToCart': 'cart_set', 'set_selection': 'cart_set',
    'listBag': 'cart_view', 'bagItems': 'cart_view', 'my_items_summary': 'cart_view',
    'finalizeOrder': 'order', 'finalize_order': 'order', 'finalizeNow': 'order',
    'abstainOrder': 'decline', 'orderStandDown': 'decline', 'refuse': 'decline',
    # race 51
    'queryItems': 'search', 'SearchListings': 'search', 'ExploreShelf': 'search',
    'listingsLineUp': 'compare',
    'read': 'open', 'TechnicalData': 'open', 'itemInspect': 'open', 'DescribeItem': 'open',
    'MessageBuyer': 'msg', 'sayBuyer': 'msg', 'buyerMessage': 'msg',
    'selectionAdd': 'cart_set', 'setToCart': 'cart_set', 'HoldSelection': 'cart_set',
    'bagList': 'cart_view', 'itemsBag': 'cart_view', 'MyItemsSummary': 'cart_view',
    'buyItem': 'order', 'buy': 'order', 'OrderItem': 'order',
    'RefuseNow': 'decline', 'refuseNow': 'decline', 'passOrder': 'decline',
    # race 52
    'ItemsQuery': 'search', 'listings_query': 'search', 'query_listings': 'search', 'sift_inventory': 'search',
    'shelf_narrow': 'search',
    'OptionsLineUp': 'compare',
    'item_examine': 'open', 'DataFullSpecs': 'open', 'show_item': 'open', 'ItemDescribe': 'open',
    'ask_shopper': 'msg', 'BuyerSay': 'msg',
    'stash_to_basket': 'cart_set', 'hold_item': 'cart_set', 'HoldToBasket': 'cart_set',
    'summary_my_items': 'cart_view', 'SummaryMyItems': 'cart_view',
    'order_item': 'order', 'pass_request': 'decline',
    'TaskWrapUp': 'mode', 'order_end': 'mode',
}
ORDER_MODE = re.compile(r'^(commit|checkout)$', re.I)
PID = re.compile(r'p-[0-9a-f]{12}')
PIDF = re.compile(r'^p-[0-9a-f]{12}$')
PAGE = re.compile(r'page|marker|row|token|after|start|resume|continue', re.I)
QTY_KEYS = ('amount_total', 'item_count', 'count', 'qty_total', 'pieces', 'number', 'line_count', 'item_pieces',
            'units_total', 'itemQty', 'lineNumber', 'item_amount', 'volume', 'NumberNeeded', 'QtyWanted', 'itemNumber',
            'units')
STD_KEYS = {'value', 'refusal', 'observation'}


def unwrap(obs):
    """(tool result, injected notes, refusal) of one observation."""
    notes, refusal = [], []
    if not isinstance(obs, dict):
        return obs, notes, refusal
    if 'refusal' in obs and isinstance(obs['refusal'], list):
        refusal = [str(x) for x in obs['refusal']]
    inner = obs
    # injected notes: a list of plain strings (not listing records) under a key; the tool's own result may be nested
    for k, v in obs.items():
        if k == 'refusal':
            continue
        if isinstance(v, list) and v and all(isinstance(x, str) for x in v) and not any(PID.search(x) for x in v):
            notes += [str(x) for x in v]
    dict_vals = [v for k, v in obs.items() if isinstance(v, dict)]
    if (notes or refusal) and len(dict_vals) == 1 and len(obs) <= 3:
        inner = dict_vals[0]
        r2, n2, f2 = unwrap(inner)
        inner, notes, refusal = r2, notes + n2, refusal + f2
    return inner, notes, refusal


def lines_of(rows):
    """[(id, qty)] from a list of dict rows that each carry one listing id and a known quantity key."""
    out = []
    for row in rows:
        if not isinstance(row, dict):
            return None
        ids = [v for v in row.values() if isinstance(v, str) and PIDF.match(v)]
        q = None
        for k in QTY_KEYS:
            if k in row and isinstance(row[k], int) and not isinstance(row[k], bool):
                if k == 'item_amount' and 'line_count' in row:
                    continue
                q = row[k]
                break
        if len(ids) != 1 or q is None:
            return None
        out.append((ids[0], q))
    return out


def cart_in_obs(res):
    """Full cart [(id, qty)] if the tool result lists one, else None."""
    if not isinstance(res, dict):
        return None
    for k, v in res.items():
        if isinstance(v, list) and k not in ('page_found_items', 'records', 'entries', 'search_rows', 'page_hits', 'page_items'):
            if not v and re.search(r'basket|bag|selection|trolley|cart|contents|lines', k, re.I):
                return []
            if v and all(isinstance(x, dict) for x in v) and all(len(x) <= 6 for x in v):
                got = lines_of(v)
                if got is not None:
                    return got
    return None


def single_update(res):
    if isinstance(res, dict) and 'id' in res and 'count' in res and len(res) == 2 and PIDF.match(str(res['id'])):
        return (res['id'], res['count'])
    return None


def search_q(args):
    keep = {k: v for k, v in sorted((args or {}).items()) if not PAGE.search(k)}
    return json.dumps(keep, sort_keys=True)


def parse(body, meta):
    ev = []
    cart = {}
    seen, opened, carted = set(), set(), set()
    calls = [(step, c) for step in body.get('interaction') or [] for c in step.get('calls') or []]
    for n, (step, call) in enumerate(calls):
        tool = str(call.get('tool_name'))
        args = call.get('args') or {}
        obs = call.get('observation')
        res, notes, refusal = unwrap(obs)
        role = ROLE.get(tool, 'other')
        if role == 'mode':
            mode = str(args.get('LookupUsing') or args.get('lookup_using') or '')
            role = 'order' if ORDER_MODE.match(mode) else 'decline'
        e = {'s': step.get('step_index'), 'role': role, 'tool': tool}
        if notes:
            e['notes'] = notes
        shown = set(PID.findall(json.dumps(res))) if role in ('search', 'compare', 'open') else set()
        if role == 'search':
            e['q'] = search_q(args)
            e['page'] = any(PAGE.search(k) for k in args)
            e['ids'] = sorted(shown)
            seen |= shown
        elif role in ('compare', 'open'):
            e['ids'] = sorted(set(PID.findall(json.dumps(args))))
            seen |= shown
            if role == 'open':
                opened |= set(e['ids'])
            e['err'] = not shown
        elif role == 'msg':
            e['text'] = ' '.join(str(v) for v in args.values() if isinstance(v, str))
            reply = step.get('shopper_message')
            if reply is None and isinstance(res, dict) and isinstance(res.get('value'), str):
                reply = res['value']
            e['reply'] = str(reply) if reply is not None else None
        elif role in ('cart_set', 'cart_view'):
            got = cart_in_obs(res)
            if got is None and role == 'cart_set':
                upd = single_update(res)
                if upd:
                    cart[upd[0]] = upd[1]
                    got = sorted(cart.items())
                else:
                    rows = None
                    for v in args.values():
                        if isinstance(v, list):
                            rows = lines_of(v)
                    if rows is None and any(isinstance(v, str) and PIDF.match(v) for v in args.values()):
                        rows = lines_of([args])
                        if rows is not None:  # single-line call without a full-cart echo: update that line
                            cart[rows[0][0]] = rows[0][1]
                            got = sorted(cart.items())
                            rows = None
                    ok = isinstance(res, dict) and any(v is True for v in res.values())
                    if rows is not None and ok:
                        got = rows
            if got is not None:
                cart = {i: q for i, q in got}
                carted |= {i for i, q in got if q > 0}
                e['lines'] = sorted([i, q] for i, q in cart.items() if q > 0)
            else:
                e['lines'] = None
            e['kind'] = role[5:]
            e['role'] = 'cart'
            e['args_ids'] = sorted(set(PID.findall(json.dumps(args))))
        elif role in ('order', 'decline'):
            e['refusal'] = refusal
            e['last'] = n == len(calls) - 1
            if role == 'decline':
                e['note'] = ' '.join(str(v) for k, v in args.items() if isinstance(v, str) and not re.match(r'(?i)lookup', k))
        else:
            e['args'] = json.dumps(args)[:200]
        ev.append(e)
    rec = dict(meta)
    rec.update({'task': body['task_id'], 'world': body.get('family'), 'passed': bool(body.get('passed')),
                'cat': body.get('failure_category') or ('correct' if body.get('passed') else None),
                'term': body.get('termination_code'), 'end': body.get('end_reason'), 'steps': body.get('step_count'),
                'issues': [str(x)[:200] for x in body.get('observable_issues') or []],
                'ev': ev, 'seen': sorted(seen), 'opened': sorted(opened), 'carted': sorted(carted),
                'order': sorted([i, q] for i, q in cart.items() if q > 0)})
    return rec


def main():
    raw, out = sys.argv[1], sys.argv[2]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    n = missing = 0
    with gzip.open(out, 'wt') as fh:
        for a in sel:
            p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
            if not os.path.exists(p):
                continue
            doc = json.load(gzip.open(p))
            for g in (doc.get('body') or {}).get('generated_results') or []:
                for it in (g.get('items') or {}).get('items') or []:
                    eid = it.get('episode_result_id')
                    meta = {'agent': a['agent_name'], 'ver': a['agent_version_id'], 'val': it['validator_hotkey'],
                            'eid': eid, 'verdict': it.get('verdict_status'), 'item_steps': it.get('step_count')}
                    fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                    if not fp or not os.path.exists(fp):
                        missing += 1
                        rec = dict(meta)
                        rec.update({'task': it['item_id'], 'passed': it.get('verdict_status') == 'passed', 'nofb': True})
                        fh.write(json.dumps(rec) + '\n')
                        continue
                    body = json.load(gzip.open(fp))['body']
                    fh.write(json.dumps(parse(body, meta)) + '\n')
                    n += 1
    print(f'{raw}: runs with feedback {n}, without {missing}')


if __name__ == '__main__':
    main()
