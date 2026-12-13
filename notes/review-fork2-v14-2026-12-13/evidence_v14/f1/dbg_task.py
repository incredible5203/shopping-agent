import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1')
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import glob, gzip, json, pickle, collections
import engine51 as E
RACE, TID = int(sys.argv[1]), sys.argv[2]
HARV = {49: '/work/_tensor/oro/harvest/race49-2026-12-10', 50: '/work/_tensor/oro/harvest/race50-2026-12-11', 51: '/work/_tensor/oro/harvest/race51-2026-12-12'}[RACE]
_, PARSED, _ = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/work/race{RACE}/parsed{RACE}.pkl', 'rb'))
needs = collections.Counter(); shown = 0
for f in glob.glob(HARV + '/raw/feedback/**/*.json.gz', recursive=True):
    b = json.load(gzip.open(f)).get('body') or {}
    if b.get('task_id') != TID or not b.get('interaction'):
        continue
    for c in E.calls_of(b):
        if c['reply']:
            x = PARSED.get((TID, c['reply']))
            needs[str(x)[:160] if x else 'UNPARSED ' + c['reply'][:100]] += 1
        if c['role'] in ('open', 'offer') and shown < 2 and c['obs']:
            print(c['tool'], json.dumps(E.unwrap(c['obs']))[:900]); shown += 1
for k, n in needs.most_common(12):
    print(n, k)
