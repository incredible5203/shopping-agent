"""For one task, list distinct listing records (by id) whose observation text contains a phrase, with the
key holding the phrase. Usage: python3 -I grep_records.py RAW_DIR TASK PHRASE"""
import collections, gzip, json, os, re, sys
raw, task, phrase = sys.argv[1], sys.argv[2], sys.argv[3].lower()
PID = re.compile(r'p-[0-9a-f]{12}')
hits = {}
orders = collections.Counter()
def walk(node, path, out):
    if isinstance(node, dict):
        for k, v in node.items():
            walk(v, path + [str(k)], out)
    elif isinstance(node, list):
        for v in node:
            walk(v, path, out)
    elif isinstance(node, str) and phrase in node.lower():
        out.append(('/'.join(path), node))
for root, _, fs in os.walk(os.path.join(raw, 'feedback')):
    for f in fs:
        if not f.endswith('.json.gz'):
            continue
        try:
            b = json.load(gzip.open(os.path.join(root, f)))['body']
        except Exception:
            continue
        if not b or b.get('task_id') != task:
            continue
        for s in b['interaction']:
            for c in s.get('calls') or []:
                o = c.get('observation')
                rows = []
                def rec(node):
                    if isinstance(node, dict):
                        ids = [v for v in node.values() if isinstance(v, str) and PID.fullmatch(v)]
                        if len(ids) == 1 and len(node) >= 3:
                            rows.append((ids[0], node))
                            return
                        for v in node.values():
                            rec(v)
                    elif isinstance(node, list):
                        for v in node:
                            rec(v)
                    elif isinstance(node, str):
                        m = re.match(r'(?:id|pid_ref): (p-[0-9a-f]{12})', node)
                        if m:
                            rows.append((m.group(1), node))
                rec(o)
                for ident, r in rows:
                    out = []
                    if isinstance(r, str):
                        for part in re.split(r' \| ', r):
                            if phrase in part.lower():
                                for sub in re.split(r';\s+', part):
                                    if phrase in sub.lower():
                                        out.append(('text', sub[:120]))
                    else:
                        walk(r, [], out)
                    if out:
                        hits.setdefault(ident, set()).update((p, v[:120]) for p, v in out)
for ident, s in sorted(hits.items()):
    print(ident, sorted(s)[:6])
print('records with the phrase:', len(hits))
