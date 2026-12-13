"""Can shelf_order fire before the first question? Count distinct full records (with a facts block) per category seen
before the first shopper message, per train run, race 52. Full = record text carrying particulars/spec block, or dict
record with a facts-like dict."""
import sys, json, gzip, glob, re, collections
sys.dont_write_bytecode = True
RAW = '/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
sel = json.load(open(RAW + '/race-selection.json'))['agents']
PID = re.compile(r'p-[0-9a-f]{12}')
FACT = re.compile(r'\|\s*(particulars|details_table|spec_sheet|specs|attributes|features|facts|properties|tech_specs|data_sheet)[a-z_]*\s*:', re.I)
def walk(o, out):
    if isinstance(o, str):
        if PID.search(o) and FACT.search(o):
            pid = PID.search(o).group(0)
            m = re.search(r'\|\s*(?:category|product_group|aisle|product_class|shelf)[a-z_]*\s*:\s*([^|]+)', o, re.I)
            out.append((pid, (m.group(1).strip() if m else '?')))
    elif isinstance(o, dict):
        pid = next((v for v in o.values() if isinstance(v, str) and PID.fullmatch(v)), None)
        fk = next((k for k, v in o.items() if isinstance(v, (dict, list)) and re.search(r'spec|attr|fact|feature|detail|propert|particular|data', k, re.I)), None)
        if pid and fk:
            cat = next((str(v) for k, v in o.items() if re.search(r'category|group|class|aisle|shelf', k, re.I) and isinstance(v, str)), '?')
            out.append((pid, cat))
        for v in o.values(): walk(v, out)
    elif isinstance(o, list):
        for v in o: walk(v, out)
res = collections.defaultdict(list)
for a in sel:
    if a['agent_name'] not in ('train',): continue
    doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            eid = it['episode_result_id']
            b = json.load(gzip.open(glob.glob(f"{RAW}/feedback/{eid[:2]}/{eid}.json.gz")[0]))['body']
            seen = collections.defaultdict(set)
            for s in b['interaction']:
                if s.get('shopper_message'): break
                for c in s.get('calls') or []:
                    out = []; walk(c.get('observation'), out)
                    for pid, cat in out: seen[cat].add(pid)
            mx = max((len(v) for v in seen.values()), default=0)
            res[it['family'][:6]].append(mx)
for w, v in sorted(res.items()):
    v.sort()
    print(w, 'max full records in one category before first message: max', v[-1], 'median', v[len(v)//2], 'runs >= 30:', sum(x >= 30 for x in v), 'of', len(v))
