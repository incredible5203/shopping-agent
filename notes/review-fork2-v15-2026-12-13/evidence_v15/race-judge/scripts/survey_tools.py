"""Survey tool names per race/world: which tools carry a shopper reply; all tool names (for cart-write role mapping).
Usage: python3 -I -B survey_tools.py RAW"""
import sys, json, gzip, glob, os, collections
sys.dont_write_bytecode = True
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
msgtool = collections.Counter(); alltool = collections.Counter(); budget = collections.defaultdict(collections.Counter)
n = 0
for a in sel[:6]:
    p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    if not os.path.exists(p): continue
    doc = json.load(gzip.open(p))
    for g in (doc.get('body') or {}).get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            eid = it.get('episode_result_id')
            if not eid: continue
            fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
            if not os.path.exists(fp): continue
            b = json.load(gzip.open(fp))['body']
            w = b.get('family') or it.get('family')
            k = 0
            for s in b.get('interaction') or []:
                for c in s.get('calls') or []:
                    alltool[(w, str(c.get('tool_name')))] += 1
                if s.get('shopper_message'):
                    k += 1
                    for c in s.get('calls') or []:
                        msgtool[(w, str(c.get('tool_name')))] += 1
            budget[w][k] += 1
            n += 1
print('runs', n)
for k, v in sorted(msgtool.items()): print('MSG', k, v)
for k, v in sorted(alltool.items()): print('ALL', k, v)
for w, c in budget.items(): print('msgs/run', w, sorted(c.items()))
