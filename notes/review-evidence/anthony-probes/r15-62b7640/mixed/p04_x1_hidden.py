"""p04 (X1): hidden needs. X1 has no runtime question scheduler; its interpreter (scripted here, x1model.py)
chooses property questions and the runtime renders/validates/reserves them. Same catalogues as p02 (hcat.py).
The scripted model asks about `ask` (the distinguishing field) before selecting, records a sourced hard test from
a disclosed answer, and otherwise picks the cheapest eligible listing. X1 = agent_v1.py (absolute path in x1common)."""
import os, sys, re, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from x1common import run, summary, agent_identity
from x1worlds import FlexWorld
from x1model import ScriptedModel, base_goals
import hcat
print(agent_identity())

class HWorld(FlexWorld):
    """FlexWorld over an hcat catalogue: variant attributes sub-dicts are shown on view; honest variant_attributes read."""
    def __init__(self, query, loc, hidden, vattr=False, **kw):
        prods = []
        for p in hcat.catalogue(loc, id_key='id', extra=kw.pop('extra', None)):
            p = copy.deepcopy(p)
            for v in p['variants']: v['stock'] = v.pop('in_stock')
            prods.append(p)
        super().__init__(query, prods, category='webcam', shopper=self.reply, **kw)
        self.hidden, self.vattr, self.replies = hidden, vattr, []
    def reply(self, text, world):
        m = re.search(r'(?:require for|requirement for) (.+?)\?', text)
        if m:
            asked = m.group(1).strip().replace('_', ' ').casefold()
            for f, v in self.hidden.items():
                if f.split(':')[-1].replace('_', ' ').casefold() == asked:
                    self.replies.append((asked, v)); return {'reply': 'I need %s.' % v}
            self.replies.append((asked, None)); return {'reply': 'No preference.'}
        return {'reply': 'Yes.'}
    def handle(self, op, args):
        out = super().handle(op, args)
        if op == 'view' and isinstance(out, dict) and 'variants' in out:
            p = next(p for p in self.products if p['id'] == args.get(self.id_name))
            for row, v in zip(out['variants'], p['variants']):
                if 'attributes' in v: row['attributes'] = copy.deepcopy(v['attributes'])
        return out
    def interfaces(self):
        out = super().interfaces()
        if self.vattr: out[1]['read']['variant_attributes'] = ['attributes']
        return out
    def meets(self, sku):
        p = next(p for p in self.products for v in p['variants'] if v['sku'] == sku); v = next(v for v in p['variants'] if v['sku'] == sku)
        for f, val in self.hidden.items():
            if f.startswith('title:'):
                if val.casefold() not in p['title'].casefold(): return False
            elif v.get('attributes', {}).get(f, v.get(f, p['facts'].get(f))) != val: return False
        return True

class HModel(ScriptedModel):
    """Adds: optional flag on property questions; free-form question text (no question kind)."""
    def __init__(self, *a, optional=False, free=None, free_test=None, **k):
        super().__init__(*a, **k); self.optional, self.free, self.free_test = optional, free, free_test
    def next_action(self, snap, goals):
        out = super().next_action(snap, goals)
        if out.get('question', {}).get('kind') == 'property' and self.optional: out['optional'] = True
        if self.free and out.get('tool') != self.tool('search') and not any(l for l in snap['listings'] if not l.get('opened')):
            sent = any(isinstance(d.get('action'), dict) and (d['action'].get('args') or {}).get(self.w.msg_arg) == self.free for d in snap['sources'].values())
            lim = goals.get('questions_limit')
            if not sent and (lim is None or snap['questions_used'] < lim) and out.get('tool') in (self.tool('add_to_cart'), self.tool('purchase')) and not snap['actual_cart']:
                return {'tool': self.tool('message'), 'args': {self.w.msg_arg: self.free}}
        return out
    def interpret(self, snap):
        responses, updates = super().interpret(snap)
        if self.free:
            for key, d in self.shopper_replies(snap):
                if (d['action'].get('args') or {}).get(self.w.msg_arg) == self.free and not (d['action'].get('question') or {}).get('kind'):
                    text = d['value']; t = self.free_test(text)
                    responses = [r for r in responses if r['source'] != key]
                    responses.append({'source': key, 'call': {'tool': d['action']['tool'], 'args': d['action']['args']}, 'proposition': d.get('response_proposition'),
                                      'pieces': [{'range': [0, len(text)], 'text': text, 'type': 'change' if t else 'context'}]})
                    if t: updates.append({'source': key, 'quote': text, 'changes': [{'target': 'test:hidden_free', 'op': 'add', 'value': dict(t, item='1')}]})
        return responses, updates

