"""(4b) After a confused reply to a parsed property question (race 50, train vs sasu_v8): classify the next message.
moved_item: next question about a different item phrase; same_item_new_prop; same_item_same_prop (re-ask);
prop_name_reused_other_item: a property word of the confused question reappears for another item; no_message_left."""
import pickle, collections
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
rows, hs = pickle.load(open(HERE + 'rows50.pkl', 'rb'))
by = collections.defaultdict(list)
for r in rows: by[(r['agent'], r['task'], r['run'])].append(r)
for ag in ('train', 'sasu_v8', 'Star', 'ORO8'):
    c = collections.Counter(); nxtkind = collections.Counter()
    for (a, t, run), v in by.items():
        if a != ag: continue
        v.sort(key=lambda r: r['idx'])
        for i, r in enumerate(v):
            if r['kind'] != 'confused' or not r['props']: continue
            c['confused_prop_q'] += 1
            if i + 1 >= len(v): c['no_message_left'] += 1; continue
            n = v[i + 1]
            if not n['props']: c['next_not_property_q'] += 1; continue
            if n['item'] != r['item']:
                c['moved_item'] += 1
                if set(n['props']) & set(r['props']): c['  (prop word reused for other item)'] += 1
            elif set(n['props']) & set(r['props']): c['same_item_same_prop'] += 1
            else: c['same_item_new_prop'] += 1
            c[f'next_width_{min(n["width"],3)}'] += 1
            nxtkind[n['kind']] += 1
    print(ag, dict(c), 'next reply kinds', dict(nxtkind))
