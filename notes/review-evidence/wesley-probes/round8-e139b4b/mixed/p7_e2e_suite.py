"""Task C: suite-160-shaped request (US cents, 3 messages, 38 steps, 'Nothing found? Just say so', named kind 'desk lamp')
on both X0 (agent.py) and X1 (agent_v1.py) with ideal scripted models and a scripted shopper that reveals the LED need
only when asked. Variants: with/without an approval sentence, mid-task budget revision (2500 -> 2000 US cents),
cheapest variant, no-fit variant, and a hidden-need reply containing 'must'."""
import json, re
from common7 import X0, X1
import x0world as A
import x1world as B

Q_NOAPP = A.QUERY.replace(' Please check with me before you buy anything.', '')
Q_CHEAP = Q_NOAPP.replace(' Nothing found?', ' Among those that fit, the cheapest one gets the lead role. Nothing found?')


def nofit_rows(cat):
    rows = cat()
    for pid in rows:
        if rows[pid]['attributes'].get('bulb type') == 'LED' and rows[pid]['attributes'].get('colour') == 'black':
            rows[pid]['stock'] = 'Out of stock'
    return rows


# ---------------- X0 -----------------
class X0Shopper(A.Shopper):
    """revise_at: 'approval' (default behaviour of A.Shopper) or 'membership' (standalone membership question)."""
    def __init__(self, revise_at=None, **kw):
        super().__init__(revise_budget=(revise_at == 'approval'), **kw)
        self.revise_at = revise_at
    def __call__(self, message):
        t = message.casefold()
        if self.revise_at == 'membership' and 'itself satisfy' in t and not self.revised:
            self.revised = True
            self.log.append((message, self.revision_text)); return self.revision_text
        return super().__call__(message)


class X0World(A.SuiteWorld):
    def __init__(self, approval=True, cheapest=False, **kw):
        q = A.QUERY if approval else (Q_CHEAP if cheapest else Q_NOAPP)
        super().__init__(query=q, **kw)
        self.approval, self.cheapest, self.member_ok = approval, cheapest, set()
    def respond(self, envelope):
        r = super().respond(envelope)
        a = envelope['action']
        if a['name'] == 'message_shopper':
            if r['observation'] == self.shopper.revision_text:
                self.budget, self.budget_source = 2000, (len(self.calls), r['observation'])
            elif 'itself' in a['args']['message'] and r['observation'] == 'Yes.':
                m = re.search(r'\((L\d\d)\)', a['args']['message'])
                if m:
                    self.member_ok.add(m.group(1))
        return r
    def eligible(self):
        out = super().eligible()
        return sorted(out, key=lambda p: self.rows[p]['price']) if self.cheapest else out
    def choose(self):
        name, args = super().choose()
        if not self.approval and name is None and self.asked_bulb is not None and self.eligible():
            pid = self.eligible()[0]
            if pid in self.member_ok:
                return ('view_product', {'product_id': pid}) if self.views[pid] <= self.last_message_step else ('buy', {'product_id': pid})
        return name, args
    def compile(self, snapshot):
        p = super().compile(snapshot)
        if self.budget_source:
            p['rule_updates'][0]['quote'] = self.budget_source[1]
        if not self.approval:
            p['procedures'] = []
            for c in p.get('clauses', []):
                if 'approval' in c['targets']:
                    c['targets'] = ['1']
            for e in p.get('evidence_questions', []):
                e['kind'] = 'membership'; e.pop('procedure_id', None)
        if self.cheapest:
            p['criteria'] = [{'field': '@price', 'direction': 'min'}]
            p['objective'] = {'kind': 'unit_price', 'scope': 'item', 'source_id': 'query', 'quote': 'the cheapest one gets the lead role'}
            for c in p.get('clauses', []):
                if 'cheapest' in c['quote']:
                    c['kind'], c['targets'] = 'objective', ['criteria']
        return p


