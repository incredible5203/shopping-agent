"""Part 1C: v11's hearing layer and reply classifiers replayed offline over every race-49/50 shopper reply to a
train (fork, race 50 only) or sasu_v8 question.
Deterministic pieces run with the agents' own code (agents.py loads sasu/v8/v11 offline):
  - quiet gate (sasu = v0 = v8 code; v11 adds 'quiet only with a NO_PREFERENCE_CUE'), simulated per episode in order
    (applies only to messages asking <= 1 property, after the first hear read); known words rebuilt by absorbing every
    observation before the message into a v11 Loom (known_words AST-identical in all four);
  - v11 reply classifiers (HOLD_REPLY v8 == v11, CONFUSED_REPLY, deferred(): DEFER_REPLY/YES_START/YES_REPLY,
    YES_REPLY, NO_PREFERENCE_CUE);
  - grounding of a firm reply's reading: v8 grounded_needs, v11 grounded_needs (hear path, sizes = asked count),
    v11 gate path (by_value=True: _value_grounded incl. polarity, plus item name roots in the answer when >1 item).
The model reading of a firm reply is a proxy (named property + aligned value words, valuewords.py; 77/78 overlap with
the real readings in the fork's race_hear_probe)."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech')
import pickle, re, collections, json, agents, replies as R, valuewords as V
m8, m11, ms = agents.load('v8'), agents.load('v11'), agents.load('sasu')
DF = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech/data/firm_df.pkl', 'rb'))
AGENTS = sys.argv[1:] or ['train', 'sasu_v8']
def quiet(m, ep, q, a, v11):
    known = ep.known_words()
    asked = re.sub('\\b(?:what|which|would|you|like|for|the|please|tell|me|and|or)\\b', ' ', q, flags=re.I)
    mine = known | m._spelled(' '.join(re.findall('[A-Za-z0-9]+', asked)))
    said = m._spelled(' '.join(re.findall('[A-Za-z0-9]+', a)))
    if re.search('\\d', a) or said & mine or re.search(m.ASK_WORDS, a, re.I):
        return False
    if v11 and not re.search(m11.NO_PREFERENCE_CUE, a, re.I):
        return False
    return True
rows_all = []
for race in (49, 50):
    eps = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech/data/qa{race}.pkl', 'rb'))
    T = R.template_table(eps)
    F = V.Frames([(m['a'], e['task']) for e in eps for m in e['msgs'] if R.klass(m['a'], m['q'], T) == 'firm'])
    multi = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc1-data/r{race}_multi.pkl', 'rb'))
    for e in eps:
        if e['agent'] not in AGENTS or 'interaction' not in e:
            continue
        ep = agents.episode(m11, [('item', '', 1, [])])
        names = []
        reads = {'sasu': 0, 'v11': 0}
        mi = 0
        for s in e['interaction']:
            if s.get('shopper_message') is not None and mi < len(e['msgs']):
                msg = e['msgs'][mi]; mi += 1
                q, a = msg['q'], msg['a']
                parsed = R.parse(q)
                for it, _ in parsed:
                    if it and it not in names:
                        names.append(it)
                if names:
                    told = [x for it in ep.items for x in it.told]
                    ep.items = [m11.Item(n, '', 1, []) for n in names]
                    if told:
                        ep.items[0].told = told
                props = [p for _, ps in parsed for p in ps]
                size = len(props)
                k = R.klass(a, q, T)
                row = dict(race=race, agent=e['agent'], task=e['task'], run=e['run'], passed=e['passed'], multi=e['task'] in multi,
                           q=q, a=a, klass=k, size=size, propq=bool(parsed), n_items=len(parsed), cart_lines=msg['cart_lines'])
                # quiet gate simulation (only on property questions; hear() is what reads them)
                if parsed:
                    for ver in ('sasu', 'v11'):
                        qt = size <= 1 and reads[ver] >= 1 and quiet(ms if ver == 'sasu' else m11, ep, q, a, ver == 'v11')
                        row['quiet_' + ver] = qt
                        if not qt:
                            reads[ver] += 1
                # classifiers
                row['HOLD'] = bool(re.search(m11.HOLD_REPLY, a, re.I))
                row['CONFUSED'] = bool(re.search(m11.CONFUSED_REPLY, a, re.I))
                row['DEFER'] = ep.deferred(a)
                row['YES'] = bool(re.search(m11.YES_REPLY, a, re.I))
                row['NOPREF_CUE'] = bool(re.search(m11.NO_PREFERENCE_CUE, a, re.I))
                # firm reading proxy and grounding
                if k == 'firm':
                    named = R.names_prop(a, props) or R.names_prop(a, [p for p in re.split(r',|\bor\b', ' '.join(props))])
                    prop = (named or props or ['property'])[0]
                    item_no = 1
                    if len(parsed) > 1:
                        for n_, (it, ps) in enumerate(parsed, 1):
                            if prop in ps:
                                item_no = names.index(it) + 1 if it in names else 1
                    elif parsed and parsed[0][0] in names:
                        item_no = names.index(parsed[0][0]) + 1
                    vw, _ = F.value(a, e['task'], named or props, parsed[0][0] if parsed else '')
                    vw = V.core(vw, DF)
                    value = ' '.join(vw)
                    row['need'] = f'{prop}: {value}'
                    number = 0 if len(parsed) > 1 else item_no
                    heard = {'needs': [{'item': item_no, 'need': row['need'], 'points': False}]}
                    sent = [(number, q, a)]
                    for ver, m, kw in (('v8', m8, {}), ('v11', m11, {'sizes': [max(size, 1)]}), ('v11gate', m11, {'by_value': True})):
                        g = agents.episode(m, [(n, '', 1, []) for n in (names or ['item'])])
                        got = g.grounded_needs(sent if ver != 'v11gate' else [(0, q, a)], json.loads(json.dumps(heard)), **kw)
                        row['kept_' + ver] = bool(got.get('needs'))
                    row['polarity_ok'] = m11._polarity_agrees(value, a, m11._ground_parts(value)[1]) if vw else None
                    row['value_ok'] = m11._value_grounded(value, a) if vw else None
                    row['item_root_ok'] = len(names) <= 1 or bool(m11._roots(names[item_no - 1]) & m11._plain_words(a))
                    if row['need'] and ep.items:
                        ep.items[min(item_no, len(ep.items)) - 1].told.append(row['need'])
                rows_all.append(row)
            for c in s.get('calls') or []:
                ep.absorb(agents.normalize(m11, c.get('observation')))
out = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech/data/p1c_rows_' + '_'.join(AGENTS) + '.pkl'
pickle.dump(rows_all, open(out, 'wb'))
print('rows', len(rows_all), out)
