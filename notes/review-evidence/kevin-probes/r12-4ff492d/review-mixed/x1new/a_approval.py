"""X1: change between approval and purchase (approval duty), and a change on a different cart SKU. TF6 shapes."""
import sys, copy
from h import *
Q = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. Ask me before you buy.'

class ApprovalModel(Model):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        if 'goals' in out:
            out['goals']['duties'] = [{'id': 'ok', 'effect': 'message', 'approval': True, 'phase': 'approval', 'repeat': True, 'quote': 'Ask me before you buy'}]
        nxt = out.get('next') or {}
        if nxt.get('tool') == 'place_test_order':
            lines = nxt['lines']; key = (lines[0]['id'], lines[0]['sku'])
            approvals = [(k, d) for k, d in snap['sources'].items() if d.get('action', {}).get('question', {}).get('kind') == 'approval' and d['action'].get('lines') == lines]
            last_appr = max([d.get('step', 0) for k, d in approvals] or [-1])
            row = next((l for l in snap['listings'] if (l['id'], l['sku']) == key), {})
            if last_appr < 0 or (snap.get('approved') is None and not self.w.__dict__.get('_reasked')) :
                if last_appr >= 0: self.w._reasked = True
                out['next'] = {'tool': 'message', 'args': {'content': ''}, 'question': {'kind': 'approval', 'duty': 'ok'}, 'lines': lines}
            elif row.get('step', 0) <= last_appr:
                out['next'] = {'tool': 'inspect_stock', 'args': {'product_id': key[0], 'sku': key[1]}}
        return out

class PostApprovalChange(RealTF6World):
    new_price = 449.0
    def handle(self, name, args):
        if name == 'message' and 'buy' in (args.get('content') or '').lower() and not getattr(self, 'changed', False):
            self.changed = True
            out = super().handle(name, args)
            self.variant('h1', 'h1-r')[1]['price'] = self.new_price   # price changes right after approval
            return out
        return super().handle(name, args)

for price in (449.0, 499.0):
    for v in ('v12', 'v13'):
        m = load(v); w = PostApprovalChange('normal', query=Q); w.new_price = price
        try:
            run(m, w, ApprovalModel(w, 'plain'))
        except Exception as e:
            print('EXC', type(e).__name__, e)
        wf = m._captured[-1]
        trace(w, wf, '%s approval then price->%s' % (v, price))
        print('   charged:', w.variant('h1','h1-r')[1]['price'] if 'h1-r' in w.orders else None, ' approvals asked:', sum('buy' in (x or '').lower() for x in w.messages))
