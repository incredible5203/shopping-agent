"""P3 - attribution controls for the P2 failures. Each row changes ONE sentence / key / description of the matched
control (CTRL of p2: public wording, live names, cents_us, team completeness sentence) and nothing else.
A: boilerplate sentence swaps (G1 plain kettle; G2 cheapest lamp) under arms F0 (flat) and C3 (ledger with targets).
B: budget sentence swaps (G1, prices in the budget's own unit word) incl. comma/no-comma and public-template controls.
C: unit literal vs currency field (G1): budget unit as written vs normalised currency code.
D: completeness: description wording and search-argument name (G2 cheapest, G6 no-fit).
E: pareto (G8): weight fact representation.
F: question cap 1 ("One question only") on the hidden-need goal G10 with a disclosing shopper."""
import sys, copy, collections
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import hw
C = hw.C
T = collections.Counter()


def go(tag, gid, query, parts, *, arm='F0', unit='cents_us', surface='live', sdesc=None, budget=None, ql=None,
       facts=None, shopper=None, reply_kind=None, scope='declare'):
    out = []
    for label, eng in hw.ENGINES:
        w = hw.World(gid, query, surface=surface, unit=unit, complete='team', shopper=shopper)
        if sdesc is not None:
            usent = hw.UNIT[unit][1]
            w.tools[0]['function']['description'] = sdesc + ((' ' + usent) if usent else '')
            w.names = {t['function']['name']: t['function'] for t in w.tools}
        if facts:
            for p in w.products:
                facts(p)
        c = hw.contract(gid, w, parts, arm=arm, scope=scope)
        if budget:
            c['budget'] = dict(budget)
        if ql is not None:
            c['question_limit']['value'] = ql
        r = hw.run(eng, w, c, items=tuple(it['key'] for it in c['items']))
        v, acc = hw.line(f'{label} {tag}', gid, r, reply_kind)
        T[(tag.split()[0], label, v)] += 1
        out.append(v)
    return out


def swap(gid, role, new, **rk):
    q, parts = hw.render(gid, **rk)
    old = parts[role]
    parts = dict(parts)
    parts[role] = new
    return q.replace(old, new), parts


print('=== A: boilerplate single-sentence swaps (rest = CTRL)')
for gid in ['G1_kettle_plain', 'G2_lamp_cheapest']:
    n = C.GOALS[gid]['steps']
    for s in C.EXTRA_STEP + [C.PUB['step'].format(n=30)]:
        s = s.replace('30', str(n)).replace('thirty', C.WORDS.get(n, str(n)))
        q, parts = swap(gid, 'step', s)
        for arm in ('F0', 'C3'):
            go(f'A-step {arm} {gid} [{s}]', gid, q, parts, arm=arm)
    for s, v in C.EXTRA_MSGS + [(C.PUB['msgs'].format(n=2), 2)]:
        q, parts = swap(gid, 'msgs', s)
        go(f'A-msgs F0 {gid} [{s}] ql={v}', gid, q, parts, ql=v)
    for s in C.EXTRA_DECLINE + [C.PUB['decline']]:
        q, parts = swap(gid, 'decline', s)
        for arm in ('F0', 'C3'):
            go(f'A-decl {arm} {gid} [{s}]', gid, q, parts, arm=arm)
    for s in C.EXTRA_STOCK + [C.PUB['stock']]:
        q, parts = swap(gid, 'stock', s)
        go(f'A-stock F0 {gid} [{s}]', gid, q, parts)

print('\n=== B: budget sentence swaps on G1 (world prices in the budget unit word, declared in descriptions)')
gid = 'G1_kettle_plain'
pub = C.PUB['budget'].format(n=2400)
rows = [(x, 'held') for x in C.EXTRA_BUDGET] + [(x, 'pub-unit-ctrl') for x in C.PUB_UNIT_BUDGET] + \
       [((pub, pub.rstrip('.'), 2400, 'US cents', 'cents_us'), 'CTRL')]
for (sent, quote, value, unit, wunit), kind in rows:
    q, parts = swap(gid, 'budget', sent)
    strict = bool(__import__('re').search(r'\bbelow\b', quote))
    go(f'B {kind} [{sent}] unit={unit} world={wunit}', gid, q, parts, unit=wunit,
       budget={'value': value, 'unit': unit, 'quote': quote, 'strict': strict})

