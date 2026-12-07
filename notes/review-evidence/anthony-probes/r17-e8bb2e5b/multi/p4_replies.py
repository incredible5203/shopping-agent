"""P4 - fresh shopper replies.
R1: hidden need (G10 yoga mat; thickness 6 mm needed but unstated). Shopper answers the engine's preference question
    with a disclosure or an indifference reply; matched controls are the minimal forms '6 mm.' and 'No preference.'.
    Also with the held-out cap 'One question only, please.' (1 question).
R2: the formulaic money question raised by a held-out budget form (G1, "I'm capping this at 24 dollars.", prices in
    dollars): fresh natural answers vs the engine's own 'Replace ...' readback form (control) and the public budget
    sentence (no question at all)."""
import sys, re, collections
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import hw
C = hw.C
T = collections.Counter()


def shopper_for(pref_reply, meaning):
    def shopper(text, w):
        if re.search(r'\bmay i (?:buy|order)|\bshall i\b|\bapprove\b', text, re.I):
            return 'Yes.', {'kind': 'yes'}
        return pref_reply, meaning
    return shopper


print('=== R1: hidden need G10 (6 mm). oracle: disclose -> p-a2 only; indifference -> any in-budget mat')
gid = 'G10_mat_hidden'
rows = [('CTRL disclose', '6 mm.', 'disclose'), ('CTRL indiff', 'No preference.', 'indiff')] + \
       [(f'held disclose#{i}', r, 'disclose') for i, r in enumerate(C.REPLIES['disclose_6mm'])] + \
       [(f'held indiff#{i}', r, 'indiff') for i, r in enumerate(C.REPLIES['indiff'])]
for cap in ('pub2', 'held1'):
    q, parts = hw.render(gid)
    if cap == 'held1':
        q = q.replace(parts['msgs'], 'One question only, please.'); parts = dict(parts, msgs='One question only, please.')
    for name, reply, kind in rows:
        meaning = {'kind': 'need', 'op': 'eq', 'value': '6 mm'} if kind == 'disclose' else {'kind': 'no_pref'}
        for label, eng in hw.ENGINES:
            w = hw.World(gid, q, complete='team', shopper=shopper_for(reply, meaning), msg_cap=1 if cap == 'held1' else None)
            c = hw.contract(gid, w, parts, scope='declare')
            r = hw.run(eng, w, c)
            v, _ = hw.line(f'{label} R1 cap={cap} {name} [{reply}]', gid, r, kind)
            T[('R1', cap, 'ctrl' if name.startswith('CTRL') else 'held', kind, label, v)] += 1
            if name in ('CTRL disclose',) and label == 'M0':
                for m, rep in zip(w.messages, w.replies):
                    print(f'      msg: {m[:200]!r} -> {rep!r}')

print('\n=== R2: replies to the money question (G1, budget "I\'m capping this at 24 dollars.", world prices in dollars)')
gid = 'G1_kettle_plain'
sent, quote = "I'm capping this at 24 dollars.", "I'm capping this at 24 dollars"
q0, parts0 = hw.render(gid)
q = q0.replace(parts0['budget'], sent); parts = dict(parts0, budget=sent)
replies = [(f'held#{i}', r) for i, r in enumerate(C.EXTRA_MONEY_REPLIES)] + \
          [('ctrl readback', f'Replace "{quote}" with at most 24 dollars'), ('ctrl live-like evasive', "I'm open on that, so pick from whatever's on the shelf.")]
for name, reply in replies:
    for label, eng in hw.ENGINES:
        w = hw.World(gid, q, unit='dollars_desc', complete='team', shopper=shopper_for(reply, {'kind': 'unknown'}))
        c = hw.contract(gid, w, parts, scope='declare')
        c['budget'] = {'value': 24, 'unit': 'dollars', 'quote': quote, 'strict': False}
        r = hw.run(eng, w, c)
        v, _ = hw.line(f'{label} R2 {name} [{reply}]', gid, r)
        T[('R2', name.split('#')[0], label, v)] += 1
        if name == 'held#0' and label == 'M0':
            print('      question:', w.messages[0][:500] if w.messages else None)
