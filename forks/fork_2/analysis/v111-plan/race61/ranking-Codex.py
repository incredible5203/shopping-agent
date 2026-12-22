"""How often was the comparison key available, assuming the right aisle was already found?"""
from pathlib import Path
from collections import Counter,defaultdict
import csv,runpy,sys,json
N=Path(__file__).resolve().parent
M=runpy.run_path(str(N/'measure-Codex.py'))
q,book,out=map(Path,sys.argv[1:])
sys.argv=['workbook',str(book),str(out)]
D=runpy.run_path(str(N/'workbook-Codex.py'))
with open(M['R']/'tasks.csv',encoding='utf-8-sig')as f:tasks={r['no']:r for r in csv.DictReader(f)if r['property']}
ids=defaultdict(list)
for r in D['rows']:
    k=r[0],D['runs'][r[2]]
    if k[1][0]!='T' or r[0]not in tasks or r[4]!='item_describe' or r[10]:continue
    p=D['products'][r[5]]
    if p['aisle']==tasks[r[0]]['aisle'] and r[5]not in ids[k]:ids[k].append(r[5])
def rank(m,n,run,window):
    t=tasks[n]
    s=M['shop'](m)
    s.id_key='id'
    s.items=[m.Item(t['aisle'],t['aisle'],1,[])]
    listed=ids[n,run][:window]
    for i in listed:s.absorb(m._restore(D['products'][i]))
    aliases=[]
    def record_twins(name,spec,other,slot):
        match=m.CatalogRows.twins(name,spec,other,slot)
        if match:aliases.append((name,other))
        return match
    s.twins=record_twins
    table=s.key_table()
    lane=s.lane_keys(1,table)
    lead=s.shelf_order(1)
    # Independent alternatives. Neither the target key nor task labels enter the ranking.
    spread={key:(count,len(set(values)))for _,key,count,values in table}
    variable=sorted(lane,key=lambda k:spread[k][1]<2)
    diversity=sorted(lane,key=lambda k:(-spread[k][1],-spread[k][0]))
    def find(order):
        return next((j+1 for j,k in enumerate(order) if m._p(k)==m._p(t['property'])),0)
    # Diagnostics retain the absorbed original spelling only as a provenance link.
    def with_names(order):
        return next((j+1 for j,k in enumerate(order) if find([k]+[alias for name,alias in aliases if name==k])),0)
    return dict(no=n,run=run,window=window or 'all',theme=t['observed_theme'],key=t['property'],opened=len(listed),loaded=len(s.full),
                raw_key=any(find(D['products'][i]['item_attributes'])for i in listed),table=bool(find([r[1] for r in table])),
                lead=lead,base=find(lane),linked=with_names(lane),aliases=aliases,variable=find(variable),diverse=find(diversity),first=lane[:3])
base=M['load'](q,'base110')
joint=M['load'](q,'joint')
rows=[]; summary=defaultdict(Counter)
for window in (3,6,None):
    for n in tasks:
        for run in ('T1','T2'):
            rec=rank(base,n,run,window)
            assert rec==rank(joint,n,run,window)
            rows.append(rec)
            for name in ('base','linked','variable','diverse'):
                old=0<rec['base']<=2
                good=0<rec[name]<=2
                summary[str(window or 'all')+'/'+name].update(n=1,any_record=rec['opened']>0,raw=rec['raw_key'],in_table=rec['table'],lead=bool(rec['lead']),
                    available=rec[name]>0,first=rec[name]==1,top2=good,gain=good and not old,lost=old and not good)
M['save'](out,'ranking',rows)
(out/'ranking-Codex.json').write_text(json.dumps(summary,sort_keys=True,indent=1)+'\n')
for k,v in summary.items():print(k,dict(v))
