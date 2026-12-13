import sys, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/v15wf/race-judge-verify/scripts")
from vload import load

CART = {'hold_item', 'HoldToBasket', 'stash_to_basket', 'selectionAdd', 'HoldSelection', 'setToCart', 'stashToCart', 'set_selection', 'addToCart'}
BUY_END = {'order_item', 'pass_request', 'TaskWrapUp', 'order_end', 'buy', 'refuseNow', 'OrderItem', 'RefuseNow', 'buyItem', 'passOrder'}


def nmsg(r):
    return sum(1 for s in r['steps'] if s['msg'] is not None)


def budgets(runs):
    b = collections.defaultdict(int)
    for r in runs:
        b[r['world']] = max(b[r['world']], nmsg(r))
    return dict(b)


def first_cart(r, cart=CART):
    for s in r['steps']:
        if any(c[0] in cart for c in s['calls']):
            return s['i']
    return None


if __name__ == '__main__':
    for race in [int(x) for x in sys.argv[1:]]:
        runs = load(race)
        tools = collections.Counter((r['world'], c[0]) for r in runs for s in r['steps'] for c in s['calls'])
        B = budgets(runs)
        print('=== race', race, 'budgets', B)
        for w in sorted(B):
            print('  tools', w, sorted(t for (ww, t) in tools if ww == w))
        for a in ('train', 'sasu_v8'):
            rs = [r for r in runs if r['agent'] == a]
            vals = collections.Counter(r['val'][:6] for r in rs)
            p = sum(1 for r in rs if r['passed'])
            pv = collections.Counter(r['val'][:6] for r in rs if r['passed'])
            unused = [r for r in rs if nmsg(r) < B[r['world']]]
            uv = collections.Counter(r['val'][:6] for r in unused)
            uw = collections.Counter(r['world'][:6] for r in unused)
            zero = sum(1 for r in rs if nmsg(r) == 0)
            pre = 0; pre_runs = 0
            for r in rs:
                fc = first_cart(r)
                k = sum(1 for s in r['steps'] if s['msg'] is not None and (fc is None or s['i'] < fc))
            print(f'  {a}: runs {len(rs)} passes {p} by val {dict(pv)} vals {dict(vals)}; unused-msg runs {len(unused)} by val {dict(uv)} by world {dict(uw)}; zero-msg {zero}')
