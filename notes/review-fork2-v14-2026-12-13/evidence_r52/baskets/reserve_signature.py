"""Reserve signature per run: a process-type message (tell/explain/show/confirm, not a property question) or a
message left unused (field max on the task minus sent). Tasks where train shows it in more runs than sasu_v8:
passes of both agents on those tasks (both validators), with a two-sided sign test over tasks.
Usage: python3 -I -B reserve_signature.py RAW..."""
import sys, os, re, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nonq_races as N
ASK = re.compile(r"^\s*(?:how (?:would|should|do)|could you tell me|what (?:would|does|do)|which|sorry, i couldn't)", re.I)


def sign(a, b):
    n = a + b; k = min(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


for raw in sys.argv[1:]:
    runs = N.load(raw)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    lim = {t: max(len(r['msgs']) for r in g) for t, g in by.items()}
    for r in runs:
        r['sig'] = bool([m for m in r['nonq'] if not ASK.search(m)]) or lim[r['task']] - len(r['msgs']) > 0
    tp = sp = ahead = behind = n = 0
    rows = []
    for t, g in sorted(by.items()):
        tr = [r for r in g if r['agent'] == 'train']; sv = [r for r in g if r['agent'] == 'sasu_v8']
        if not tr or not sv or sum(r['sig'] for r in tr) <= sum(r['sig'] for r in sv):
            continue
        n += 1
        a = sum(r['passed'] for r in tr); b = sum(r['passed'] for r in sv)
        tp += a; sp += b; ahead += a > b; behind += a < b
        rows.append((t, g[0]['family'][:6], f'train {a}/{len(tr)}', f'sasu {b}/{len(sv)}', f'field passes {sum(x["passed"] for x in g)}/{len(g)}'))
    print(f"== {raw.split('/')[-2]}: tasks {n}; passes train {tp} vs sasu {sp}; tasks train ahead {ahead}, behind {behind}, p={sign(ahead, behind):.3f}")
    for x in rows:
        print('   ', *x)
