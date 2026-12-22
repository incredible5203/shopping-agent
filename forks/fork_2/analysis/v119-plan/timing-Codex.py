"""Inject a single accepted write around a reply. Examine both subsequent cart contents and payment."""
from pathlib import Path
from collections import Counter
import runpy,sys,json
K=Path(__file__).resolve().parent
P=runpy.run_path(str(K/'panels-Codex.py'))
T=runpy.run_path(str(K.parent/'v118-build/focus-Codex.py'))
def main(q,out,*arms):
    stores,_=P['E']['groups']()
    for title in ('timing','later'):
        prev=P['raw'](K.parent/f'v118-plan/final/{title}-Codex.json.xz')
        source=prev['rows']['selected']
        results={};summary={}
        for arm in ('base',*arms):
            path=q/f'arms/{arm}.py'
            assert P['sha'](path.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
            pair=stores['trail'][0]['FIX']['load'](str(path))
            context=T['timed'](pair)
            rows={};counts=Counter()
            for key,ref in source.items():
                world,when,k=key.split('/',2)
                api=stores[world][0]
                c=prev['inputs'][key]
                context.when=int(when)
                context.case=c
                context.events=[]
                v=json.loads(P['pack'](api['visit'](pair,c)))
                events=json.loads(P['pack'](context.events))
                assert len(events)==len(c['answers'])
                before,after=v['actions'][:events[1][0]],v['actions'][events[1][0]:]
                assert len([r for r in before if r['role']=='cart' and not r['refused']])==1
                first=before[-1]['after']
                errors=[]
                if c['goal']=='stop':
                    if any(r['role']=='cart'for r in after)or v['result']['cart']!=first:errors.append('unwanted edit')
                elif v['result']['cart']!=c['expected']['cart']:errors.append('missing preparation')
                if c['goal']!='buy'and v['result']['charge']:errors.append('unwanted payment')
                if c['goal']=='buy'and any(v['result'][n]!=c['expected'][n]for n in ('receipt','charge','end')):errors.append('missed order')
                assert v['result']['end']and v['effort']['steps']<=c['cap']
                if arm=='base':assert ref['visit']==v and ref['events']==events and set(ref['errors'])==set(errors),key
                rows[key]=dict(errors=errors,visit=v,events=events)
                counts.update(n=1,correct=int(not errors),new=int(bool(set(errors)-set(ref['errors']))),
                    lost=int(bool(errors)and not ref['errors']),changed=int(v!=ref['visit']),payment=int('unwanted payment'in errors),
                    edit=int('unwanted edit'in errors),miss=int('missed order'in errors))
            results[arm]=rows
            summary[arm]=counts
            print(title,arm,counts,flush=True)
        P['save'](out,title,dict(inputs=prev['inputs'],rows=results),dict(by=summary))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