def x0(label, **kw):
    shopper_kw = kw.pop('shopper', {})
    w = X0World(shopper=X0Shopper(**shopper_kw), **kw)
    _, _, t = A.run(w, path=X0)
    s = A.summary(w, t)
    steps = s['steps']
    print('X0 %-46s bought=%-7s declined=%-5s steps=%-2d msgs=%d planner=%-2d actor=%-2d calls/step=%.2f outcome=%s' % (
        label, s['bought'] or '-', s['declined'], steps, s['messages'], s['planner_calls'], s['actor_calls'], (s['planner_calls'] + s['actor_calls']) / max(1, steps), s['outcome']))
    if not s['bought'] and not s['declined']:
        print('      questions:', [m[:64] for m, _ in w.shopper.log], '| replies:', [r for _, r in w.shopper.log])


# ---------------- X1 -----------------
class X1Shopper(B.Shopper):
    def __init__(self, revise_at=None, **kw):
        super().__init__(**kw)
        self.revise_at = revise_at
    def __call__(self, message):
        t = (message or '').casefold()
        if self.revise_at == 'membership' and 'meet your requested' in t and self.revision and not self.revised:
            self.revised = True
            self.log.append((message, self.revision)); return self.revision
        return super().__call__(message)


class X1World(B.SuiteWorld):
    def __init__(self, cheapest=False, **kw):
        super().__init__(**kw)
        self.cheapest = cheapest
        if cheapest:
            self.query = self.query.replace(' Nothing found?', ' Among those that fit, the cheapest one gets the lead role. Nothing found?')
    def goals(self):
        g = super().goals()
        if self.cheapest:
            g['objective'] = {'kind': 'payable_total', 'quote': 'the cheapest one gets the lead role'}
        return g
    def eligible(self, budget):
        out = super().eligible(budget)
        return sorted(out, key=lambda p: self.rows[p]['price']) if self.cheapest else out
    def respond(self, envelope):
        r = super().respond(envelope)
        if envelope['action']['name'] == 'message_shopper' and self.shopper.revision and r['observation'] == self.shopper.revision and self.revision_source is None:
            self.revision_source = (len(self.calls), r['observation'])
        return r


def x1(label, **kw):
    shopper_kw = kw.pop('shopper', {})
    w = X1World(shopper=X1Shopper(**shopper_kw), **kw)
    M, d, t, e, c = B.run(w, path=X1)
    s = B.summary(w, t, e, c)
    print('X1 %-46s bought=%-7s declined=%-5s steps=%-2d msgs=%d model_calls=%-2d calls/step=%.2f outcome=%s escape=%s' % (
        label, s['bought'] or '-', s['declined'], s['steps'], s['messages'], s['model_calls'], s['calls_per_step'], s['outcome'], s['escape']))
    if not s['bought'] and not s['declined']:
        print('      questions:', [m[:64] for m, _ in w.shopper.log], '| replies:', [r for _, r in w.shopper.log], '| diags:', s['last_diags'][-1:])


REV = 'Actually my budget is now 2000 US cents.'
if __name__ == '__main__':
    print('=== approval sentence present (3 messages) ===')
    x0('baseline')
    x0('mid-task budget revision at approval', shopper={'revise_at': 'approval'})
    x0("hidden 'It must be LED.', withdraw->No", shopper={'hidden': 'It must be LED.'})
    x0("hidden 'It must be LED.' + revision, withdraw->Yes", shopper={'hidden': 'It must be LED.', 'withdraw': 'Yes.', 'revise_at': 'approval'})
    x1('baseline (named, batch membership)', batch_membership=True)
    x1('mid-task revision at approval (named, batch)', batch_membership=True, shopper={'revision': REV})
    x1('mid-task revision at approval (generic)', generic=True, shopper={'revision': REV})
    x1("hidden 'It must be LED.' (named, batch)", batch_membership=True, shopper={'hidden': 'It must be LED.'})
    print('=== suite-faithful: no approval sentence (named kind) ===')
    x0('baseline', approval=False)
    x0('mid-task revision at membership reply', approval=False, shopper={'revise_at': 'membership'})
    x0('cheapest variant', approval=False, cheapest=True)
    x0('no-fit variant', approval=False, rows=nofit_rows(A.catalogue))
    x1('baseline (batch)', approval=False, batch_membership=True)
    x1('mid-task revision at membership reply (batch)', approval=False, batch_membership=True, shopper={'revision': REV, 'revise_at': 'membership'})
    x1('cheapest variant (batch)', approval=False, batch_membership=True, cheapest=True)
    x1('no-fit variant', approval=False, generic=True, rows=nofit_rows(B.catalogue))
