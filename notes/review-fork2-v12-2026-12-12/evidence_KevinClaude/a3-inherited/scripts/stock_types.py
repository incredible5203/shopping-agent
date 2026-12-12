"""Independent incidence check (read-only harvest): stock-field value types in observations of train/sasu runs.
Counts values of keys named like stock/availability as bool, int/float, or other, both in dict observations and in
'key: value' row strings. Usage: python3 -I stock_types.py RACE_RAW_DIR AGENT_ID [AGENT_ID...]"""
import gzip, json, glob, os, re, sys, collections
raw = sys.argv[1]
KEY = re.compile(r'^(in_stock|on_hand|has_stock|orderable|can_buy|stock_ok|stock|available|availability|units_left|stock_count|qty_available|inventory)$', re.I)
ROW = re.compile(r'\b(in_stock|on_hand|has_stock|orderable|can_buy|stock_ok|stock|available|availability|units_left|stock_count|qty_available|inventory): ([^|]+?)\s*(?:\||$)', re.I)
fb = {}
for f in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
    fb[os.path.basename(f)[:-8]] = f
for agent in sys.argv[2:]:
    p = glob.glob(os.path.join(raw, 'race', '*', agent, 'problems.json.gz'))[0]
    body = json.load(gzip.open(p))['body']
    ids = [it['episode_result_id'] for r in (body.get('generated_results') or body.get('validator_results') or []) for it in r['items']['items'] if it.get('episode_result_id')]
    c = collections.Counter(); found = 0
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(k, str) and KEY.match(k):
                    c[(k, 'bool' if isinstance(v, bool) else 'number' if isinstance(v, (int, float)) else type(v).__name__)] += 1
                walk(v)
        elif isinstance(o, list):
            for x in o: walk(x)
        elif isinstance(o, str):
            for m in ROW.finditer(o):
                v = m.group(2).strip()
                c[(m.group(1), 'bool' if v in ('True', 'False') else 'number' if re.fullmatch(r'-?\d+(\.\d+)?', v) else 'other')] += 1
    for e in ids:
        f = fb.get(e)
        if not f: continue
        found += 1
        b = json.load(gzip.open(f)); b = b.get('body', b)
        for st in b.get('interaction') or []:
            for call in st.get('calls') or []:
                walk(call.get('observation'))
    print(agent, 'episodes', len(ids), 'with feedback', found, dict(c))
