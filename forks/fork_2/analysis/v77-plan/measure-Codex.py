"""Score paired cases by affected rows, not a pooled percentage."""
from collections import Counter
import json,sys
from pathlib import Path
read=lambda p:json.loads(p.read_bytes())
def diff(ref,data):
    assert ref.keys()==data.keys()
    changes={k:v for k,v in data.items() if v!=ref[k]}
    gains=[k for k,v in changes.items()if ref[k]['errors'] and not v['errors']]
    losses=[k for k,v in changes.items()if v['errors']and not ref[k]['errors']]
    new=[k for k,v in changes.items()if set(v['errors'])-set(ref[k]['errors'])]
    more=[k for k,v in changes.items()if any(v['public'][f]>ref[k]['public'][f]for f in ('models','steps','cost')) or len(v['public']['messages'])>len(ref[k]['public']['messages'])]
    return dict(cases=len(data),errors=dict(Counter(e for v in data.values()for e in v['errors'])),
                changed=len(changes),gains=gains,losses=losses,new=new,more=more,
                models=sum(v['public']['models']for v in data.values()),
                actual_changes=[k for k,v in changes.items()if v['public']!=ref[k]['public']])
def report(q):
    for name in ('routes','optics','conversations'):
        ref=read(q/f'{name}-v76.json')
        for path in sorted(q.glob(f'{name}-*.json')):
            d=diff(ref,read(path))
            print(path.name,d['errors'],*(len(d[k])for k in ('gains','losses','new','more','actual_changes')),d['models'])
    for p in sorted(q.glob('edits-*.json')):
        data=read(p)
        for k,r in data.items():
            d=diff(data['control'],r)
            print(p.name,k,d['errors'],len(d['gains']),len(d['losses']),sorted({k.split('/')[0] for k in d['new']}))
if __name__=='__main__':report(Path(sys.argv[1]))
