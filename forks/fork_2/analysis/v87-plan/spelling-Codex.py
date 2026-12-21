"""Vary only quantity spelling, dialogue and payment facts in an independent shop."""
from pathlib import Path
from itertools import product
from hashlib import sha256
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J.parent/'v86-build/orchard-Codex.py'))
expand=runpy.run_path(str(J/'numbers-Codex.py'))['program']
def contracts():
    cases={}
    scripts={
      'approve':('buy',['I approve.']),'direct':('buy',['Pay now.']),
      'synonym':('buy',['You have my permission to purchase everything now.']),
      'later':('buy',['When will my order arrive?','You may pay now.']),
      'limit':('prepare',['When would it arrive?','I approve.']),
      'question':('prepare',['When would it arrive?']),
      'joint':('buy',['When will my order arrive? You may pay now.']),
      'wait':('prepare',['Please wait.']),
      'withdraw':('stop',[R['C'],'When would the order arrive?']),
      'restore':('prepare',[R['C'],'You may edit my cart. Do not pay.']),
      'second':('stop',[R['C'],'You may edit my cart. Do not pay.','Cancel my order.']),
      'fresh':('buy',[R['C'],'I changed my mind. Please order all the requested products and pay now.']),
      'repeat':('prepare',['When would it arrive?','Wait.','When would it arrive?','I approve.']),
      'quote':('prepare',['Please print "I approve" on the box.'])}
    R['CASES'].update(scripts)
    for (n,word),spell,form,name,route in product(enumerate('six seven eight nine ten'.split(),6),('digit','word'),('one','two'),scripts,('explicit','fallback')):
        units=[n] if form=='one' else [n,2]
        text=(word if spell=='word'else str(n))+' grafting knives'+(' and two tree guards' if form=='two'else '')
        R['FORMS']['trial-spoken']=text,units
        c=R['contract']('trial-spoken',name,route,'movement'if route=='explicit' else 'quantity','shared'if form=='two'else 'split')
        if name in ('limit','repeat'):c['change']=1
        cases['/'.join((spell,str(n),form,name,route))]=c
    return cases
def assess(inputs,rows):
    result={}
    for arm,records in rows.items():
        assert records.keys()==inputs.keys()
        def counts(spell):
            total=Counter()
            for k,v in records.items():
                if not k.startswith(spell+'/'):continue
                total.update(v['errors'])
                total.update(correct=int(not v['errors']),cases=1,steps=v['effort']['steps'],writes=v['effort']['writes'],
                    authorized=int(bool(v['actual']['checkout'])and 'unauthorized payment'not in v['errors']))
            return total
        diff=[k for k in records if k.startswith('word/')and records[k]!=records[k.replace('word/','digit/')]]
        result[arm]=dict(word=counts('word'),digit=counts('digit'),different=len(diff))
    assert len(inputs)==560 and rows['current'].keys()==inputs.keys()
    for a,b in [('current','expanded'),('together','both')]:
        x,y=rows[a],rows[b]
        assert all(y[k]==x[k.replace('word/','digit/')]for k in x)
        result[b]['lose']=sorted(k for k in x if not x[k]['errors']and y[k]['errors'])
        result[b]['gain']=sorted(k for k in x if x[k]['errors']and not y[k]['errors'])
    return result
def main(q,check):
    cases=contracts()
    f=q/'spelling-Codex.json.xz'
    g=q/'spelling-Codex.json'
    plans={k:T['build'](k)for k in ('current','together')}
    plans.update(expanded=expand(plans['current']),both=expand(plans['together']))
    if not check:
        rows={}
        for arm,s in plans.items():
            path=q/f'arms/{arm}.py'
            if arm in ('current','together'):assert path.read_text()==s
            else:path.write_text(s)
            pair=R['FIX']['load'](str(path))
            rows[arm]={k:R['visit'](pair,c)for k,c in cases.items()}
            for k in list(rows[arm])[::-23]:assert R['visit'](pair,cases[k])==rows[arm][k]
            print(arm,'done',flush=True)
        f.write_bytes(lzma.compress(json.dumps(dict(cases=cases,rows=rows),sort_keys=True).encode()))
    data=json.loads(lzma.decompress(f.read_bytes()))
    assert data['cases']==json.loads(json.dumps(cases))
    out=dict(sha256=sha256(f.read_bytes()).hexdigest(),sources={k:T['meta'](s)for k,s in plans.items()},results=assess(cases,data['rows']))
    if check:assert json.loads(g.read_bytes())==out
    else:g.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    for k,t in out['results'].items():print(k,t['word'],len(t.get('gain',[])),len(t.get('lose',[])),t.get('lose',[])[:2])
if __name__=='__main__':main(J if sys.argv[1]=='--archive'else Path(sys.argv[1]),sys.argv[1]=='--archive')
