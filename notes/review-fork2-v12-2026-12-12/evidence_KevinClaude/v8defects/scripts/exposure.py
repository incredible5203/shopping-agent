"""Race exposure proxies for the v8 defect groups (races 49-51 public feedback; read-only).

M2 approval-like messages (agent asks to place/approve the order) and the replies; refusal/deferral-shaped replies anywhere.
M3 late requirements: requirement-class replies to messages sent after the first cart mutation.
M4 fees: cart views whose stated total differs from sum(price x qty).
M5 partial adds: mutation observations returning a smaller quantity than requested.
M6 numeric stock fields.
M7 quantity > 1 lines in placed orders; per-task modal quantity among passing runs.
M8 several-item ownership: placed carts with 2+ lines of one category; lines with no category seen; extra lines.
M9 immediate re-buy after a checkout note (no view, cart or search call between).
"""
import collections, json, os, re, runpy, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from notes_classify import classify  # noqa
SR = runpy.run_path('/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools/shopper_replies.py', run_name='lib')

ASK = re.compile(r"\b(shall i|should i|may i|can i|ok(ay)? (to|if i)|do you want me to|would you like me to|are you happy for me to|"
                 r"is it ok|good to go|ready (for me )?to)\b[^?]{0,80}\b(order|check ?out|place|purchase|buy|go ahead|proceed|finali[sz]e)\b|"
                 r"\b(approve|approval|confirm)\b[^?]{0,60}\b(order|basket|cart|purchase|pick|choice|selection)\b|"
                 r"\b(before i (order|buy|place|check ?out|purchase))\b", re.I)
HOLD = re.compile(r"^\W*(no|nope|nah)\b(?=\s*[,.!;:]|\s*$|\s+thanks|\s+thank you|\s+way)|\b(don'?t|do not) (order|place|buy|check ?out|purchase)|"
                  r"\b(hold off|cancel|not now|not yet|let me think|i'?ll get back|not sure yet|give me a (minute|moment|sec)|need to check|wait)\b", re.I)
STOCKKEYS = re.compile(r'(in_stock|on_hand|has_stock|orderable|can_buy|stock_ok|available|availability|stock)', re.I)


def text_args(s):
    return ' '.join(str(v) for v in (s['args'] or {}).values() if isinstance(v, str))


