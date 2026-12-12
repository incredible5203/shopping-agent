"""M5 recomputed: every cart mutation of races 49-51 whose store receipt or next cart view shows fewer units than the
command implies. Tracks per-episode line state from receipts and views for the additive tools."""
import collections, pickle, json, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/scripts')
from semantics_lib import req_lines, lines_of
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
SET_TOOLS = {'StashItem', 'stashToCart', 'set_selection', 'selectionAdd', 'setToCart', 'HoldSelection'}
stats = collections.defaultdict(collections.Counter)
ex = []
for e in eps:
    if e.get('missing'): continue
    state = {}   # pid -> qty, from the latest receipt/view
    known = False
    steps = e['steps']
    for k, s in enumerate(steps):
        if s['role'] == 'cartview':
            v = lines_of(s['obs'])
            if v is not None and '__single__' not in v:
                state = {p: q for p, q in v.items()}; known = True
            continue
        if s['role'] != 'cart':
            continue
        st = stats[(e['race'], s['tool'])]
        obs = s['obs']
        if s.get('err') or (isinstance(obs, dict) and any(kk in obs for kk in ('error', 'call_failure', 'issue_text', 'problem_text', 'trouble', 'oops'))):
            st['error_receipts'] += 1
            continue
        st['receipts'] += 1
        req = req_lines(s['tool'], s['args'])
        echo = lines_of(obs)
        if s['tool'] in SET_TOOLS:
            reqd = {p: q for p, q, _ in req if p and q}
            if echo is not None and '__single__' not in echo:
                st['checked_by_echo'] += 1
                short = {p: (q, echo.get(p)) for p, q in reqd.items() if (echo.get(p) or 0) < q}
                if short:
                    st['SHORT'] += 1; ex.append((e['race'], e['group'], e['task'], s['tool'], s['args'], obs))
                state = dict(echo); known = True
            else:
                # no echo: next view before any other mutation / buy
                nxt = None
                for t in steps[k + 1:]:
                    if t['role'] in ('cart', 'buy', 'decline'): break
                    if t['role'] == 'cartview': nxt = t; break
                if nxt is not None:
                    v = lines_of(nxt['obs'])
                    if v is not None and '__single__' not in v:
                        st['checked_by_next_view'] += 1
                        short = {p: (q, v.get(p)) for p, q in reqd.items() if (v.get(p) or 0) < q}
                        if short:
                            st['SHORT'] += 1; ex.append((e['race'], e['group'], e['task'], s['tool'], s['args'], nxt['obs']))
                else:
                    st['unchecked_no_echo_no_view'] += 1
                state = dict(reqd); known = True
        else:
            # single-line tools
            for p, q, op in req:
                if echo is None or '__single__' not in echo:
                    st['no_single_echo'] += 1; continue
                ep_pid, got = echo['__single__']
                if s['tool'] == 'stashToBasket':      # set semantics: howManyTotal
                    st['checked_by_echo'] += 1
                    if got < (q or 0):
                        st['SHORT'] += 1; ex.append((e['race'], e['group'], e['task'], s['tool'], s['args'], obs))
                elif s['tool'] == 'AddToCart':        # additive insert/take_out
                    prior = state.get(p, 0) if known else None
                    if op == 'insert':
                        st['checked_by_echo'] += 1
                        if got < (q or 0):
                            st['SHORT_vs_command'] += 1; ex.append((e['race'], e['group'], e['task'], s['tool'], s['args'], obs))
                        if prior is not None:
                            st['with_prior'] += 1
                            if got != prior + (q or 0):
                                st['DIFF_vs_prior_plus_cmd'] += 1
                                if got < prior + (q or 0):
                                    st['SHORT_vs_prior_plus_cmd'] += 1
                                    ex.append((e['race'], e['group'], e['task'], s['tool'], s['args'], obs, 'prior', prior))
                    else:
                        st['op_' + str(op)] += 1
                elif s['tool'] == 'addToCart':
                    prior = state.get(p, 0) if known else None
                    st['checked_by_echo'] += 1
                    if got < (q or 0):
                        st['SHORT_vs_command'] += 1; ex.append((e['race'], e['group'], e['task'], s['tool'], s['args'], obs))
                    if prior is not None:
                        st['with_prior'] += 1
                        st['echo==prior+cmd'] += (got == prior + (q or 0))
                        st['echo==cmd'] += (got == (q or 0))
                state[ep_pid] = got; known = True
                if got == 0:
                    state.pop(ep_pid, None)
tot = collections.Counter()
for k, v in sorted(stats.items()):
    print(k, dict(v))
    tot['receipts'] += v['receipts']; tot['error_receipts'] += v['error_receipts']
    tot['checked'] += v['checked_by_echo'] + v['checked_by_next_view']
    tot['short'] += v['SHORT'] + v['SHORT_vs_command'] + v['SHORT_vs_prior_plus_cmd']
print('TOTAL', dict(tot))
for x in ex[:20]:
    print('  SHORT', x[:4], json.dumps(x[4])[:160], '->', json.dumps(x[5])[:200], x[6:] if len(x) > 6 else '')
