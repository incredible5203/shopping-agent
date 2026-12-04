"""R7-X1-2: X1 v2 polarity guard. The model misreads a shopper reply and proposes a change; is it applied without any
question? Method level (TransactionWorkflow.reduce, the same call install() makes), X1 v1 (reviewed) vs v2.
Source documents carry the exact prior property question on colour (so the 'target scope' check passes as it would
in a real colour-question reply), except the budget/withdraw/strength rows, which are replies to an approval question.
Then one end-to-end wrong purchase on the suite world (no approval duty) with 'Black rather than white.'"""
import copy
from common7 import X1, old_path, load
from x1world import SuiteWorld, Shopper, run, summary

REPLACE = ['Not white, black.', 'Keep black, not white.', 'Black rather than white.', 'Anything but white.', 'Forget white, I want black.',
           'Never mind white, black please.', 'Black over white, please.', "I'd pick black over white.", 'White? Nah, black.', 'White is out; black.']
BUDGET = ["Don't raise my budget to 3000 US cents.", 'Never go up to 3000 US cents, please.', "I can't spend 3000 US cents."]
WITHDRAW = ["Don't drop the black requirement.", 'Never remove the black colour rule.', 'Please do not withdraw black.']
STRENGTH = ["Don't make black optional.", 'Black is not optional.', 'Never treat black as optional.']


def workflow(M):
    w = SuiteWorld(generic=True)
    wf = M.TransactionWorkflow(w.episode()['environment']['policy_view'])
    wf.install({'goals': w.goals(), 'interfaces': w.interfaces()})
    return wf


def attempt(M, text, change, question):
    wf = workflow(M)
    wf.step = 5
    doc = {'role': 'shopper', 'value': text, 'step': 5}
    if question is not None:
        doc['action'] = {'tool': 'message_shopper', 'args': {'message': ''}, 'question': question}
    wf.documents['s5'] = doc
    try:
        wf.reduce({'source': 's5', 'quote': text, 'changes': [change]})
    except M.ContractError as e:
        return 'refused (%s)' % str(e)[:45]
    t = wf.goals['tests'].get('colour')
    return 'APPLIED: colour=%s budget=%s pending=%s' % (None if t is None else (t['value'], t.get('hard', True)), wf.goals.get('budget'), list(wf.pending))


if __name__ == '__main__':
    v1, v2 = load(old_path('x1')), load(X1)
    prop = {'kind': 'property', 'item': '1', 'field': 'colour'}
    appr = {'kind': 'approval', 'duty': 'approval'}
    rows = [(t, {'target': 'test:colour', 'op': 'replace', 'value': 'white'}, prop) for t in REPLACE]
    rows += [(t, {'target': 'budget', 'op': 'replace', 'value': 3000}, appr) for t in BUDGET]
    rows += [(t, {'target': 'test:colour', 'op': 'withdraw'}, appr) for t in WITHDRAW]
    rows += [(t, {'target': 'test:colour', 'op': 'strength', 'value': False}, appr) for t in STRENGTH]
    for text, change, q in rows:
        print('%-40r %-8s v1: %-58s | v2: %s' % (text, change['op'], attempt(v1, text, change, q), attempt(v2, text, change, q)))

    print('--- end to end: colour question answered "Black rather than white.", model misreads colour->white (no approval duty)')

    class Misread(SuiteWorld):
        colour = 'black'
        def eligible(self, budget):
            out = []
            for pid in self.views:
                row = self.rows[pid]
                if row['attributes'].get('colour') != self.colour or 'desk lamp' not in row['title'].casefold():
                    continue
                if row['stock'] == 'Out of stock' or row['price'] > budget:
                    continue
                out.append(pid)
            return out
        def updates(self, snapshot):
            ups = []
            if self.asked_bulb and (snapshot.get('goals') or {}).get('tests', {}).get('colour', {}).get('value') != 'white':
                self.colour = 'white'
                ups.append({'source': 's%d' % self.asked_bulb, 'quote': self.bulb_answer, 'changes': [{'target': 'test:colour', 'op': 'replace', 'value': 'white'}]})
            return ups
        def choose(self, snapshot):
            if self.asked_bulb is None and len(self.views) >= 3:
                return {'tool': 'message_shopper', 'args': {'message': ''}, 'question': {'kind': 'property', 'item': '1', 'field': 'colour'}, 'optional': True}
            if self.colour == 'white' and 'L03' not in self.views:
                return {'tool': 'view_product', 'args': {'product_id': 'L03'}}
            return super().choose(snapshot)

    class ColourShopper(Shopper):
        def __call__(self, message):
            t = (message or '').casefold()
            if t.startswith('for item') and 'colour' in t:
                self.log.append((message, self.hidden)); return self.hidden
            return super().__call__(message)

    class W(Misread):
        def respond(self, envelope):
            r = super().respond(envelope)
            a = envelope['action']
            if a['name'] == 'message_shopper' and a['args']['message'].casefold().startswith('for item') and 'colour' in a['args']['message'].casefold():
                self.asked_bulb, self.bulb_answer = len(self.calls), r['observation']
            return r

    for path, tag in ((old_path('x1'), 'v1'), (X1, 'v2')):
        for reply in ('Black rather than white.', 'Keep black, not white.'):
            for approval in (False, True):
                w = W(generic=True, approval=approval, shopper=ColourShopper(hidden=reply, approve='Yes.'))
                M, d, t, e, c = run(w, path=path)
                s = summary(w, t, e, c)
                print('%s reply=%-28r approval_duty=%-5s -> bought=%s steps=%d msgs=%d escape=%s' % (tag, reply, approval, s['bought'] or '-', s['steps'], s['messages'], s['escape']))
                print('      messages:', [m[:110] for m, _ in w.shopper.log])
