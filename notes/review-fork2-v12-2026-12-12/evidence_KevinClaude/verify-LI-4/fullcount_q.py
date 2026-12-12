# Reads before the first templated property question ("What ... would you like for the ...?"), i.e. after the plan.
import sys, json, collections, re, statistics
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4')
import loadr
import fullcount_lib as F
F.CATK = re.compile(r'categ|section|depart|aisle|shelf|^kind$|^area$', re.I)
TPL = re.compile(r"^What (.+?) would you like for the (.+?)\?$", re.S)
for race, who in (('r50', 'train'), ('r51', 'train'), ('r49', 'sasu_v8'), ('r50', 'sasu_v8'), ('r51', 'sasu_v8')):
    vid = dict(loadr.agents(race))[who]
    rows = []
    nontpl_first = 0
    for val, b in loadr.episodes(race, vid):
        recs = []
        step = None
        first_msg = None
        for k, s in enumerate(b.get('interaction') or []):
            msg = s.get('message')
            if msg is not None or s.get('shopper_message') is not None:
                if first_msg is None:
                    first_msg = k
                if TPL.match((msg or '').strip()):
                    step = k
                    break
            for c in s.get('calls') or []:
                F.records(c.get('observation'), recs)
        if step is None:
            continue
        if first_msg != step:
            nontpl_first += 1
        catof = {i: c for i, c, f, fl in recs if c}
        full = {i: catof.get(i, '?') for i, c, f, fl in recs if f}
        per = collections.Counter(full.values())
        rows.append((max(per.values()) if per else 0, len(full), b['task_id'], val[:8], step, first_msg))
    print(race, who, 'runs with a property question', len(rows), '| first message not a property question:', nontpl_first,
          '| max per category at first property question', max(r[0] for r in rows), 'median', statistics.median(r[0] for r in rows),
          '| >=30:', sum(r[0] >= 30 for r in rows), '| total full max', max(r[1] for r in rows))
    for r in rows:
        if r[4] != r[5]:
            print('    non-template first:', r)
