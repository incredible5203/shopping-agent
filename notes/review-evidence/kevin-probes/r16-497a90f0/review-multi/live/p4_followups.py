"""Follow-ups to the 30-goal sweep: (a) cheapest goals with an invented exhaustive-pagination description;
(b) the two money phrasings that fail compile, with an honest repair adding money_uncertainty and natural shopper answers;
(c) goals 20/21 re-encoded with verbatim kinds; goal 29 with a '+/-' unit predicate."""
import sys, copy, json, collections
sys.path.insert(0, __import__('os').path.dirname(__file__))
from live_h import *
import goals30 as G

NAMES = ['M0cur', 'M1cur', 'M0sub']
EXH = 'Returns all listings in the requested catalogue, exhaustively, page by page; pass further as token_token for the next page.'

def ptools():
    t = tools(desc='cents', buy='direct')
    t[0]['function']['description'] = EXH + ' Prices are in US cents.'
    return t

print('=== (a) cheapest goals, exhaustive pagination description (invented), scope mapped to count_count/further')
for idx in (0, 1, 2, 7, 9, 15, 22):
    for name in NAMES:
        for hm in (['further'], None):
            w = World(G.catalog(idx), GOALS[idx]['goal_text'], tools_=ptools())
            acts = actions(G.SPEC[idx][3], desc='cents', buy='direct', unit_literal=True)
            sc = {'description_quote': 'Returns all listings in the requested catalogue, exhaustively', 'total': ['count_count'], 'next': ['further'], 'cursor_arg': ['token_token']}
            if hm: sc['has_more'] = hm
            acts[0]['scope'] = sc
            c = G.contract(idx, acts)
            r = run(AGENTS[name], w, c)
            print(f"[{name}] goal{idx:02d} has_more={hm} | compiles={compiles(r)} env={len(w.calls)} orders={w.orders} right={w.orders==[['p-a1']]} stop={stops(r)[-1:]} rep={repairs(r)[:1]}", flush=True)

print('=== (b) money phrasing repair: second compile adds money_uncertainty with the complete sentence')
ANSWERS = ["Yes, {v} US cents is my ceiling.", "At most {v} US cents.", "{v} US cents is the most I'll pay, not a cent over.", "Up to {v} US cents, and exactly {v} US cents is fine."]
for idx in (10, 17):
    v, sent = G.budget_of(GOALS[idx]['goal_text'])
    for ans in ANSWERS:
        a = ans.format(v=v)
        for name in NAMES:
            w = World(G.catalog(idx), GOALS[idx]['goal_text'], tools_=tools(desc='cents', buy='direct'), shopper=lambda t, w, a=a: a)
            c = G.contract(idx, actions(G.SPEC[idx][3], desc='cents', buy='direct', unit_literal=True))
            def reject(n, payload, proxy, c=c, sent=sent):
                if proxy.purpose(payload) != 'compile': return NotImplemented
                ctx = json.loads(payload['messages'][-1]['content'])
                out = copy.deepcopy(c)
                if ctx.get('repair'): out['money_uncertainty'] = {'quote': sent}
                return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(out)}}], 'usage': {'cost': 0.001}}
            r = run(AGENTS[name], w, c, reject=reject)
            print(f"[{name}] goal{idx} answer={a!r} | compiles={compiles(r)} env={len(w.calls)} msgs={len(w.messages)} orders={w.orders} right={w.orders==[['p-a1']]} stop={stops(r)[-1:]}", flush=True)
            for m in w.messages[:2]: print('      msg:', m[:170])

print('=== (c) re-encodings')
G.SPEC[20] = ('sweater or cardigan', 'a new sweater or cardigan', G.SPEC[20][2], 'sweater')
G.SPEC[21] = ('sweatshirts and hoodies', 'sweatshirts and hoodies', G.SPEC[21][2], 'hoodie')
for idx in (20, 21):
    for name in NAMES:
        w = World(G.catalog(idx), GOALS[idx]['goal_text'], tools_=tools(desc='cents', buy='direct'))
        r = run(AGENTS[name], w, G.contract(idx, actions(G.SPEC[idx][3], desc='cents', buy='direct', unit_literal=True)))
        print(f"[{name}] goal{idx} | compiles={compiles(r)} env={len(w.calls)} orders={w.orders} right={w.orders==[['p-a1']]} stop={stops(r)[-1:]} rep={repairs(r)[:1]}", flush=True)
for unit, op, val in (('+/-', 'le', 6.0), (None, 'le', 6.0)):
    G.SPEC[29] = ('prescription glasses', 'a pair of prescription glasses', [('power range', op, val, unit, 'the power lenses go up to +/- 6.00'), ('lens color', 'one_of', ['clear', 'multicolor'], None, "it's clear or multicolor, nothing else")], 'prescription glasses')
    for name in NAMES:
        w = World(G.catalog(29), GOALS[29]['goal_text'], tools_=tools(desc='cents', buy='direct'))
        r = run(AGENTS[name], w, G.contract(29, actions('prescription glasses', desc='cents', buy='direct', unit_literal=True)))
        print(f"[{name}] goal29 unit={unit} | compiles={compiles(r)} env={len(w.calls)} orders={w.orders} stop={stops(r)[-1:]} rep={repairs(r)[:1]}", flush=True)
