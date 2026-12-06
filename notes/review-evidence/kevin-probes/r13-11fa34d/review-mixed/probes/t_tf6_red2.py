"""Twin: a SECOND red BL22B listing (different product id, in stock) is in the search results. After the selected red SKU
is lost, the planner picks beige. Correct: beige must not be ordered while another red BL22B is visible (opened or not)."""
import sys, copy
which = sys.argv[1]
def add_red2(products):
    p = copy.deepcopy(products[0]); p['product_id'] = '9990000000000000001'; p['variants'][0]['sku'] = '4547174329-9'
    products.append(p); return products
if which == 'x0':
    exec(open('t_tf6_rich_x0.py').read().split("for trig in (True, False):")[0].replace("print('##### X0 (agent.py)')", ""))
    def beige(world):
        if any(c['name'] == 'add_to_cart' for c in world.calls):
            p = next(p for p in world.products if p['product_id'] == '3704520688053462282'); return (p, p['variants'][0])
        return (world.products[0], world.products[0]['variants'][0])
    for opened in (True, False):
        w = W0('stockout'); w.products = add_red2(w.products)
        vf = (lambda p: 'BL22B' in p['title']) if opened else (lambda p: 'BL22B' in p['title'] and p['product_id'] != '9990000000000000001')
        hx0.run(w, 'new', ask_all=False, select=beige, patch_hook=rich_rules, label='X0 2nd red BL22B %s; planner picks beige' % ('opened' if opened else 'unopened'), view_filter=vf)
else:
    exec(open('t_tf6_rich_x1.py').read().split("print('##### X1 (agent_v1.py)')")[0])
    for opened in (True, False):
        m = hx1.load('new'); w = W1('stockout'); w.products = add_red2(w.products)
        class MB(M1):
            def propose(self, snap, request):
                if not opened:
                    snap = copy.deepcopy(snap); snap['listings'] = [l for l in snap['listings'] if l['id'] != '9990000000000000001']
                return super().propose(snap, request)
        force = lambda ls: next((l for l in ls if l['id'] == '3704520688053462282' and l.get('opened')), None) if any(l['id'] == '6654650946622172303' and l.get('stock') is False for l in ls) else False
        run1(m, w, MB(w, lambda q: x1_goals(q, True), force=force))
        wf = m._captured[-1]
        print('X1 2nd red BL22B %s; model picks beige -> %s' % ('opened' if opened else 'unopened', summary(w, wf)))
if which == 'x0':
    def map_all(patch, world):
        rich_rules(patch, world)
        patch['candidate_items'] = {p['product_id']: '1' for p in world.products}
    w = W0('stockout'); w.products = add_red2(w.products)
    hx0.run(w, 'new', ask_all=False, select=beige, patch_hook=map_all, label='X0 2nd red unopened, candidate_items maps ALL search rows', view_filter=lambda p: 'BL22B' in p['title'] and p['product_id'] != '9990000000000000001')
