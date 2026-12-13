"""Audit of membership.cart_lines' line_count preference (commit 21ac3ac9e) on races 49-52.
For every call observation (unwrapped one level for notes), compare the pre-repair and post-repair readers, and for
rows with several count candidates show which key wins and whether the winner is the line count.
Usage: python3 -I -B audit_cartlines.py"""
import sys
sys.dont_write_bytecode = True
import collections, glob, gzip, importlib.util, json, os
S = '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge'
H = '/work/_tensor/oro/harvest'
RAWS = {49: f'{H}/race49-2026-12-10/raw', 50: f'{H}/race50-2026-12-11/raw', 51: f'{H}/race51-2026-12-12/raw',
        52: f'{H}/race52-2026-12-13/raw2'}


def mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


OLD = mod('m_old', f'{S}/mirror_old/notes/qualifying-replica/membership.py')
NEW = mod('m_new', f'{S}/mirror_new/notes/qualifying-replica/membership.py')


def multi_rows(obs):
    """rows with >1 count candidates (the new code's trigger)"""
    out = []
    stack = [obs]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            for v in x.values():
                if isinstance(v, dict):
                    stack.append(v)
                if isinstance(v, list) and v and all(isinstance(r, dict) for r in v):
                    for r in v:
                        ks = [k for k, y in r.items() if isinstance(y, int) and not isinstance(y, bool)
                              and not OLD.key_tokens(k) & {"price", "cost", "subtotal", "due"}
                              and (OLD.key_tokens(k) & set(OLD.QTY_WORDS) or "count" in k.casefold())]
                        if len(ks) > 1:
                            out.append(tuple(sorted(ks)))
    return out


for race, raw in RAWS.items():
    tally = collections.Counter()
    multi = collections.Counter()
    examples = {}
    prices_ok = collections.Counter()
    files = glob.glob(f'{raw}/feedback/*/*.json.gz')
    for f in files:
        b = json.load(gzip.open(f))['body']
        fam = (b.get('family') or '')[:8]
        price = {}
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                obs = c.get('observation')
                # listing prices seen anywhere (for checking item_amount = price)
                for x in [obs] + (list(obs.values()) if isinstance(obs, dict) else []):
                    if isinstance(x, dict):
                        for idk in ('ref_ref', 'item_id', 'listing_id', 'id'):
                            if isinstance(x.get(idk), str) and x[idk].startswith('p-'):
                                for pk in ('fee', 'price', 'item_price', 'cost'):
                                    if isinstance(x.get(pk), int):
                                        price[x[idk]] = x[pk]
                a, n = OLD.cart_lines(obs), NEW.cart_lines(obs)
                key = (fam, c.get('tool_name'))
                if a == n:
                    tally[key + ('same', 'none' if a is None else 'read')] += 1
                else:
                    tally[key + ('changed', f"{'None' if a is None else 'read'}->{'None' if n is None else 'read'}")] += 1
                    examples.setdefault(key, (f, s['step_index'], json.dumps(obs)[:600], a, n))
                for ks in multi_rows(obs):
                    multi[(fam, c.get('tool_name'), ks)] += 1
                # check line_count vs item_amount on rows that carry both
                if isinstance(obs, dict):
                    st = [obs]
                    while st:
                        x = st.pop()
                        if isinstance(x, dict):
                            for v in x.values():
                                if isinstance(v, dict):
                                    st.append(v)
                                if isinstance(v, list):
                                    for r in v:
                                        if isinstance(r, dict) and 'line_count' in r and 'item_amount' in r:
                                            pid = next((y for y in r.values() if isinstance(y, str) and y.startswith('p-')), None)
                                            p = price.get(pid)
                                            prices_ok[('item_amount==listing price' if p == r['item_amount'] else
                                                       'item_amount==price*line_count' if p is not None and p * r['line_count'] == r['item_amount'] else
                                                       'price unknown' if p is None else 'other')] += 1
    print(f'== race {race}: {len(files)} bodies')
    for k, v in sorted(tally.items()):
        if k[2] == 'changed' or k[3] == 'read':
            print('  ', k, v)
    print('   rows with several count candidates:', dict(multi) or 'none')
    if prices_ok:
        print('   rows with line_count and item_amount:', dict(prices_ok))
    for k, e in examples.items():
        print('   example', k, os.path.basename(e[0]), 'step', e[1])
        print('      obs', e[2])
        print('      old', e[3], '| new', e[4])