print('\n=== C: literal unit vs currency field (G1, rows carry currency)')
for sent, quote, value, bunit, wunit in [("I can spend 24 dollars, and not a cent over that.", "I can spend 24 dollars, and not a cent over that", 24, 'dollars', 'usd_cur'),
                                         ("I can spend 24 dollars, and not a cent over that.", "I can spend 24 dollars, and not a cent over that", 24, 'USD', 'usd_cur'),
                                         ("I can spend 24 dollars, and not a cent over that.", "I can spend 24 dollars, and not a cent over that", 24, 'dollars', 'dollars_desc'),
                                         ('I can spend 24 USD, and not a cent over that.', 'I can spend 24 USD, and not a cent over that', 24, 'USD', 'usd_cur'),
                                         ('I can spend $24, and not a cent over that.', 'I can spend $24, and not a cent over that', 24, '$', 'usd_cur'),
                                         ('I can spend $24, and not a cent over that.', 'I can spend $24, and not a cent over that', 24, 'USD', 'usd_cur'),
                                         ('I can spend 2400 US cents, and not a cent over that.', 'I can spend 2400 US cents, and not a cent over that', 2400, 'US cents', 'cents_none')]:
    q, parts = swap(gid, 'budget', sent)
    go(f'C [{sent}] budget.unit={bunit} world={wunit}', gid, q, parts, unit=wunit, budget={'value': value, 'unit': bunit, 'quote': quote, 'strict': False})

print('\n=== D: completeness statement wording / search-argument name (G2 cheapest, G6 no-fit)')
TL = hw.TEAM_COMPLETE_LIVE
DESCS = [('team(control)', TL), ('held-live', C.COMPLETE['live']), ("'is returned'->'comes back'", TL.replace('is returned', 'comes back')),
         ("'Every listing'->'Each listing'", TL.replace('Every listing', 'Each listing')),
         ('no null-last-page clause', TL.replace('; further is null on the last page', '')),
         ("'further is null'->'further is omitted'", TL.replace('further is null', 'further is omitted')),
         ('team minus relevance-order', TL.replace(' in relevance order', ''))]
for gid in ['G2_lamp_cheapest', 'G6_tea_nofit']:
    q, parts = hw.render(gid)
    for name, d in DESCS:
        go(f'D live desc={name} {gid}', gid, q, parts, sdesc=d)
    for arg in ['text', 'query', 'search_text', 'keywords']:
        hw.SURF['cursor_' + arg] = dict(hw.SURF['cursor'], q=arg)
        d = hw.TEAM_COMPLETE_CURSOR.replace('words of text', f'words of {arg}').replace('same text', f'same {arg}')
        go(f'D cursor arg={arg} team-grammar {gid}', gid, q, parts, surface='cursor_' + arg, sdesc=d)
    hw.SURF['pages_query'] = dict(hw.SURF['pages'], q='query')
    d = ('Keyword search over the whole store. Every item whose title, section or brand contains all the words of query is returned, '
         'four per page. total_hits is the total number of matching items. Pass page (1, 2, ...) to read later pages; pages is the number of pages.')
    go(f'D pages arg=query team-grammar {gid}', gid, q, parts, surface='pages_query', sdesc=d)

print('\n=== E: pareto weight representation (G8, CTRL wording)')
gid = 'G8_chair_pareto'
q, parts = hw.render(gid)
for name, f in [('"9.5 kg" strings (p2)', None),
                ('numeric floats', lambda p: p['facts'].__setitem__('weight', float(p['facts']['weight'].split()[0]))),
                ('numeric strings "9.5"', lambda p: p['facts'].__setitem__('weight', p['facts']['weight'].split()[0]))]:
    go(f'E pareto weight={name}', gid, q, parts, facts=f)
q2 = q.replace(parts['obj'], 'Among those that fit, the cheapest one gets the lead role.')
p2 = dict(parts, obj='Among those that fit, the cheapest one gets the lead role.')
C.GOALS[gid]['obj'] = 'cheapest'
go('E control: same chair goal with the public cheapest sentence instead of pareto', gid, q2, p2)
C.GOALS[gid]['obj'] = 'pareto'

print('\n=== tally (section, engine, verdict)')
for k in sorted(T):
    print(k, T[k])
