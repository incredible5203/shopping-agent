"""Field-wide count of runs with a price note (broad detector) in a harvest feedback dir. Usage: python3 -I -B field_price.py FEEDBACK_DIR"""
import glob, gzip, json, sys, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/cw/verify')
import event_probe as E
from price_notes import is_price
n = withp = 0; fam = collections.Counter(); uniq = collections.Counter()
for p in glob.glob(sys.argv[1] + '/*/*.json.gz'):
    b = json.load(gzip.open(p))['body']; n += 1
    hit = False
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            for x in E.notes_of(c.get('observation')):
                if is_price(x): hit = True; uniq[x[:110]] += 1
    if hit: withp += 1; fam[b.get('family')] += 1
print(sys.argv[1], 'runs', n, 'with a price note', withp, dict(fam))
for x, k in uniq.most_common(6): print('  ', k, x)
