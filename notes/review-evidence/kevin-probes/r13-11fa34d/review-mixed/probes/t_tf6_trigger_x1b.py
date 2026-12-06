"""X1 TF6 trigger, more twins: stockout seen on inspect_stock before cart add; observed restock; trigger-phrase generality;
revision change after loss; recorded-like 10-result catalogue (6 BL22B colours + 4 others), model views only BL22B rows or all."""
import sys, copy
from hx1 import *
from t_tf6_trigger_x1 import World, go

class InspectModel(TModel):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        nxt = out.get('next') or {}
        if nxt.get('tool') == 'add_to_cart':
            sku = nxt['args']['sku']
            if not any(d.get('action', {}).get('tool') == 'inspect_stock' and d['action']['args'].get('sku') == sku for d in snap['sources'].values()):
                out['next'] = {'tool': 'inspect_stock', 'args': copy.deepcopy(nxt['args'])}
        return out

def go2(label, model_cls=InspectModel, mode='normal', goals_kw={}, world=None, force=None, query=None, v='new'):
    m = load(v); w = world or World(mode, query=query)
    run(m, w, model_cls(w, lambda q: trigger_goals(q, **goals_kw), force=force))
    wf = m._captured[-1]
    print('%-66s %-3s %s' % (label, v, summary(w, wf)))
    return w, wf

if __name__ == '__main__':
    print('##### event timing')
    go2('T1 red stockout event on inspect_stock BEFORE add (trigger)', world=World('normal', inspect_event=True))
    go2('T1b same, no trigger', world=World('normal', inspect_event=True), goals_kw={'trigger': False})
    go2('T2 recorded stockout at add, model inspects before every add', world=World('stockout'))
    class Restock(World):
        def handle(self, name, args):
            if name == 'remove_from_cart' and args.get('sku') == 'h1-r':
                self.variant('h1', 'h1-r')[1]['in_stock'] = True
            return super().handle(name, args)
    class ReadRedModel(TModel):
        def propose(self, snap, request):
            out = super().propose(snap, request)
            removed = any(d.get('action', {}).get('tool') == 'remove_from_cart' for d in snap['sources'].values())
            reread = any(d.get('action', {}).get('tool') == 'inspect_stock' and d['action']['args'].get('sku') == 'h1-r' for d in snap['sources'].values())
            if removed and not reread:
                out['next'] = {'tool': 'inspect_stock', 'args': {'product_id': 'h1', 'sku': 'h1-r'}}
            elif removed and reread and (out.get('next') or {}).get('tool') in ('add_to_cart', 'message', 'place_test_order'):
                # stubborn: keep going for beige even though red is back
                pass
            return out
    go2('T3 red lost, then OBSERVED restock (inspect red=in stock); model sticks to beige', model_cls=ReadRedModel, world=Restock('stockout'),
        force=lambda ls: next((l for l in ls if l['id'] == 'h2' and l.get('opened')), None) if any(l['id']=='h1' and l.get('stock') is False for l in ls) or any(l['id']=='h1' and l.get('step',0) > 7 for l in ls) else False)
    print('##### trigger phrase generality (query rewritten; trigger quote = the rewritten conditional)')
    base = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. {c}, keep the budget and stock requirement firm; try another color of the same model before changing models.'
    for c in ['If that exact color/model disappears', 'If that exact model/color disappears', 'If that exact color/model sells out', 'If that exact variant goes out of stock',
              'If the red BL22B disappears', 'If that one becomes unavailable', 'Should that exact color/model disappear', 'If that exact colour/model is gone']:
        q = base.format(c=c)
        go2('P "%s"' % c, model_cls=TModel, world=World('stockout', query=q), goals_kw={'quote': c})
    q = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. If that exact color/model disappears, keep the budget and stock requirement firm; pick another color of the same model before changing models.'
    go2('P "pick another color" (permission verb variant)', model_cls=TModel, world=World('stockout', query=q))
    q = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. If that exact color/model disappears, keep the budget and stock requirement firm; a different color of the same model is fine before changing models.'
    go2('P "a different color ... is fine" (no try/choose verb)', model_cls=TModel, world=World('stockout', query=q))
    q = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. If that exact color/model disappears, keep the budget and stock requirement firm; try another colour of the same BL22B model before changing models.'
    go2('P "same BL22B model"', model_cls=TModel, world=World('stockout', query=q))