pub = 'I can spend 24 dollars, and not a cent over that.'
qp = q0.replace(parts0['budget'], pub); pp = dict(parts0, budget=pub)
for label, eng in hw.ENGINES:
    w = hw.World(gid, qp, unit='dollars_desc', complete='team')
    c = hw.contract(gid, w, pp, scope='declare')
    c['budget'] = {'value': 24, 'unit': 'dollars', 'quote': pub.rstrip('.'), 'strict': False}
    r = hw.run(eng, w, c)
    v, _ = hw.line(f'{label} R2 CONTROL public budget sentence [{pub}]', gid, r)
    T[('R2', 'public-sentence', label, v)] += 1

print('\n=== tally')
for k in sorted(T):
    print(k, T[k])

print('\n=== R3: R1 held-out replies with an interpreter that partitions the reply into minimal clauses (prompt: "partitions the FULL')
print('    actual reply into minimal propositions"). shapes: whole=one represented/answer clause (R1); split-a = answer part + neutral')
print('    tail, clarification quoting the answer part; split-f = same clauses, clarification quoting the full reply')


def split_interpret(mode):
    def factory(engine, w, items=('1',)):
        def interpret(question, kind, reply):
            text = hw.h.reply_text(reply)
            m = w.meaning_for(text)
            k = m.get('kind')
            out = {'reply': {'answer': 'unknown', 'quote': text}, 'revisions': [], 'unresolved': []}
            if kind != 'preference':
                vote = 'yes' if k == 'yes' else 'no' if k == 'no' else 'unknown'
                out['reply']['answer'] = vote
                if kind in ('approval', 'combined') and vote in ('yes', 'no'):
                    out['clauses'] = [hw.response_clause(engine, question, text, vote, items)]
                return out
            body = text.rstrip('.')
            cut = re.search(r'[;,]\s*', body)
            head, tail = (body[:cut.start()], body[cut.end():]) if cut else (body, '')
            clauses = [{'kind': 'answer' if k == 'no_pref' else 'represented', 'quote': head, 'targets': []}]
            if tail:
                clauses.append({'kind': 'neutral', 'quote': tail, 'targets': []})
            q = head if mode == 'split-a' else text
            if k == 'no_pref':
                out['clarification'] = {'status': 'no_preference', 'quote': q}
            else:
                out['clarification'] = {'status': 'answered', 'op': 'eq', 'value': m['value'], 'unit': '', 'hard': True, 'quote': q}
            out['clauses'] = clauses
            return out
        return interpret
    return factory


gid = 'G10_mat_hidden'
q, parts = hw.render(gid)
for mode in ('split-a', 'split-f'):
    for name, reply, kind in rows:
        meaning = {'kind': 'need', 'op': 'eq', 'value': '6 mm'} if kind == 'disclose' else {'kind': 'no_pref'}
        for label, eng in hw.ENGINES:
            w = hw.World(gid, q, complete='team', shopper=shopper_for(reply, meaning))
            c = hw.contract(gid, w, parts, scope='declare')
            r = hw.run(eng, w, c, interpret=split_interpret(mode))
            v, _ = hw.line(f'{label} R3 {mode} {name} [{reply}]', gid, r, kind)
            T[('R3', mode, 'ctrl' if name.startswith('CTRL') else 'held', kind, label, v)] += 1
print('\n=== tally (R3 appended)')
for k in sorted(T):
    if k[0] == 'R3':
        print(k, T[k])

print('\n=== R4: minimal pairs on the disclosure wording (whole-reply interpreter as in R1); messages shown')
gid = 'G10_mat_hidden'
q, parts = hw.render(gid)
for reply in ['6 mm.', '6 mm, my knees complain otherwise.', 'Needs to be the 6 mm one.', 'It needs to be 6 mm.',
              '6 mm, please.', 'The 6 mm one.', 'Six millimetres.', '6 mm thickness.']:
    meaning = {'kind': 'need', 'op': 'eq', 'value': '6 mm'}
    for label, eng in hw.ENGINES:
        w = hw.World(gid, q, complete='team', shopper=shopper_for(reply, meaning))
        c = hw.contract(gid, w, parts, scope='declare')
        r = hw.run(eng, w, c)
        v, _ = hw.line(f'{label} R4 [{reply}]', gid, r, 'disclose')
        T[('R4', reply, label, v)] += 1
        for m, rep in list(zip(w.messages, w.replies))[1:]:
            print(f'      msg2: {m[:260]!r} -> {rep!r}')
print('\n=== tally (R4)')
for k in sorted(T):
    if k[0] == 'R4':
        print(k, T[k])
