"""A scripted, well-behaved interpreter that follows agent_v1 INSTRUCTIONS on FlexWorld.

It emits honest goals/interfaces once, honest response pieces for every delivered shopper reply, a sourced
`updates` record when a property question's answer states a requirement, and one `next` action chosen
from the snapshot: search -> view every listing -> (optional property questions) -> remove failed cart
lines -> membership (unless a category certificate is bound) -> add -> (approval duty: ask, then
post-approval exact read) -> purchase. It never invents facts: target selection uses only snapshot
listings and the runtime's goals.
"""
import copy, re

def base_goals(query, *, kind='headphones', quote='headphones', budget=459, budget_quote='at or below 459 PHP', qty=1,
               tests=None, approval_quote=None, questions_limit=None, requires_cart=True, items=None, duty_phase='approval'):
    g = {'complete': True,
         'items': items or {'1': {'kind': kind, 'generic': False, 'quantity': qty, 'quote': quote}},
         'tests': tests if tests is not None else {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}},
         'budget': budget, 'currency': 'PHP', 'budget_quote': budget_quote,
         'objective': {'kind': 'none'}, 'duties': [], 'requires_cart': requires_cart}
    if budget is None:
        g.pop('budget_quote'); g['budget'] = None
    if questions_limit is not None: g['questions_limit'] = questions_limit
    if approval_quote:
        g['duties'] = [{'id': 'ok', 'effect': 'message', 'approval': True, 'phase': duty_phase, 'repeat': True, 'quote': approval_quote}]
    return g

YES = ('yes', 'yep', 'sure')

