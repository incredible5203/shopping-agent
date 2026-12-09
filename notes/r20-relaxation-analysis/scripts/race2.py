import json, glob, collections, re, statistics
ids = json.load(open('race-raw/venus10_ids.json')); race_of = {r[3]: r[0] for r in ids}
RN = {'f2a67aca': 47, 'ce82f190': 48, '38f18d18': 46}
CONF = re.compile(r"lost me|come again|again\?|plain english|shorter words|jargon|not following|fog|one ear|blank on that|didn't catch|say that again|simpler|one at a time|one thing at a time|too much|slow down|what\?|huh", re.I)
NEED = re.compile(r"only accept|locked to|stays fixed|ruled out everything but|or I'm not interested|settled|closed, with|must be|has to be|nothing different", re.I)
NOPREF = re.compile(r"whichever|won't be fussed|open on that|no (real )?opinion|blank page|nothing in particular|any of them|haven't a favourite|anything works|any option suits|leave that open|choose for|surprise me|happy with whatev|go ahead and choose|not casting", re.I)
agg = collections.defaultdict(collections.Counter)
examples = collections.defaultdict(list)
for p in glob.glob('race-raw/feedback/*.json'):
    d = json.load(open(p)); r = RN[race_of[d['episode_result_id']]]
    cat = d['failure_category'] or 'passed'
    replies = [str(st.get('shopper_message') or '') for st in d['interaction'] if st.get('shopper_message')]
    conf = any(CONF.search(x) for x in replies)
    need = any(NEED.search(x) for x in replies)
    # cart lines at final checkout: count distinct ids added
    adds = set()
    for st in d['interaction']:
        for c in st['calls']:
            a = c['args'] or {}
            if re.search(r'cart|stash|bag|hold', c['tool_name'], re.I) and isinstance(a, dict):
                for v in a.values():
                    if isinstance(v, str) and v.startswith('p-'): adds.add(v)
    agg[r]['n'] += 1; agg[r]['cat:' + cat] += 1
    agg[r]['confused_reply'] += conf; agg[r]['need_reply'] += need
    agg[r]['conf&' + cat] += conf
    agg[r]['multi_line(>=2 ids added)'] += len(adds) >= 2
    agg[r]['steps>38'] += d['step_count'] > 38
    for x in replies:
        if not CONF.search(x) and not NOPREF.search(x) and len(examples[r]) < 12: examples[r].append(x[:160])
for r in sorted(agg):
    print('race', r, dict(agg[r]))
for r in sorted(examples):
    print(r); [print('   ', x) for x in examples[r]]
