import sys, collections
sys.dont_write_bytecode=True
sys.path.insert(0,'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/remaining-verify/scripts')
import endgame_mine2 as M
raws={'50':'/work/_tensor/oro/harvest/race50-2026-12-11/raw','51':'/work/_tensor/oro/harvest/race51-2026-12-12/raw','52':'/work/_tensor/oro/harvest/race52-2026-12-13/raw2'}
for race in sys.argv[1:]:
    rs=M.read(raws[race]); c=collections.Counter(); ex=[]
    for r in rs:
        g=r['agent'] if r['agent'] in ('train','sasu_v8') else 'field'
        c[(g,'runs')]+=1
        refs=[e for e in r['ends'] if e[2]=='refuse']
        if not refs: continue
        d=refs[0]
        c[(g,'with a decline call')]+=1
        st=[(si,ci,s,k) for si,ci,s,k in r['states'] if (si,ci)<d[:2]]
        if len(st)>=2 and not st[-1][2] and st[-2][2] and d[0]-st[-1][0]<=2:
            c[(g,'emptied a non-empty cart <=2 steps before first decline')]+=1
            if g!='field': ex.append((g,r['task'],r['val'],r['term'],'empty at',st[-1][0],'decline at',d[0],'note',d[3]))
    print('== race',race)
    for k in sorted(c): print('  ',k,c[k])
    for e in ex: print('    ',*e)
