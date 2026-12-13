"""For each (run, held-back pair) on tasks with a pass: how the pair was asked and what came back.
status: heard | listed first, reply <class> | listed at position k, reply <class> | item asked, property not listed |
item never asked. Message item = task category best matching the message text (hear.item_cat).
Also: pacing replies and whether the next message re-asked the same item with fewer properties.
Usage: python3 -I -B heldpairs.py runs52.pkl"""
import sys, os, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, hear as H
sys.path.insert(0, H.TOOLS)
import race_process_probe as P
D, runs, by, tasks = C.load(sys.argv[1])
cat = D['cat']
held, _ = H.attach(runs, by, tasks, cat)
PACE = re.compile(r"one (?:at a|question|matter|thing)|single file|in turn|on its own|top one|stack|single question|one burner|one-burner|one handle|before the next|slow down|first one|just the one|lone|each of your questions", re.I)


def ordered_props(msg):
    m = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', msg.split('?')[0].lower())
    return [p.strip() for p in re.split(r',| or ', m.group(1)) if p.strip()] if m else []


def pair_status(r, c, p):
    if (c, p) in r['heard_pairs']:
        return 'heard'
    cats = sorted({cat.get(x) for x in tasks[r['task']]['accepted']} - {None})
    best = None
    for s, msg, rep, kind, props in r['replies']:
        ic = H.item_cat(msg, cats) if len(cats) > 1 else cats[0]
        if ic != c:
            continue
        order = ordered_props(msg)
        if p in order:
            k = order.index(p)
            st = (0 if k == 0 else 1, f"listed {'first' if k == 0 else 'at position %d' % (k + 1)} of {len(order)}, reply {kind}")
        else:
            st = (2, 'item asked, property not listed')
        if best is None or st[0] < best[0]:
            best = st
    return best[1] if best else 'item never asked'


def pacing_followups(r):
    out = []
    reps = r['replies']
    for i, (s, msg, rep, kind, props) in enumerate(reps):
        if kind == 'pacing' or (kind == 'generic other' and PACE.search(rep)):
            nxt = reps[i + 1] if i + 1 < len(reps) else None
            if nxt is None:
                out.append('pacing, no later message')
            else:
                a, b = ordered_props(msg), ordered_props(nxt[1])
                if b and a and b[0] in a and len(b) < len(a):
                    out.append('pacing, re-asked narrower')
                else:
                    out.append('pacing, next message moved on')
    return out


AG = ('train', 'sasu_v8', 'Curlew2')


def main():
    for shape_name, test in (('several', lambda s: s > 1), ('one', lambda s: s == 1)):
        print(f'######## {shape_name}-item tasks with a pass')
        for fam in ('w-8e8a', 'w-0a1d', 'w-b8a5', 'all'):
            for ag in AG:
                st, pf = collections.Counter(), collections.Counter()
                msgs = 0
                nruns = 0
                for r in runs:
                    if r['agent'] != ag or not test(tasks[r['task']]['shape']) or tasks[r['task']]['npass'] == 0:
                        continue
                    if fam != 'all' and not r['family'].startswith(fam):
                        continue
                    nruns += 1
                    msgs += len(r['pairs'])
                    for c, p in held[r['task']]:
                        st[pair_status(r, c, p)] += 1
                    pf.update(pacing_followups(r))
                tot = sum(st.values())
                print(f"  {fam:6s} {ag:8s} runs {nruns} msgs {msgs} pairs {tot} heard {st['heard']} ({st['heard'] / max(tot, 1):.0%}) | " +
                      '; '.join(f'{k} {v}' for k, v in sorted(st.items()) if k != 'heard') + ' || ' + '; '.join(f'{k} {v}' for k, v in sorted(pf.items())))


if __name__ == '__main__':
    main()