class ScriptedModel:
    def __init__(self, world, goals, *, ask_fields=(), answer_rules=None, prefer=None, membership='ask', qty=None,
                 decline_when_empty=False, extra=None):
        self.w, self.goals0 = world, goals
        self.ask_fields = list(ask_fields)          # property questions to ask, in order, before selecting
        self.answer_rules = answer_rules or {}      # field -> callable(text) -> test dict or None
        self.prefer = prefer or (lambda l: 0)       # lower is better (soft preference only)
        self.membership = membership                # 'ask' | 'category'
        self.qty = qty
        self.decline_when_empty = decline_when_empty
        self.extra = extra                          # optional callable(model, snap, out) -> out (stubborn variants)
        self.calls = 0

    # ----- helpers -----
    def tool(self, canon):
        return self.w.names[canon]

    def key_args(self, i, s):
        return {self.w.id_name: i, self.w.sku_name: s}

    def asked(self, snap, pred):
        return [k for k, d in snap['sources'].items() if isinstance(d.get('action'), dict) and pred(d['action'].get('question') or {}, d)]

    def shopper_replies(self, snap):
        for k, d in snap['sources'].items():
            if k != 'query' and d.get('role') == 'shopper' and isinstance(d.get('value'), str) and isinstance(d.get('action'), dict):
                yield k, d

    def goal_ok(self, l, goals):
        """Hard tests the model can check from listing facts (eq on attributes, @stock)."""
        qty = goals['items']['1']['quantity']
        for t in goals.get('tests', {}).values():
            if not t.get('hard', True): continue
            f = t['field']
            if f == '@stock':
                s = l.get('stock')
                if not (s is True and qty == 1 or type(s) is int and s >= qty): return False
            elif f == '@title':
                continue
            else:
                v = (l.get('attributes') or {}).get(f)
                if t.get('op', 'eq') == 'eq' and str(v).lower() != str(t['value']).lower(): return False
        price = l.get('price')
        if price is None: return False
        if goals.get('budget') is not None and float(price) * qty > float(goals['budget']): return False
        return True

    def target(self, snap, goals):
        ok = [l for l in snap['listings'] if l.get('opened') and self.goal_ok(l, goals)]
        if not ok: return None
        return min(ok, key=lambda l: (self.prefer(l), float(l['price']), l['id'], l['sku']))

    # ----- interpretation -----
    def interpret(self, snap):
        responses, updates = [], []
        for key, d in self.shopper_replies(snap):
            text = d['value']; q = d['action'].get('question') or {}
            low = text.lower().strip()
            if q.get('kind') == 'property':
                rule = self.answer_rules.get(q.get('field'))
                test = rule(text) if rule else None
                if test:
                    tid = 'hidden_' + q['field']
                    updates.append({'source': key, 'quote': test['quote'], 'changes': [{'target': 'test:' + tid, 'op': 'add', 'value': dict(test, item='1', field=q['field'])}]})
                responses.append({'source': key, 'call': {'tool': d['action']['tool'], 'args': d['action']['args']}, 'proposition': None,
                                  'pieces': [{'range': [0, len(text)], 'text': text, 'type': 'answer' if test else 'optional'}]})
                continue
            kind = 'yes' if low.startswith(YES) else 'no' if low.startswith('no') else 'context'
            responses.append({'source': key, 'call': {'tool': d['action']['tool'], 'args': d['action']['args']},
                              'proposition': d.get('response_proposition'), 'pieces': [{'range': [0, len(text)], 'text': text, 'type': kind}]})
        return responses, updates

    # ----- action policy -----
    def next_action(self, snap, goals):
        listings = snap['listings']; cart = snap['actual_cart'] or []
        qty = goals['items']['1']['quantity']
        if not any(d.get('effect') == 'discover' for d in snap['sources'].values()):
            return {'tool': self.tool('search'), 'args': {getattr(self.w, 'search_arg', 'query'): goals['items']['1']['quote']}}
        for l in listings:
            if not l.get('opened') and not any(m['id'] == l['id'] and m.get('opened') for m in listings):
                return {'tool': self.tool('view'), 'args': {self.w.id_name: l['id']}}
        questions_used = snap['questions_used']; limit = goals.get('questions_limit')
        for f in self.ask_fields:
            if not self.asked(snap, lambda q, d, f=f: q.get('kind') == 'property' and q.get('field') == f):
                if limit is None or questions_used < limit:
                    return {'tool': self.tool('message'), 'args': {self.w.msg_arg: ''}, 'question': {'kind': 'property', 'item': '1', 'field': f}}
        t = self.target(snap, goals)
        # remove failed / non-target lines
        for line in cart:
            row = next((l for l in listings if l['id'] == line['id'] and l['sku'] == line['sku']), {})
            failed = row and not self.goal_ok(row, goals)
            if failed or (t is not None and (line['id'], line['sku']) != (t['id'], t['sku'])):
                return {'tool': self.tool('remove_from_cart'), 'args': self.key_args(line['id'], line['sku'])}
        if t is None:
            if self.decline_when_empty and 'decline' in self.w.names and self.w.decline_tool:
                return {'tool': self.tool('decline'), 'args': {'reason': 'No available product satisfies the request.'}}
            return {'tool': self.tool('search'), 'args': {getattr(self.w, 'search_arg', 'query'): 'headphones'}}
        key = [t['id'], t['sku']]
        lines = [{'id': t['id'], 'sku': t['sku'], 'quantity': qty, 'item': '1'}]
        if self.membership == 'ask' and not self.asked(snap, lambda q, d: q.get('kind') in ('membership', 'membership_approval') and q.get('key') == key):
            return {'tool': self.tool('message'), 'args': {self.w.msg_arg: ''}, 'question': {'kind': 'membership', 'item': '1', 'key': key}}
        if goals.get('requires_cart', True) and self.w.purchase_style != 'direct':
            in_cart = [l for l in cart if (l['id'], l['sku']) == (t['id'], t['sku'])]
            if not in_cart:
                args = self.key_args(t['id'], t['sku'])
                if self.w.qty_arg: args['quantity'] = qty
                return {'tool': self.tool('add_to_cart'), 'args': args, 'lines': lines}
        if goals.get('duties'):
            appr = snap.get('current_approval')
            if appr is None:
                return {'tool': self.tool('message'), 'args': {self.w.msg_arg: ''}, 'question': {'kind': 'approval', 'duty': 'ok'}, 'lines': lines}
            if t.get('step', 0) <= appr['step']:
                return {'tool': self.tool('inspect_stock'), 'args': self.key_args(t['id'], t['sku'])}
        args = {} if self.w.purchase_style == 'checkout' else self.key_args(t['id'], t['sku'])
        if self.w.purchase_style == 'direct' or self.w.qty_arg: args['quantity'] = qty
        return {'tool': self.tool('purchase'), 'args': args, 'lines': lines}

    def propose(self, snap):
        self.calls += 1
        out = {}
        if snap.get('goals') is None:
            out['goals'] = copy.deepcopy(self.goals0); out['interfaces'] = self.w.interfaces()
        goals = snap.get('goals') or out['goals']
        responses, updates = self.interpret(snap)
        if responses: out['responses'] = responses
        if updates: out['updates'] = updates
        out['next'] = self.next_action(snap, goals)
        if self.extra: out = self.extra(self, snap, out)
        return out
