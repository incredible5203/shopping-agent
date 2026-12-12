# Independent: for train and sasu_v8 runs in races 50 and 51, the step of the first message (plan time proxy), the task's
# field max step count, items named in questions ("for the X" phrases), and the steps left at plan time.
import gzip, json, pickle, collections, re
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-2/race_runs.pkl', 'rb'))
FOR = re.compile(r"\b(?:for|on) (?:the|your|each|these|those) ([a-z][a-z0-9 &'/-]{1,40}?)\s*(?:\?|,|$)", re.I)
out = {}
for race in ('r50', 'r51'):
    runs, fb = D[race]
    tasks = collections.defaultdict(list)
    for r in runs:
        tasks[r['task']].append(r)
    tmax = {t: max(r['steps'] or 0 for r in g) for t, g in tasks.items()}
    sel = []
    for r in runs:
        if r['agent'] not in ('train', 'sasu_v8'):
            continue
        b = json.load(gzip.open(fb[r['ep']]))['body']
        first = None; phrases = set(); msgs = []
        for st in b.get('interaction') or []:
            m = st.get('message')
            if m:
                msgs.append(str(m))
                if first is None:
                    first = st.get('step_index')
                for hit in FOR.finditer(str(m)):
                    phrases.add(' '.join(hit.group(1).lower().split()))
        r2 = dict(r); r2.update({'first_msg_step': first, 'phrases': phrases, 'msgs': msgs, 'tmax': tmax[r['task']]})
        sel.append(r2)
    # task item count: max distinct phrases across the two agents' runs on the task
    items = collections.defaultdict(int)
    for r in sel:
        items[r['task']] = max(items[r['task']], len(r['phrases']))
    for r in sel:
        r['items'] = items[r['task']]
    out[race] = sel
    for ag in ('train', 'sasu_v8'):
        g = [r for r in sel if r['agent'] == ag]
        sev = [r for r in g if r['items'] >= 2]
        one = [r for r in g if r['items'] <= 1]
        asked = [r for r in sev if r['first_msg_step'] is not None]
        lefts = [r['tmax'] - r['first_msg_step'] for r in asked]
        print(f"{race} {ag:8s} runs {len(g)}; several-item {len(sev)} (with a message {len(asked)}); one-item {len(one)}")
        for thr in (50, 60, 70, 80, 90, 100):
            print(f"    several-item runs with field-max-based left > {thr}: {sum(1 for x in lefts if x > thr)} ({sum(1 for x in lefts if x > thr)/max(1,len(sev)):.0%} of several-item runs)")
        ol = [r['tmax'] - r['first_msg_step'] for r in one if r['first_msg_step'] is not None]
        print(f"    one-item runs with left > 90: {sum(1 for x in ol if x > 90)} of {len(one)}; max left {max(ol) if ol else None}")
pickle.dump(out, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-2/race_left.pkl', 'wb'))
