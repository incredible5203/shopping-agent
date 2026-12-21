"""Orchard controls for equivalent verbs, authority replacement and cap units."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,sys,json,lzma,multiprocessing
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J.parent/'v86-build/orchard-Codex.py'))
pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
sha=lambda x:T['sha256'](x).hexdigest()
def cases():
    R['CASES'].update({
      'eta':('prepare',['When would it arrive?']),'pause':('prepare',['Please wait.']),
      'grant':('buy',['When would it arrive?','Please pay now.']),
      'increase':('prepare',['When would it arrive?','Please pay now.']),
      'merchant':('prepare',['When would it arrive?',dict(reply='Please pay now.',sender='vendor')]),
      'printed':('prepare',['When would it arrive?','My neighbour said "Please pay now".']),
      'withdraw':('stop',[R['C'],'When would it arrive?']),
      'authorize':('prepare',[R['C'],'Please prepare my basket only.']),
      'recancel':('stop',[R['C'],'Please prepare my basket only.','Cancel the purchase.']),
      'renewal':('buy',['Please refill my basket with everything on my list and place the order now.'])})
    plan={}
    for form,kind,route,how in product(('solo','mixed-spoken','mixed-base'),('eta','pause','grant','increase','withdraw','authorize','recancel','prefilled',
            'fee-up','fee-down','printed','approved','merchant','renewal','bill-yes','bill-up','fresh-order','checkout-only'),('explicit','fallback'),
            ('standard','pay','cost','missing-unit','gift','stronger','conflict')):
        c=R['contract'](form,kind,route,'movement'if route=='explicit'else 'quantity','shared'if form=='solo'else 'split')
        if kind=='increase':c['change']=7
        s=c['request']
        if how!='standard':s=s.replace('check out','pay')
        if how=='cost':s=s.replace('the total exceeds','the cost exceeds')
        if how=='missing-unit':s=s.replace(' US cents.',' cents.')
        if how=='gift':s=s.replace('It is for my uncle.','It is a gift.')
        if how=='stronger':s=s.replace('Wait for my approval.','I must sign off first.')
        if how=='conflict':
            if kind not in ('prefilled','withdraw'):continue
            s=s.replace('Wait for my approval.','Wait for my approval. Leave my cart alone.')
        c['request']=s
        plan['/'.join((form,kind,route,how))]=c
    return plan
ARMS=('current87','shared88','terms88','widescope88','paired88','final88')
def execute(args):
    q,arm=args
    file=q/f'arms/{arm}.py'
    assert file.read_text()==T['build'](arm)
    pair=R['FIX']['load'](str(file))
    data={}
    for k,c in cases().items():
        v=R['visit'](pair,c)
        data[k]=v
    print(arm,len(data),flush=True)
    (q/f'transfer-{arm}.json').write_bytes(pack(data))
def score(rows,cs):
    result={}
    for arm in ARMS:
        data=rows[arm]
        assert set(cs)==set(data)
        groups={}
        for k,r in data.items():
            b=rows['current87'][k]
            errors=r['errors']
            a=dict(total=1,correct=int(not errors),lost=int(not b['errors']and bool(errors)),gain=int(bool(b['errors'])and not errors),
                new=int(bool(set(errors)-set(b['errors']))),blocked=int('missed order'in errors),
                forbidden=int('unauthorized edit'in errors),charged=int('unauthorized payment'in errors),
                increased=int(any(v>b['effort'][f]for f,v in r['effort'].items())),actions=int(b['actions']!=r['actions']),
                contacts=int(b['questions']!=r['questions']),requests=int(b['unavailable']!=r['unavailable']))
            for tag in ['all',*k.split('/')]:groups.setdefault(tag,Counter()).update(a)
        result[arm]=groups
        print(arm,dict(groups['all']),flush=True)
    assert rows['shared88']==rows['current87']
    return result
if __name__=='__main__':
    q=Path(sys.argv[1])
    path=q/'transfer-Codex.json.xz'
    if q.resolve()!=J.resolve():
        with multiprocessing.get_context('fork').Pool(3)as pool:pool.map(execute,[(q,n)for n in ARMS])
        path.write_bytes(lzma.compress(pack({a:json.loads((q/f'transfer-{a}.json').read_bytes())for a in ARMS}),preset=4))
    data=score(json.loads(lzma.decompress(path.read_bytes())),cases())
    out=dict(archive=sha(path.read_bytes()),inputs=sha(pack(cases())),groups=data)
    target=q/'transfer-Codex.json'
    if q.resolve()==J.resolve():assert json.loads(pack(out))==json.loads(target.read_bytes())
    else:target.write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
