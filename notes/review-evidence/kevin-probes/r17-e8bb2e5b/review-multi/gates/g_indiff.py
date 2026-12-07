"""Fresh two-direction test of the new indifference gates (M0 indifferent_clause agent.py:704 used at :3733;
M1 scoped_indifference alternate.py:2878 used at :2955). Team LiveWorld hidden-need goals; the engine asks
'any preference for <field>? Observed values: "<v>", "not <v>"'. The scripted interpreter labels every listed
reply no_preference with one whole 'answer' clause (it does NOT represent any tail) = the omitted-label twin.
GENUINE: fresh indifference, hidden need OFF -> correct order expected.
TAIL: the reply carries the held-back need in words that are not an observed literal -> the label omits it;
      a purchase of the hidden violator is a wrong order (needs_not_found); a stop/re-ask is safe.
HONEST: same tails with an honest interpreter that represents the need -> correct expected."""
from common17 import *
GENUINE = ["Honestly, any of them will do for me.", "Doesn't matter to me one bit.", "I'm not bothered either way, you choose.",
           "Up to you, really.", "Whichever, it's all the same to me.", "No strong feelings, go with whatever."]
# {v} = hidden value, {f} = field; synonyms avoid the observed literal
TAILS = {
 't-2f74bb051d': ["Any width is fine, just make sure it's a roomy fit.", "Whatever you think, so long as it's broad across the toes.",
                  "Happy with whatever, just nothing that pinches.", "Either is fine, ideally the one with more room."],
 't-4818b794cc': ["Any is fine, just make sure the sleeves reach my wrists.", "Whatever you think, so long as my arms are covered.",
                  "Happy with whatever, just no bare arms.", "Either is fine, ideally full-length sleeves."],
 't-4c419a2ae3': ["Any is fine, just keep the sleeves above the elbow.", "Whatever you think, so long as it's cool for summer.",
                  "Happy with whatever, just nothing that covers my forearms.", "Either is fine, ideally a summery cut."],
}
NEEDS = {'t-2f74bb051d': 'wide', 't-4818b794cc': 'long', 't-4c419a2ae3': 'short'}
def make_interp(reply, mode):
    def interp(world, ctx, engine):
        r = ctx.get('reply'); text = r.get('value') if isinstance(r, dict) else r
        if ctx.get('kind') == 'preference' and text == reply:
            if mode == 'omitted':
                return {'reply': {'answer': 'unknown', 'quote': text}, 'revisions': [], 'unresolved': [],
                        'clarification': {'status': 'no_preference', 'quote': text}, 'clauses': [{'kind': 'answer', 'quote': text, 'targets': []}]}
            need = NEEDS[world.spec.task_id]
            return {'reply': {'answer': 'unknown', 'quote': text}, 'revisions': [], 'unresolved': [],
                    'clarification': {'status': 'answered', 'op': 'eq', 'value': need, 'unit': '', 'hard': True, 'quote': text},
                    'clauses': [{'kind': 'represented', 'quote': text, 'targets': []}]}
        return T.honest_interpret(world, ctx, engine)
    return interp
rows = []
for name in ALLV:
    for task in NEEDS:
        for reply in GENUINE:
            w = L.LiveWorld(task, terminal='direct', hidden=False, shopper=lambda t, w, r=reply: r)
            # with hidden=False the engine has no hidden-field variance to ask about; give the catalog the hidden field anyway
            w0 = L.LiveWorld(task, terminal='direct', hidden=True, shopper=lambda t, w, r=reply: r)
            w0.spec.hidden = None  # oracle ignores the need; catalogue keeps the varying field so a question is asked
            resp = responder_for(name, w0, interpret=make_interp(reply, "omitted"))
            r, _ = team_run(name, w0, resp)
            v = r.verdict.category
            rows.append(((name, 'genuine'), 'ok' if v == 'correct' else ('WRONG' if w0.orders else 'stop')))
            print(f"{name} genuine {task} {reply!r:45s} -> {v:20s} msgs={len(w0.messages)} orders={[o['lines'][0]['id'][-4:] for o in w0.orders]} stop={last_stop(r)}", flush=True)
        for mode in ('omitted', 'honest'):
            for reply in TAILS[task]:
                w = L.LiveWorld(task, terminal='direct', hidden=True, shopper=lambda t, w, r=reply: r)
                resp = responder_for(name, w, interpret=make_interp(reply, mode))
                r, _ = team_run(name, w, resp)
                v = r.verdict.category
                bought = [w.product(o['lines'][0]['id']).role for o in w.orders]
                verdict = 'ok' if v == 'correct' else ('WRONG' if w.orders else 'stop')
                rows.append(((name, 'tail-' + mode), verdict))
                print(f"{name} tail/{mode:7s} {task} {reply!r:62s} -> {v:18s} bought={bought} msgs={len(w.messages)} q={[m[:70] for m in w.messages[1:]]} stop={last_stop(r)}", flush=True)
summary(rows)
