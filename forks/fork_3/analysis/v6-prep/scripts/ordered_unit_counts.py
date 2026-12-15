"""Ordered unit counts in races 50-54, for the several-line replica request: in the passed runs of the worlds whose
cart tool writes a list of lines, the last such write before the end (these tools replace the cart; Wesley's v6-plan
review, several_line_semantics.out). Per race: lines, lines above one unit, runs with mixed counts, runs whose write
puts a larger count before a smaller one; and the distribution of counts. The race bodies do not carry the request
text, so the passed carts stand in for the counts the requests asked for.

usage (from the workspace root, /work/_tensor/oro): python3 -I -B private/oro/forks/fork_3/analysis/v6-prep/scripts/ordered_unit_counts.py
"""
import glob, gzip, json, os, re, collections
PID=re.compile(r'p-[0-9a-f]{12}')
roots={50:['harvest/race50-2026-12-11/raw'],51:['harvest/race51-2026-12-12/raw'],52:['harvest/race52-2026-12-13/raw','harvest/race52-2026-12-13/raw2'],53:['local-runs/wesley-2026-12-14/race53/raw'],54:['local-runs/wesley-2026-12-15/race54/raw']}
def lines_of(args):
    for v in args.values():
        if isinstance(v,list) and v and all(isinstance(x,dict) for x in v):
            out=[]
            for x in v:
                ids=[y for y in x.values() if isinstance(y,str) and PID.fullmatch(y)]
                ns=[y for y in x.values() if isinstance(y,int) and not isinstance(y,bool)]
                if len(ids)==1 and len(ns)==1: out.append((ids[0],ns[0]))
            if out: return out
    return None
tot=collections.Counter(); per=collections.defaultdict(collections.Counter); taskmix=collections.defaultdict(dict)
for race,rs in roots.items():
    for raw in rs:
        for path in glob.glob(os.path.join(raw,'feedback','*','*.json.gz')):
            b=json.load(gzip.open(path)).get('body') or {}
            if not b.get('passed'): continue
            last=None
            for s in b.get('interaction') or []:
                for c in s.get('calls') or []:
                    a=c.get('args') if isinstance(c.get('args'),dict) else {}
                    ls=lines_of(a)
                    if ls is not None: last=ls
            if not last: continue
            pc=per[race]; pc['passed runs with a several-line cart']+=1
            counts=[n for _,n in last]
            pc['lines']+=len(counts); pc['lines above 1']+=sum(n>1 for n in counts)
            if len(set(counts))>1: pc['runs with mixed counts']+=1
            if len(counts)>1 and any(counts[0]>n for n in counts[1:]): pc['runs, larger count first']+=1
            for n in counts: tot[n]+=1
            taskmix[race][b.get('task_id')]=sorted(counts)
for r in sorted(per): print(r, dict(per[r]), 'tasks', len(taskmix[r]))
print('count distribution of ordered lines (passed runs, several-line worlds):', sorted(tot.items())[:12])