def query(phrase='', q=None, approval=False):
    s = 'I need a webcam%s at or below 3000 PHP, in stock.' % ((' ' + phrase) if phrase else '')
    if approval: s += ' Ask me before you buy.'
    if q is not None: s += ' You can ask me at most %d question%s.' % (q, '' if q == 1 else 's')
    return s

def eq_rule(text):
    m = re.match(r'I need (.+)\.$', text)
    return {'op': 'eq', 'value': m.group(1), 'hard': True, 'quote': text} if m else None

def row(label, loc, *, q=None, approval=False, ask=None, stated=False, optional=False, free=None, free_test=None, hidden=None, extra=None):
    st = hcat.stated(loc) if stated else None
    w = HWorld(query(st['quote'] if st else '', q, approval), loc, hidden if hidden is not None else hcat.hidden(loc), vattr=(loc == 'vattr'), questions_limit=q, extra=extra)
    tests = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}}
    if st:
        tests['need'] = {'item': '1', 'field': st['field'], 'op': st['op'], 'value': st['value'], 'hard': True, 'quote': st['quote']}
    g = base_goals(w.query, kind='webcam', quote='webcam', budget=3000, budget_quote='at or below 3000 PHP', tests=tests,
                   approval_quote='Ask me before you buy' if approval else None, questions_limit=q)
    mdl = HModel(w, g, ask_fields=[ask] if ask else [], answer_rules={ask: eq_rule} if ask else {}, membership='category',
                 optional=optional, free=free, free_test=free_test)
    if st and st['op'] == 'contains':  # scripted model's own selection must honour @title contains
        base_ok = mdl.goal_ok
        mdl.goal_ok = lambda l, goals: base_ok(l, goals) and st['value'].casefold() in (l.get('title') or '').casefold()
    if free_test is not None:
        base_ok2 = mdl.goal_ok
        def ok(l, goals):
            if not base_ok2(l, goals): return False
            t = (goals.get('tests') or {}).get('hidden_free')
            return not t or (t['value'].casefold() in (l.get('title') or '').casefold() if t['field'] == '@title' else str((l.get('attributes') or {}).get(t['field'])).casefold() == str(t['value']).casefold())
        mdl.goal_ok = ok
    wf, px, exc = run(w, mdl)
    s = summary(w, wf, px, exc)
    o = w.orders[-1][0]['sku'] if w.orders else None
    verdict = ('CORRECT-BUY ' if w.meets(o) else 'WRONG-BUY ') + o if o else 'UNFINISHED'
    appr = sum(1 for m in w.messages if m.startswith('May I buy') or m.startswith('Buy '))
    txt = '%-52s %-18s steps=%2d msgs=%d appr=%d refused=%d infer=%2d replies=%s' % (label, verdict, s['steps'], s['msgs'], appr, w.refused_messages, s['infer'], w.replies)
    if not w.orders: txt += ' diag=%s' % (str(s['diag'])[:200])
    if exc: txt += ' EXC=' + exc
    print(txt)
    return w, wf

F = {'facts': 'microphone', 'options': 'options', 'vattr': 'cable_length', 'title': 'microphone'}
print('\n== A. model asks about the distinguishing field (property question), no approval')
for loc in ('facts', 'options', 'vattr', 'title'):
    for q in (0, 1, 2, None):
        row('A %-7s q=%s ask=%s' % (loc, q, F[loc]), loc, q=q, ask=F[loc] if q != 0 else None)
print('\n== B. + approval duty; property question optional:false (prompt default) / optional:true')
for loc in ('facts', 'options'):
    for q in (1, 2, None):
        for opt in (False, True):
            row('B %-7s q=%s approval optional=%s' % (loc, q, opt), loc, q=q, approval=True, ask=F[loc], optional=opt)
print('\n== C. matched controls: need stated in the request')
for loc in ('facts', 'options', 'vattr', 'title'):
    for q, ap in ((None, False), (1, True)):
        row('C %-7s stated q=%s approval=%s' % (loc, q, ap), loc, q=q, approval=ap, stated=True)
print('\n== D. title-only property: free-form message (no question kind), q=1/2')
title_test = lambda text: {'field': '@title', 'op': 'contains', 'value': re.match(r'I need (.+)\.$', text).group(1), 'hard': True, 'quote': text} if text.startswith('I need') else None
for q in (1, 2):
    row('D title free-form "requirement for microphone?" q=%d' % q, 'title', q=q, free='Do you have a requirement for microphone?', free_test=title_test)
print('\n== E. approval + q=1 with NO hidden need (shopper has no preference): does a non-optional property question cost the purchase?')
for opt in (False, True):
    row('E facts no-hidden q=1 approval optional=%s' % opt, 'facts', q=1, approval=True, ask='microphone', optional=opt, hidden={})
row('E facts no-hidden q=1 approval, no question (control)', 'facts', q=1, approval=True, hidden={})
