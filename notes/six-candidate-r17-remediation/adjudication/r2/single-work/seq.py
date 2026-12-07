"""print compact sequences: python3 seq.py <substring> [maxnodes]"""
import json, sys
C = json.load(open('/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/single-work/changed.json'))
pat = sys.argv[1]; mx = int(sys.argv[2]) if len(sys.argv) > 2 else 999
def short(s):
    name, args = s[0], s[1]
    a = ','.join(f'{k}={v}' for k, v in sorted((args or {}).items()))
    return f'{name}({a[:60]})'
k = 0
for n, v in sorted(C.items()):
    if pat not in n: continue
    k += 1
    if k > mx: break
    for e in v['episodes']:
        if not e['adjudication_required']: continue
        d = e['differences'] or {}
        print('##', n.split('::')[-1], e['index'], e['category'], v['outcomes'])
        sq = d.get('sequence') or {}
        for side in ('a', 'b'):
            print('  ', side, ' > '.join(short(s) for s in (sq.get(side) or [])))
        if 'dialogue' in d:
            for side in ('a', 'b'):
                for x in d['dialogue'][side] or []:
                    print('   dlg', side, repr(x.get('text'))[:160], '->', repr(x.get('reply'))[:100])
        r = d.get('resources') or {}
        if r: print('   inf', (r.get('a') or {}).get('inference_counts'), (r.get('b') or {}).get('inference_counts'))
        w = d.get('world') or {}
        for side in ('a', 'b'):
            ws = w.get(side) or {}
            print('   world', side, json.dumps({x: ws.get(x) for x in ('orders', 'declines', 'end_reason', 'finished', 'outcome', 'purchases', 'charged') if x in ws})[:400])
