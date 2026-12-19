"""Separate rejected feasible orders, approved failures and abstentions without treating agreement as a label."""
from pathlib import Path
import sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core25 import *

def compare():
    rows=[v for v in csv.DictReader(read('recorded.csv').splitlines()) if v['kind']=='CHECK']
    known=[v for v in rows if v['label']]
    assert len(rows)==217 and len(known)==199
    uniq=lambda seq:{(v['task'],v['basket']):v for v in seq}
    first=list(uniq(known[::-1]).values())
    last=list(uniq(known).values())
    assert len(first)==46
    def report(sample):
        out={'n':len(sample),'tasks':len({v['task'] for v in sample})}
        def score(vote,label):
            if vote=='':return 'defer'
            if vote=='True':return 'accepted_right' if vote==label else 'accepted_wrong'
            return 'refused_right' if label=='True' else 'refused_wrong'
        for method in ('model_vote','code_vote','guard_vote','always_yes','always_no'):
            out[method]=Counter(score(v.get(method,'True' if method=='always_yes' else 'False'),v['label']) for v in sample)
        out['cross']=Counter('/'.join((v['model_vote'] or '?',v['code_vote'] or '?',v['label'])) for v in sample)
        return out
    return {k:report(v) for k,v in [('all',known),('first',first),('last',last),('later',[v for v in known if int(v['run'])>=82]),
              ('at_least_5',[v for v in first if int(v['support'])>=5]),('at_least_10',[v for v in first if int(v['support'])>=10])]}

def pairs():
    unique={}
    counts={}
    for group in ('schema','intent','exact','total','joint'):
        a,b=[read('data/'+arm+'/'+group+'.json.xz') for arm in ('v24','FPLS')]
        for k,r in a.items():
            w=b[k]
            token=sha(encode([[x[f] for f in ('input','inventory','models','observations','expected','expected_pick','limit','authority')] for x in (r,w)]).encode())
            pair=(r['result'],w['result'])
            assert unique.setdefault(token,pair)==pair
            counts.setdefault(group,set()).add(token)
    return dict(n=len(unique),by_panel={k:len(v) for k,v in counts.items()},transitions=Counter(x+' to '+y for x,y in unique.values()))

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    data=dict(order=compare(),pairs=pairs())
    check('sensitivity.json',data,'--record' in sys.argv)
    for k,r in data['order'].items():print(k,r['n'],r['model_vote'],r['always_yes'])
    print(data['pairs'])
