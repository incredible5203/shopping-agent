"""One recorded several-line write (or the race-53 `set` tool) per world cart tool of races 50-54, with its answer: the
key names stores use for a line's count, in the request and in the answer.

usage: python3 -I -B forks/fork_3/analysis/v6-prep/scripts/answer_forms_sample.py
"""
import glob, gzip, json, os, sys, collections
L='/work/_tensor/oro/local-runs'; H='/work/_tensor/oro/harvest'
roots={50:[H+'/race50-2026-12-11/raw'],51:[H+'/race51-2026-12-12/raw'],52:[H+'/race52-2026-12-13/raw',H+'/race52-2026-12-13/raw2'],53:[L+'/wesley-2026-12-14/race53/raw'],54:[L+'/wesley-2026-12-15/race54/raw']}
want={'stashToCart','set_selection','selectionAdd','HoldSelection','setToCart','HoldToBasket','hold_item','SetToCart','set'}
seen=collections.defaultdict(int)
for race,rs in roots.items():
    for raw in rs:
        for path in glob.glob(os.path.join(raw,'feedback','*','*.json.gz')):
            body=json.load(gzip.open(path)).get('body') or {}
            calls=[c for s in body.get('interaction') or [] for c in s.get('calls') or []]
            for c in calls:
                n=str(c.get('tool_name') or '')
                if n not in want: continue
                k=(race,n)
                if seen[k]>=1: continue
                a=c.get('args')
                if not (isinstance(a,dict) and any(isinstance(v,list) for v in a.values())) and n!='set': continue
                seen[k]+=1
                print(race,n,'ARGS',json.dumps(a)[:300]); print('   OBS',json.dumps(c.get('observation'))[:600])
