"""P03 - the two "I've got N US cents to spend" goals: compile -> money-debt clarification route end to end.
Shopper replies (to the engine's own monetary question) are plausible free-text answers; parsing is deterministic in
both engines (no interpreter inference on the money reply for M0; M1 as wired). Matched control: the same goal with only
the budget clause's verb phrase changed to "I can spend N US cents".
Tools: most favourable guessed schema (quantity add, checkout, 'Prices are in US cents.')."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import lw

REPLIES = {
    'R1 evasive(live-like)': "I'm open on that, so pick from whatever's on the shelf.",
    'R2 natural upper': '{v} US cents is my upper limit, not a cent over.',
    'R3 label': 'Upper limit: {v} US cents.',
    'R4 at most': 'At most {v} US cents.',
    'R5 restate source': '{src}.',
    'R6 most I pay': "The most I'll pay is {v} US cents.",
    'R7 engine readback': "It is an upper limit: at most {v} US cents, and exactly {v} US cents is fine.",
    'R8 replace form': 'Replace "{src}" with at most {v} US cents',
}
for g in ['lollipop_ivegot', 'cola_sugarfree_ivegot']:
    spec = lw.GOALS[g]
    query = lw.q(spec['task'])
    print(f'\n=== {g} {spec["task"]} | {spec["bq"]!r}')
    for name, tmpl in REPLIES.items():
        reply = tmpl.format(v=spec['bv'], src=spec['bq'])
        def shopper(text, w, reply=reply):
            return reply, {'kind': 'unknown'}
        for label, eng in lw.ENGINES:
            tools = lw.make_tools(search='cents')
            w = lw.LiveWorld(query, lw.catalogue(g), tools=tools, shopper=shopper)
            r = lw.run(eng, w, lw.compiler(lw.contract(g, tools, unit_cents=True)))
            lw.line(f'{label} {name}', r)
            if name.startswith('R1') and w.messages:
                print('      question:', w.messages[0][:400])
    # matched control: only the verb phrase of the budget clause changes
    bq2 = spec['bq'].replace(f"I've got {spec['bv']} US cents to spend", f"I can spend {spec['bv']} US cents")
    q2 = query.replace(spec['bq'], bq2)
    for label, eng in lw.ENGINES:
        tools = lw.make_tools(search='cents')
        w = lw.LiveWorld(q2, lw.catalogue(g), tools=tools)
        r = lw.run(eng, w, lw.compiler(lw.contract(g, tools, unit_cents=True, query=q2, budget_quote=bq2)))
        lw.line(f'{label} CONTROL "{bq2[:40]}"', r)