def main():
    eps = load()
    G = ['train_v1', 'train_v2', 'sasu_v8', 'field']
    out = collections.defaultdict(collections.Counter)
    ex = collections.defaultdict(list)
    spreads = {}
    for r in '49 50 51'.split():
        runs = [{'task': e['task'], 'pairs': [(s['msg'], s['reply']) for s in e['steps'] if s['reply']]} for e in eps if e['race'] == r]
        spreads[r] = SR['reply_spread'](runs)
    stock_types = collections.defaultdict(collections.Counter)
    fee_rows = collections.Counter()
    fee_ex = []
    partial = collections.Counter()
    partial_ex = []
    qty_mode = collections.defaultdict(collections.Counter)  # (race, task) -> Counter of sorted qty tuples among passing placed runs
    placed_q = {}
    for e in eps:
        g, r = who(e), e['race']
        key = (r, g)
        o = out[key]
        o['runs'] += 1
        first_cart = None
        cats = {}
        prices = {}
        last_view_cart = None
        mutated = False
        asked_approval = False
        late_req = False
        msgs = 0
        for k, s in enumerate(e['steps']):
            role = ROLE.get(s['tool'])
            obs = s['obs']
            if role in ('view', 'search'):
                txt = json.dumps(obs) if not isinstance(obs, str) else obs
                for m in re.finditer(r'id: (p-[0-9a-f]{12}) \|(.*?)(?=", "id: |"\]|$)', txt):
                    cm = re.search(r'\| (?:category|area|item_section|catalog_area|department|aisle|shelf): ([^|]*)', m.group(2))
                    if cm and cm.group(1).strip() not in ('None', ''):
                        cats.setdefault(m.group(1), cm.group(1).strip())
                    sm = re.search(r'\| (in_stock|on_hand|has_stock|orderable|can_buy|stock_ok|available): ([^|]*)', m.group(2))
                    if sm:
                        v = sm.group(2).strip()
                        stock_types[r][(sm.group(1), 'bool' if v in ('True', 'False') else ('int' if re.fullmatch(r'-?\d+', v) else 'other:' + v[:12]))] += 1
                if isinstance(obs, dict):
                    pid = next((v for v in obs.values() if isinstance(v, str) and ID.fullmatch(v)), None)
                    for kk, v in obs.items():
                        if pid and re.fullmatch(r'(category|area|item_section|catalog_area|department)', kk) and v:
                            cats.setdefault(pid, str(v))
                        if STOCKKEYS.fullmatch(kk):
                            stock_types[r][(kk, 'bool' if isinstance(v, bool) else ('int' if isinstance(v, int) else type(v).__name__))] += 1
            if role == 'message':
                msgs += 1
                txt = text_args(s) or str(s['msg'] or '')
                reply = str(s['reply'] or '')
                if ASK.search(txt):
                    asked_approval = True
                    o['approval_msgs'] += 1
                    if first_cart is not None:
                        o['approval_msgs_after_cart'] += 1
                    cls, _ = SR['reply_class'](reply, spreads[r], [])
                    o['approval_reply_' + cls] += 1
                    if len(ex[('approval', g)]) < 8:
                        ex[('approval', g)].append((r, e['task'], txt[:120], reply[:120], e['cat']))
                if HOLD.search(reply):
                    o['hold_shaped_replies'] += 1
                    if len(ex[('hold', g)]) < 6:
                        ex[('hold', g)].append((r, e['task'], txt[:100], reply[:140]))
                if first_cart is not None and reply:
                    cls, props = SR['reply_class'](reply, spreads[r], [])
                    if cls == 'requirement':
                        late_req = True
                        o['late_requirement_replies'] += 1
            if role == 'cart':
                if first_cart is None:
                    first_cart = k
                mutated = True
                req, mode = add_args(s['tool'], s['args'])
                if isinstance(obs, dict):
                    got = {}
                    parsed = cart_lines(obs)
                    if parsed:
                        got = {l[0]: l[1] for l in parsed[0] if l and l[0]}
                    elif 'count' in obs or 'item_amount' in obs or 'count_total' in obs:
                        pid = next((v for v in obs.values() if isinstance(v, str) and ID.fullmatch(v)), None)
                        q = as_num(obs.get('count', obs.get('item_amount', obs.get('count_total'))))
                        if pid:
                            got = {pid: q}
                    for lid, q in req:
                        if lid in got and q is not None and got[lid] is not None and mode != 'remove':
                            o['mut_with_qty'] += 1
                            if s['tool'] in ('AddToCart', 'addToCart') and mode == 'add':
                                continue  # additive: returned count is absolute; not comparable without prior state
                            if got[lid] < q:
                                partial[(r, s['tool'])] += 1
                                if len(partial_ex) < 10:
                                    partial_ex.append((r, g, e['task'], s['tool'], s['args'], obs))
            if role == 'cartview' and isinstance(obs, dict):
                parsed = cart_lines(obs)
                if parsed:
                    lines, total, tkey = parsed
                    last_view_cart = lines
                    mutated = False
                    if total is not None and lines and all(l and l[2] is not None for l in lines):
                        sm = sum(l[2] * (l[1] if l[1] is not None else 1) for l in lines)
                        fee_rows[(r, s['tool'], 'match' if abs(sm - total) < 0.51 else 'DIFF')] += 1
                        if abs(sm - total) >= 0.51 and len(fee_ex) < 10:
                            fee_ex.append((r, g, e['task'], s['tool'], total, sm, obs))
            if role == 'buy' and s['notes']:
                # M9: what comes next?
                nxt = next((t for t in e['steps'][k + 1:]), None)
                if nxt is not None:
                    nrole = ROLE.get(nxt['tool'])
                    o['note_then_' + str(nrole)] += 1
                    if nrole == 'buy':
                        o['note_then_buy_' + ('ok' if not nxt['notes'] else 'note')] += 1
                        if not nxt['notes'] and nxt['refusal'] is False:
                            o['immediate_rebuy_placed'] += 1
                            o['immediate_rebuy_placed_passed'] += e['passed']
                            o['immediate_rebuy_' + '+'.join(sorted({c for n in s['notes'] for c in classify(n)}))] += 1
        if asked_approval:
            o['runs_with_approval_msg'] += 1
            o['runs_with_approval_msg_' + str(e['cat'])] += 1
        if late_req:
            o['runs_with_late_requirement'] += 1
            o['runs_with_late_requirement_passed'] += e['passed']
        o['msgs'] += msgs
        if e['term'] == 'placed_order' and last_view_cart is not None and not mutated:
            lines = [l for l in last_view_cart if l and l[0]]
            qs = tuple(sorted(int(l[1]) if l[1] is not None else 1 for l in lines))
            placed_q[(r, e['task'], e['version'], e['validator'])] = (g, qs, e['passed'], lines)
            if e['passed']:
                qty_mode[(r, e['task'])][qs] += 1
            o['placed_viewed'] += 1
            if any(q > 1 for q in qs):
                o['placed_qty_gt1'] += 1
                o['placed_qty_gt1_passed'] += e['passed']
            if len(lines) >= 2:
                o['placed_multi'] += 1
                lc = [cats.get(l[0]) for l in lines]
                if any(c is None for c in lc):
                    o['placed_multi_line_no_category'] += 1
                known = [c for c in lc if c]
                if len(known) != len(set(known)):
                    o['placed_multi_shared_category'] += 1
                    o['placed_multi_shared_category_passed'] += e['passed']
        elif e['term'] == 'placed_order':
            o['placed_unviewed'] += 1
    # quantity agreement with passing runs
    agree = collections.defaultdict(collections.Counter)
    for (r, t, v, val), (g, qs, passed, lines) in placed_q.items():
        mode = qty_mode[(r, t)].most_common(1)
        if not mode:
            continue
        mq = mode[0][0]
        task_has_qty = any(q > 1 for q in mq)
        a = agree[(r, g)]
        a['placed_on_tasks_with_passing_mode'] += 1
        if task_has_qty:
            a['task_qty_gt1'] += 1
            a['task_qty_gt1_match'] += (qs == mq)
            a['task_qty_gt1_passed'] += passed
        if len(qs) == len(mq) and qs != mq:
            a['same_lines_diff_qty'] += 1
            a['same_lines_diff_qty_passed'] += passed
    # print
    for r in '49 50 51'.split():
        print(f'== race {r}')
        for g in G:
            o = out[(r, g)]
            if not o['runs']:
                continue
            keys = sorted(k for k in o if k != 'runs')
            print(f"  {g:9s} runs {o['runs']}: " + ', '.join(f'{k} {o[k]}' for k in keys))
            a = agree[(r, g)]
            if a:
                print(f"            qty vs passing runs' modal cart: " + ', '.join(f'{k} {v}' for k, v in sorted(a.items())))
    tq = collections.Counter()
    for (r, t), c in qty_mode.items():
        if not c:
            continue
        mq = c.most_common(1)[0][0]
        tq[(r, 'tasks_with_passing_placed')] += 1
        tq[(r, 'tasks_modal_qty_gt1')] += any(q > 1 for q in mq)
        tq[(r, 'tasks_modal_multi_line')] += len(mq) >= 2
    print('\n== tasks:', dict(tq))
    print('\n== M4 cart views: stated total vs line sum', dict(fee_rows))
    for x in fee_ex[:6]:
        print('   ', x[:6], json.dumps(x[6])[:300])
    print('\n== M5 partial adds (returned qty < requested), by race and tool:', dict(partial))
    for x in partial_ex[:6]:
        print('   ', x[:4], json.dumps(x[4])[:200], '->', json.dumps(x[5])[:200])
    print('\n== M6 stock fields by type:')
    for r in '49 50 51'.split():
        print('  ', r, dict(stock_types[r]))
    print('\n== examples')
    for k, v in ex.items():
        for x in v:
            print('  ', k, x)


if __name__ == '__main__':
    main()
