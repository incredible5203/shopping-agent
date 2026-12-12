import collections, json, pickle, re, sys
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
app = json.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/approval_msgs.json'))
# manual classes by index (see out/approval_msgs.txt): A = asks leave to place the order / approve the basket
A = {2, 4, 6, 8, 10, 11, 15, 16, 19, 20, 21, 22, 24, 25, 26, 32, 42, 52, 62, 65, 67, 69, 74, 75, 81, 93, 94}
Q = {28, 30, 31, 33, 35, 36, 38, 41, 44, 45, 47, 49, 51, 54, 56, 59, 61, 63, 64, 66, 68, 7, 27, 29, 34, 37, 39, 40, 43, 46, 48, 50, 53, 55, 58, 60}
S = set(range(len(app))) - A - Q
print('classes A', len(A), 'Q', len(Q), 'S', len(S))
rep_A = collections.Counter()
for i in sorted(A):
    rep_A[app[i][5][:70]] += 1
print('replies to A:'); [print('   ', v, k) for k, v in rep_A.most_common()]
key = lambda a: (a[0], a[2], a[3])
def runs_by_task():
    by = collections.defaultdict(list)
    for e in D['rows']:
        by[(e['race'], e['task'])].append(e)
    return by
by = runs_by_task()
def text(s):
    return s.get('msg') or ' '.join(str(v) for v in s['args'].values() if isinstance(v, str))
for cls_name, idx in [('A approval', A), ('S show/describe', S), ('Q before-I-order question', Q), ('ALL', set(range(len(app))))]:
    msgs = {(app[i][0], app[i][3], app[i][4]) for i in idx}
    tasks = {(app[i][0], app[i][3]) for i in idx}
    for r in '49 50 51'.split():
        w = wo = 0; wp = wop = 0; wpm = wopm = 0; nt = 0
        diffs = []
        for (rr, t) in sorted(tasks):
            if rr != r: continue
            runs = by[(rr, t)]
            placed = [e for e in runs if e['term'] == 'placed_order']
            def has(e):
                return any(s['role'] == 'message' and (rr, t, text(s)) in msgs for s in e['steps'])
            W = [e for e in placed if has(e)]; WO = [e for e in placed if not has(e)]
            if not W or not WO: continue
            nt += 1
            w += len(W); wo += len(WO)
            wp += sum(e['passed'] for e in W); wop += sum(e['passed'] for e in WO)
            wpm += sum(e['cat'] == 'process_requirement_missed' for e in W); wopm += sum(e['cat'] == 'process_requirement_missed' for e in WO)
            diffs.append((t, len(W), sum(e['passed'] for e in W), len(WO), sum(e['passed'] for e in WO)))
        if nt:
            print(f'{cls_name:28s} race {r}: tasks with both {nt}: with {w} passed {wp} ({100*wp/w:.0f}%) pm {100*wpm/w:.0f}% | without {wo} passed {wop} ({100*wop/wo:.0f}%) pm {100*wopm/wo:.0f}%  per task {diffs}')
# who passed the S/A tasks at all
for (r, t) in sorted({(app[i][0], app[i][3]) for i in A | S}):
    runs = by[(r, t)]
    print(r, t, 'runs', len(runs), 'passed', sum(e['passed'] for e in runs), 'train/sasu', [(e['grp'], e['passed'], e['cat']) for e in runs if e['grp'] != 'field'])
