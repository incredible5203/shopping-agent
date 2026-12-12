"""Print the raw record text of given listings as seen in given runs (public harvest), to see which ruled_out clause
could fire: does the record carry a key named like the property, and what value."""
import sys, json, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-7/tools')
import ep
def records(race, eid):
    b = ep.body(race, eid)
    out = {}
    def visit(x):
        if isinstance(x, dict):
            pid = next((v for k, v in x.items() if isinstance(v, str) and re.fullmatch(r'p-[0-9a-f]{12}', v) and k in ('id', 'catalog_product_id', 'catalog_pid', 'pid_ref', 'key')), None)
            if pid and len(x) >= 5:
                prev = out.get(pid)
                if prev is None or len(json.dumps(x)) > len(json.dumps(prev)):
                    out[pid] = x
            for v in x.values(): visit(v)
        elif isinstance(x, list):
            for v in x: visit(v)
        elif isinstance(x, str) and x.startswith(('id: p-', 'pid_ref: p-')):
            m = re.match(r'(?:id|pid_ref): (p-[0-9a-f]{12})', x)
            prev = out.get(m.group(1))
            if prev is None or len(json.dumps(prev)) < len(x):
                out[m.group(1)] = x
    for s in b['interaction']:
        for c in s['calls']:
            visit(c['observation'])
    return out
if __name__ == '__main__':
    race, task, agent, run = int(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4])
    pids = sys.argv[5].split(',')
    r = [x for x in ep.find(race, task, agent) if x[2] == run][0]
    recs = records(race, r[5])
    cat = None
    for p in pids:
        rec = recs.get(p)
        print(p, json.dumps(rec)[:900] if rec else 'NOT SEEN')
        print()
