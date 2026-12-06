"""Live no-preference wording (verbatim from mind/feedback bb3b9eb4) vs controls, with honest interpreter variants.
Dining goal, direct-buy tool (so the cart-noun gate is out of the way)."""
import copy, sys, re, json
sys.path.insert(0, __import__('os').path.dirname(__file__))
from live_h import *
from dining import CAT, Q, contract

LIVE = "No opinion from me on that one, shame; I'm happy with whatever turns up."
REPLIES = [LIVE, "Pick whichever you like, I won't be fussed.", "No preference.", "Whatever turns up is fine by me.", "I don't mind which material."]

def interp(mode):
    def f(question, kind, reply):
        text = h7.reply_text(reply)
        pieces = [p.strip() for p in re.split(r'(?<=[;.,])\s+', text) if p.strip()]
        out = {'reply': {'answer': 'unknown', 'quote': text}, 'revisions': [], 'unresolved': []}
        if kind == 'preference':
            out['clarification'] = {'status': 'no_preference', 'quote': text}
        if mode == 'answer-clauses':
            out['clauses'] = [{'quote': p.rstrip(';,'), 'kind': 'answer', 'targets': []} for p in pieces]
        elif mode == 'neutral-clauses':
            out['clauses'] = [{'quote': p.rstrip(';,'), 'kind': 'neutral', 'targets': []} for p in pieces]
        elif mode == 'whole-answer':
            out['clauses'] = [{'quote': text, 'kind': 'answer', 'targets': []}]
        return out
    return f

for desc in ('cents', 'plain'):
    for mode in ('no-clauses', 'whole-answer', 'answer-clauses', 'neutral-clauses'):
        for reply in REPLIES:
            for name in ('M0cur', 'M1cur'):
                w = World(CAT, Q, tools_=tools(desc=desc, buy='direct'), shopper=lambda t, w, r=reply: r)
                r = run(AGENTS[name], w, contract(desc=desc, buy='direct', unit_literal=(desc == 'cents')), interpret=interp(mode))
                print(f"[{name}] desc={desc} interp={mode} reply={reply!r} | orders={w.orders} msgs={len(w.messages)} env={len(w.calls)} stop={stops(r)[-1:]} err={r.error}", flush=True)
                if len(w.messages) > 1:
                    print('     2nd msg:', w.messages[1][:160])
