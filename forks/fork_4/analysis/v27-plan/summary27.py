"""Paired task deltas, first visible conflict and contact opportunity. No inference."""
from collections import Counter,defaultdict
import csv,json,sys
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate27 as v

def run():
    def read(name):return v.c.read(v.HERE/'out'/(name+'.json'))['tasks']
    data=read('paid27')
    branches=read('branch27')
    dispatch=read('dispatch27')
    totals=defaultdict(Counter)
    samples=defaultdict(list)
    for row in csv.DictReader((v.HERE.parent/'v26-eval/paired.csv').read_text().splitlines()):
        k=row['task']
        r=data[k]
        g=r['group']
        assert g==row['v26_state'] and r['old']==row['v20_state']
        tags=['all','state/'+g,'transition/'+r['old']+'/'+g,'change/'+r['change'],'mode/'+r['mode'],
              'words/'+r['wording'],'size/'+str(r['size'])]
        if g=='decline_fit_ready':
            single=dispatch[k]['base']['single']
            cause='authority' if single['due'] else 'ownership' if not single['ok'] else 'allowed'
            tags.append('ready/'+cause)
        if g=='decline_fit_approval_missing':tags.append('slot/'+str(3-len(r['asks'])))
        for tag in tags:
            samples[tag].append(k)
            x=totals[tag]
            x.update(n=1,won=r['change']=='gained',lost=r['change']=='lost',approval=r['approval'],
                     granted=r['consent'],was_exposed=r['at_first']=='exposed',exposed=r['at_exit']=='exposed',
                     all_contacts=len(r['asks'])==3,early=any(z['qty']>0 and z['state'] in ('conflict','omitted') for z in r['edits']),
                     wrong_cheaper=any(z['cheaper'] for z in r['defects']),explicit=any(z['origin']=='explicit' for z in r['defects']),
                     omitted='omitted' in r['flags'],contradiction='conflict' in r['flags'])
            for mode in branches[k]['branches']:x['branch/'+mode]+=1
            for metric in ('calls','steps','messages','usd','errors'):
                def value(which):
                    raw=row[which+'_'+metric]
                    return int(Decimal(raw)*10**9) if metric=='usd' else int(raw)
                x['delta_'+('nano_usd' if metric=='usd' else metric)]+=value('v26')-value('v20')
    assert set(samples['all'])==set(data) and len(data)==540
    return dict(sha256=v.PIN,totals=totals,samples={k:sorted(x) for k,x in samples.items() if k.startswith(('ready/','slot/','change/lost','change/gained'))})
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
