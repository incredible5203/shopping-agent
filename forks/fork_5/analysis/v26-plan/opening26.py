"""Separate early search suppression from later pagination. Diagnostic controls only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial26 import *

def study(arm):
    a=fresh(variant(arm))
    parse,kept,route=a.Loom.parse_call,a.Loom.tools_kept,cases26.Market.route
    ledger,counts={},Counter()
    def policy(self,left):
        ends,available=kept(self,left)
        if relax and self.step==0 and available is not None and self.roles.get('search'):
            available=available|{self.roles['search']}
        return ends,available
    def request(self,path,body):
        if path!='/environment/call' and body.get('tools'):
            names=[v['function']['name'] for v in body['tools']]
            if 'find_products' in names:counts['listed']+=1
            if 'Only these tools are accepted from here on' in str(body['messages']):counts['restriction']+=1
        return route(self,path,body)
    def inspect(self,call,seen,allowed):
        result=parse(self,call,seen,allowed)
        if call.get('function',{}).get('name')=='find_products' and self.step==0:
            counts['requested']+=1
            if 'find_products' not in allowed:
                assert isinstance(result,str) and 'too few steps' in result
                counts['blocked']+=1
        return result
    with patch.object(a.Loom,'parse_call',inspect),patch.object(a.Loom,'tools_kept',policy),patch.object(cases26.Market,'route',request):
        for g in ('reserve','together','consent'):
            for k,ref in get(arm,g).items():
                if ref['max_steps']>8:continue
                entry=ledger[g+'/'+k]={}
                for relax in (False,True):
                    counts.clear()
                    row=normalize(cases26.one(a,g,k))
                    if not relax:assert row==ref,(arm,g,k)
                    for key in ('input','inventory','expected','authority','expected_pick','query','limit'):
                        assert row[key]==ref[key]
                    entry['open' if relax else 'normal']=dict(counts=dict(counts),outcome=row['result'],
                        actions=row['actions'],fees=row['fees'],terminal=row['terminal'],contacts=row['contacts'],
                        checks=row['page_checks'],steps=row['steps'],calls=len(row['models']),paid=row['paid'],
                        digest=sha(encode(row).encode()))
    checks={}
    for g in ('reserve','together','consent'):
        rows=[v for k,v in ledger.items() if k.startswith(g+'/')]
        blocked=[r for r in rows if r['normal']['counts'].get('blocked')]
        checks[g]=dict(total=len(rows),blocked=len(blocked),
            transitions=Counter(r['normal']['outcome']+' to '+r['open']['outcome'] for r in rows),
            on_blocked=Counter(r['normal']['outcome']+' to '+r['open']['outcome'] for r in blocked),
            attempts=sum(r['normal']['counts']['blocked'] for r in blocked))
    return dict(control=identity(arm),groups=checks,records=ledger)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    pinned()
    data={arm:study(arm) for arm in ('v25',FINAL)}
    for arm,result in data.items():print(arm,result['groups'])
    check('opening.json.xz',data,'--record' in sys.argv)
