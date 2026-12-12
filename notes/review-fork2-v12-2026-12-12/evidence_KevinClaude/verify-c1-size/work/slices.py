import collections, pickle
ALL = pickle.load(open('rows.pkl', 'rb'))
def show(label, rows):
    c = collections.Counter(x['c'] for x in rows); n = len(rows)
    if n == 0:
        print(f'   {label:40s} n=0'); return
    print(f'   {label:40s} n={n:4d}  answered {c["answered"]/n:.0%}  paced {c["paced"]/n:.0%}  confused {c["confused"]/n:.0%}  other {(c["other"]+c["nopref"])/n:.0%}')
for race, rows in ALL.items():
    print(f'== race {race}: w2, subject first')
    sf = [x for x in rows if x['key'] == ('w2', 'subject first')]
    show('all', sf)
    show('first question about the item', [x for x in sf if x['first_item']])
    show('message index 0', [x for x in sf if x['idx'] == 0])
    show('message index >= 1', [x for x in sf if x['idx'] >= 1])
    by = collections.defaultdict(list)
    for x in sf:
        by[x['agent']].append(x)
    for a in sorted(by, key=lambda a: -len(by[a])):
        if len(by[a]) >= 5:
            show('agent ' + a, by[a])
    print(f'   -- w2, subject later')
    sl = [x for x in rows if x['key'] == ('w2', 'subject later')]
    show('all', sl)
    show('first question about the item', [x for x in sl if x['first_item']])
    for a in ('sasu_v8',):
        show('agent ' + a, [x for x in sl if x['agent'] == a])
    print(f'   -- w1, subject')
    s1 = [x for x in rows if x['key'] == ('w1', 'subject')]
    show('all', s1)
    by = collections.defaultdict(list)
    for x in s1:
        by[x['agent']].append(x)
    for a in sorted(by, key=lambda a: -len(by[a])):
        if len(by[a]) >= 5:
            show('agent ' + a, by[a])
