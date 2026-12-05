"""X0 membership replies on the team's TF6 fixture + ideal planner (exp_tf6): fresh natural Yes phrasings.
First reply to each membership question = phrase; follow-ups = 'Yes.' (coop) or the phrase again (repeat)."""
import sys, io, contextlib
import common, exp_tf6
from r3_tf6_world import RecordedTF6World
PHRASES = ["Yes, that's the one.", "Yeah, those are fine.", "Yup.", "Absolutely.", "Of course.", "That's right.",
           "Yes please.", "Sure, that works.", "Yes, those are headphones.", "Perfect, yes.", "Looks good to me.",
           "Yes — exactly what I want.", "Yes, that works.", "Correct."]
PATHS = {'v15': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py', 'v14': '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/old/x0_v14.py'}
orig_init = RecordedTF6World.__init__
CFG = {}
def init(self, mode='normal'):
    orig_init(self, mode)
    phrase, policy = CFG['phrase'], CFG['policy']
    def shopper(text, world):
        first = text.startswith('For your requested') or 'identity' in text
        if 'preference' in text.casefold() and not first: return 'No preference.'
        if first or policy == 'repeat': return phrase
        return 'Yes.'
    self.shopper = shopper
RecordedTF6World.__init__ = init
for policy in ('coop', 'repeat'):
    print('##### follow-up policy', policy)
    for phrase in PHRASES:
        CFG.update(phrase=phrase, policy=policy)
        row = []; detail = ''
        for v in ('v14', 'v15'):
            common.AGENT = PATHS[v]
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                w = exp_tf6.run('normal', verbose=True)
            row.append('%s:%s/%dsteps/%dmsg' % (v, w.outcome, len(w.calls), len(w.messages)))
            if v == 'v15': detail = ' | '.join(m[:80].replace('\n', ' ') for m in w.messages[:5])
        print('  %-30r %s\n      v15 msgs: %s' % (phrase, '  '.join(row), detail))
