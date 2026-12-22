"""Recompute replies from each new request at two simulated tariffs. Trace every changed root path."""
from pathlib import Path
from collections import Counter
import runpy,sys,json
K=Path(__file__).resolve().parent
D=runpy.run_path(str(K.parent/'v120-plan/dispatch-Codex.py'))
R,E=D['R'],D['E']
def main(q,out,*arms):
    old=E['raw'](D['T']['B']/'resource-Codex.json.xz')
    rows={};summary={};flow={}
    for mode in ('direct','account','expensive'):
        fn=R['X']['run']if mode=='direct'else R['accounting']()
        for arm in ('base',*arms):
            pair=R['load'](q,arm)
            key=mode+'/'+arm
            data=rows[key]={}
            totals=summary[key]={}
            for title in ('challenge','episodes'):
                d=old[title]
                for k,case in d['inputs'].items():
                    c=dict(case,tariff=0.005)if mode=='expensive'else case
                    name=title+'/'+k
                    value=json.loads(E['pack'](fn(pair,c,arm)))
                    if mode=='direct'and arm=='base':assert value==d['rows']['selected'][k]
                    base=rows[mode+'/base'].get(name,value)
                    data[name]=value
                    if mode=='direct'and arm=='combined'and (base!=value or not flow or c['fact']=='steel'and len(flow)<4):
                        for tag in ('base',arm):
                            v=D['follow'](R['load'](q,tag),c,tag)
                            assert json.loads(E['pack'](v.pop('obs')))==rows[mode+'/'+tag][name]
                            flow[tag+'/'+name]=v
                    def charge(v):return v.get('account',{}).get('charged',0)
                    assert not value['faults']and value['end']
                    for group in ('all',title,c['mode'],c['fact'],'contacts/'+str(c['count'])):
                        x=totals.setdefault(group,Counter())
                        x.update(n=1,correct=int(not value['errors']),lost=int(not base['errors']and bool(value['errors'])),
                          gained=int(bool(base['errors'])and not value['errors']),new=int(bool(set(value['errors'])-set(base['errors']))),
                          calls=len(value['prompts']),more=int(len(value['prompts'])>len(base['prompts'])),
                          contacts=len(value['messages']),steps=len(value['actions']),more_steps=int(len(value['actions'])>len(base['actions'])),
                          more_contacts=int(len(value['messages'])>len(base['messages'])),higher=int(charge(value)>charge(base)),
                          micro=int(round(charge(value)*1000000)),changed=int(value!=base))
                        x.update(value['errors'])
            print(key,totals['all'],flush=True)
    E['save'](out,'resources',dict(rows=rows,flow=flow),dict(by=summary,paths=len(flow),programs={a:json.loads((q/'meta.json').read_text())[a]for a in ('base',*arms)}))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
