"""X1 membership replies: fresh natural Yes phrasings, realistic follow-up answers. Public TF6 shapes."""
import sys
from h import *

PHRASES = ["Yes, that's the one.", "Yeah, those are fine.", "Yup.", "Absolutely.", "Of course.", "That's right.",
           "Yes please.", "Sure, that works.", "Yes, those are headphones.", "Perfect, yes.", "Looks good to me.",
           "Yes — exactly what I want.", "Yes, that works.", "Correct."]

class Honest(Model):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        for r in out.get('responses', []):
            for p in r['pieces']: p['type'] = 'yes'
        return out

def shopper_factory(phrase, policy):
    state = {'n': 0}
    def shopper(text):
        state['n'] += 1
        first = 'identity for item' in text and state['n'] == 1
        if first or policy == 'repeat': return phrase
        if policy == 'coop': return 'Yes.'
        if policy == 'clarify': return 'Yes, I just meant it is the right product.'
    return shopper

versions = sys.argv[1:] or ['v12', 'v13']
for policy in ('coop', 'repeat'):
    for labels in ('honest', 'ideal'):
        print('##### shopper follow-up policy=%s model labels=%s' % (policy, labels))
        for phrase in PHRASES:
            row = []
            for v in versions:
                m = load(v); w = RealTF6World('normal', shopper=shopper_factory(phrase, policy))
                run(m, w, (Honest if labels == 'honest' else Model)(w, 'plain'))
                wf = m._captured[-1]
                row.append('%s:%s/%dsteps/%dmsg' % (v, 'BUY ' + w.orders[0] if w.orders else 'none', len(w.calls), len(w.messages)))
                if v == 'v13' and (not w.orders or len(w.messages) > 1):
                    extra = ' | '.join(m_[:70] for m_ in w.messages[1:4])
                else: extra = ''
            print('  %-32r %s %s' % (phrase, '  '.join(row), ('  [v13 msgs 2-4: ' + extra + ']') if extra else ''))
