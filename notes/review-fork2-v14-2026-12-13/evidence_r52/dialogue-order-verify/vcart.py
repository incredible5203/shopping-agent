"""Final cart per run from race-52 cart writes: hold_item (obs contents_lines), HoldToBasket (args FullPicks, obs
was_fine), stash_to_basket (obs selection)."""
import re
PID = re.compile(r'^p-[0-9a-f]{12}$')
def rows_of(lst):
    out = {}
    for x in lst:
        if not isinstance(x, dict): return None
        pid = next((v for v in x.values() if isinstance(v, str) and PID.match(v)), None)
        q = next((v for k, v in x.items() if isinstance(v, int) and not isinstance(v, bool) and re.search(r'count|pieces|qty|units|wanted', k, re.I)), None)
        if pid is None or q is None: return None
        out[pid] = q
    return out
def final_cart(r):
    cart = {}
    for si, name, args, obs in r['writes']:
        if not isinstance(obs, dict): continue
        if name == 'hold_item' and isinstance(obs.get('contents_lines'), list):
            c = rows_of(obs['contents_lines']);  cart = c if c is not None else cart
        elif name == 'HoldToBasket' and obs.get('was_fine') is True and isinstance(args.get('FullPicks'), list):
            c = rows_of(args['FullPicks']); cart = c if c is not None else cart
        elif name == 'stash_to_basket' and isinstance(obs.get('selection'), list):
            c = rows_of(obs['selection']); cart = c if c is not None else cart
    return {k: v for k, v in cart.items() if v > 0}
