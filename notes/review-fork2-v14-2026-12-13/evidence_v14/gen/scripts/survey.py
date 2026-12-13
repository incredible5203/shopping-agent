"""Q1 survey: per race and world (family), the shape of listing records in raw observations, per tool.
Read-only on the harvest. Usage: python3 -I survey.py RAW_DIR [MAX_EPS_PER_FAMILY]"""
import collections, gzip, json, os, re, sys
raw = sys.argv[1]
MAXE = int(sys.argv[2]) if len(sys.argv) > 2 else 60
PID = re.compile(r'p-[0-9a-f]{12}')
files = []
for root, _, fs in os.walk(os.path.join(raw, 'feedback')):
    files += [os.path.join(root, f) for f in fs if f.endswith('.json.gz')]
files.sort()
per_fam = collections.defaultdict(list)
for p in files:
    try:
        b = json.load(gzip.open(p))['body']
    except Exception:
        continue
    if not b or not b.get('interaction'):
        continue
    if len(per_fam[b['family']]) < MAXE:
        per_fam[b['family']].append(b)

def recs(node, path, out, depth=0):
    """dicts that carry exactly one p-id as a top-level string value"""
    if depth > 7:
        return
    if isinstance(node, dict):
        ids = [v for v in node.values() if isinstance(v, str) and PID.fullmatch(v.strip())]
        if len(ids) == 1 and len(node) >= 3:
            out.append((path, node))
        for k, v in node.items():
            recs(v, path + '/' + ('{dict}' if isinstance(v, dict) else k if not isinstance(v, list) else k + '[]'), out, depth + 1)
    elif isinstance(node, list):
        for v in node:
            recs(v, path, out, depth + 1)
    elif isinstance(node, str) and PID.search(node) and ('|' in node or ';' in node or '\n' in node):
        out.append((path, node))

def shape(rec):
    if isinstance(rec, str):
        return 'TEXT'
    nested = {k: v for k, v in rec.items() if isinstance(v, dict)}
    lists = {k: v for k, v in rec.items() if isinstance(v, list)}
    big = [k for k, v in nested.items() if sum(isinstance(x, (str, int, float)) and not isinstance(x, bool) for x in v.values()) >= 2]
    return 'NESTED(%s)' % ','.join(sorted(big)) if big else ('FLAT+lists(%s)' % ','.join(sorted(lists)) if lists else 'FLAT')

for fam, bodies in sorted(per_fam.items()):
    print('=== family', fam, 'episodes sampled', len(bodies), 'tasks', len({b['task_id'] for b in bodies}))
    by_tool = collections.defaultdict(collections.Counter)
    keys_tool = collections.defaultdict(collections.Counter)
    example = {}
    for b in bodies:
        for s in b['interaction']:
            for c in s.get('calls') or []:
                out = []
                recs(c.get('observation'), '', out)
                for path, r in out:
                    sh = shape(r)
                    by_tool[c.get('tool_name')][sh] += 1
                    if isinstance(r, dict):
                        keys_tool[(c.get('tool_name'), sh)][tuple(sorted(r.keys()))] += 1
                    example.setdefault((c.get('tool_name'), sh), (path, r))
        # also: string observations containing ids
    for tool, cnt in sorted(by_tool.items(), key=lambda kv: str(kv[0])):
        print('  tool', tool, dict(cnt))
        for sh in cnt:
            ks = keys_tool.get((tool, sh))
            if ks:
                print('     keys', sh, ks.most_common(1)[0][0][:30])
            path, r = example[(tool, sh)]
            print('     example', path, json.dumps(r)[:900])
