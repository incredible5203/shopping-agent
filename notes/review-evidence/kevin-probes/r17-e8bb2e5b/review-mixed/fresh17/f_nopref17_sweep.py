"""Step-limit sweep 1-30 for the X0 OMIT wrong-buy rows (rationale-carried need, no model label). Enforces the limit in the world."""
import sys, re, copy
A = '/work/_tensor/oro/private/oro/notes/review-evidence/anthony-probes/r15-62b7640/mixed'
sys.path.insert(0, A)
import hcat, x0h
if '--old' in sys.argv: x0h.AGENT = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/old/x0_497.py'
orig = x0h.Script.compile
def compile_(self, snap, _o=orig):
    p = _o(self, snap); p.pop('clarification_results', None); return p
x0h.Script.compile = compile_
query = 'I need a webcam at or below 3000 PHP, in stock. You can ask me at most 2 questions.'
for reply in ["Pick whichever you like, I've got no separate mic.", "Any of them will do, I'm on calls all day with no headset."]:
    res = []
    for n in range(1, 31):
        class W(x0h.World):
            def shopper(self, text, step):
                if re.search(r'requirement for (.+?)\?', text.casefold()):
                    self.property_replies.append(('microphone', None, step, reply)); return reply
                if 'withdraw' in text.casefold(): return 'No, it needs a built-in microphone.'
                return x0h.World.shopper(self, text, step)
            def respond(self, envelope):
                out = x0h.World.respond(self, envelope)
                if len(self.calls) >= self.max_steps: self.finished = True; out['finished'] = True
                return out
        w = x0h.run(W(products=hcat.catalogue('facts'), hidden={'microphone': 'built-in'}, qlimit=2, query=query, max_steps=n))
        res.append((n, w.verdict()[:24] + ' msgs=%d' % len(w.messages)))
    outs = {}
    for n, v in res: outs.setdefault(v, []).append(n)
    print('%-70s %s' % (reply, {k: (v[0], v[-1], len(v)) for k, v in outs.items()}))
