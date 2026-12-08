"""Bottom-k sketches of candidate_structure-style structural shingles for archived public agents."""
import ast, glob, hashlib, json, sys, heapq
sys.path.insert(0, '/work/_tensor/oro/private/oro')
import candidate_structure as cs
K = 2048
out = {}
for path in sorted(glob.glob('/work/_tensor/oro/private/oro/winners/agents/*/agent.py')):
    vid = path.split('/')[-2]
    meta = json.load(open(path.replace('agent.py', 'metadata.json')))
    hot = None
    for ev in meta.get('top_events', []) or []:
        if ev.get('agent_version_id') == meta.get('agent_version_id'):
            hot = ev.get('miner_hotkey'); name = ev.get('agent_name'); break
    else:
        name = None
    try:
        payload = open(path, 'rb').read()
        norm = cs.canonical(payload)
    except Exception as e:
        print('skip', vid, e, file=sys.stderr); continue
    types = [type(n).__name__ for n in ast.walk(norm)]
    hs = set()
    for i in range(max(0, len(types) - 11)):
        h = hashlib.blake2b('|'.join(types[i:i+12]).encode(), digest_size=8).digest()
        hs.add(int.from_bytes(h, 'big'))
    bottom = heapq.nsmallest(K, hs)
    out[meta.get('agent_version_id') or vid] = {"dir": vid, "hotkey": hot, "name": name, "bytes": len(payload), "n": len(hs), "bottom": bottom}
json.dump(out, open('/tmp/claude-0/s/593366673341/scratchpad/simcal/sketches.json', 'w'))
print('agents', len(out))
