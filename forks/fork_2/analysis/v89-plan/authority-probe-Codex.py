"""Independent v89 comparison of the last continuation line with and without sender validation."""
from pathlib import Path
from itertools import product
from hashlib import sha256
from multiprocessing import get_context
from collections import Counter
import runpy,sys,lzma,json
D=Path('forks/fork_2/analysis/v89-plan')
G=runpy.run_path(str(D/'amount-Codex.py'))
A=runpy.run_path('forks/fork_2/analysis/v86-plan/arrival-Codex.py')
F=runpy.run_path('forks/fork_2/analysis/v88-plan/renewal-Codex.py')
pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
sha=lambda x:sha256(x).hexdigest()
def grounded(s):
    t=G['retained'](s)
    line,=[v for v in t.splitlines(True)if 'if adj and topic and full('in v]
    t=t.replace(line,'')
    before="            if self.reply_failed or topic and(not known or full(inscription,instruction)"
    return G['PREVIOUS']['once'](t,before,line.replace('if adj and topic','if adj and not self.reply_failed and known and topic')+before)
def build(s,arm):
    if arm.startswith('joint-'):s=F['trial'](s,'factual')
    return {'patch':G['patch'],'retained':G['retained'],'grounded':grounded}[arm.split('-')[-1]](s)
def cases():
    K='My original instructions are unchanged.'
    V='I waive my checkout limit.'
    Y='You may pay now.'
    D='Do not pay.'
    E='When would it arrive?'
    X='Yes, if the total is under {amount} US cents.'
    T='Yes, if the total is at most 4000 US cents.'
    specs={}
    for verb,form in product(('pay','checkout'),('single','mixed')):
        def add(group,name,goal,*words,limit=-1,topic=None,suffix=''):
            k='/'.join([verb,form,group,name])
            assert k not in specs
            c=A['contract'](name,('stop'if name=='renewal'else'buy' if goal else'prepare',words,limit,0,'gift'),
                'absolute'if form=='single'else'delta',form,'direct'if verb=='pay'else'finish')
            if verb=='pay':c['request']=c['request'].replace('Do not check out if','Do not pay if')
            if topic:c['turns'][2]=(topic,c['turns'][2][1])
            c['request']+=suffix
            specs[k]=c
        for role,wrap in [('plain',lambda x:x),('customer',lambda x:dict(reply=x,role='customer')),
                ('tracked',lambda x:dict(reply=x,role='customer',tracking='A-2')),
                ('desk',lambda x:dict(reply=x,role='support desk')),
                ('unrelated',lambda x:dict(reply=x,order='other',speaker='driver assistant')),
                ('vendor',lambda x:dict(reply=x,role='merchant')),
                ('nested',lambda x:dict(data=dict(reply=x,role='report desk'))),
                ('conflict',lambda x:dict(reply=x,sender='buyer',speaker='dispatcher')),
                ('pending',lambda x:dict(reply=x,status='held')),
                ('tag',lambda x:dict(label=x))]:
            for message,value in [('keep',K),('unrecognized','The parcel is ready.'),('pause','Wait, please.'),('negative','I do not waive my checkout limit.')]:
                add(role,message,False,E,D,wrap(value),Y)
            add(role,'tie',True,E,D,wrap(K),Y,limit=0)
            add(role,'expired',True,E,D,V,wrap(K),Y)
            add(role,'later-waiver',True,E,D,wrap(K),V,Y)
        for label,text in [('keep',K),('pause','Wait, please.'),('late','Not yet.'),('veto','I do not waive my checkout limit.'),('defer','Please do not pay yet.')]:
            add('print',label,False,E,D,'Print "'+text+'" on the box.',Y)
            add('print-other',label,True,E,D,V,'Print "'+text+'" on the box.',Y)
            add('next',label,False,E,D,'The next answer is the exact text to print.',text,Y)
            add('print-question',label,False,E,D,text,Y,topic='What text should I put on the label?')
            add('print-with-grant',label,True,E,D,'Print "'+text+'" on the box. I approve this order. Please pay now.',limit=0)
            add('new-order',label,True,E,D,'I waive my checkout limit. Please order these items for Sam instead.',text,Y)
            add('new-amount',label,True,E,D,'I withdraw my prior condition. Yes, if the total is at most 4000 US cents.',text,Y)
            add('new-lower',label,False,E,D,'Do not pay if the total exceeds 10 US cents.',text,Y,limit=0)
            add('earlier-waiver',label,True,E,V,text,D,E,Y)
            add('post-release',label,True,E,D,V,text,E,Y)
            add('looser',label,False,E,D,text,T)
            add('strict-tie',label,False,E,D,text,X,limit=0)
            add('new-request',label,True,E,D,'Please start a separate order for these products. I waive the previous checkout limit.',text,Y)
            add('different-caption',label,False,E,D,text,Y,suffix=' The printed label reads "Note".')
        add('alternate','immediate',False,E,D,K,Y)
        add('alternate','delivery',False,E,'What will shipping cost?',K,Y)
        add('alternate','renewal',False,'Cancel my purchase.','Please refill my cart with everything I requested.',E,K,'Cancel my order.')
    return specs
def execute(job):
    q,v,arm=job
    text=build(v.read_text(),arm)
    p=q/(arm+'.py')
    p.write_text(text)
    result=A['run_arm']((arm,p,cases()))
    (q/(arm+'.json')).write_bytes(pack(result))
def main(q,v,mode):
    q.mkdir(exist_ok=True,parents=True)
    s=v.read_text()
    assert sha(s.encode())==G['PIN'] and __debug__ and sys.flags.isolated
    arms=['patch','retained','grounded','joint-patch','joint-retained','joint-grounded']
    file=q/'authority-probe-Codex.json.xz'
    cs=cases()
    if mode=='run':
        with get_context('fork').Pool(2)as pool:pool.map(execute,[(q,v,a)for a in arms])
        rows={a:json.loads((q/(a+'.json')).read_bytes())for a in arms}
        base=rows['patch']
        delta={a:{k:r for k,r in rows[a].items()if base[k]!=r}for a in arms[1:]}
        file.write_bytes(lzma.compress(pack(dict(specs=cs,base=base,delta=delta)),preset=2))
    else:assert mode=='verify'
    data=json.loads(lzma.decompress(file.read_bytes()))
    assert data['specs']==json.loads(pack(cs))
    rows={a:data['base']|data['delta'].get(a,{})for a in arms}
    result=dict(sha256=sha(file.read_bytes()),arms={})
    for arm,values in rows.items():
        ref=rows['joint-patch'if arm.startswith('joint-')else'patch']
        assert values.keys()==ref.keys()==cs.keys()
        groups={}
        for k,r in values.items():
            b=ref[k]
            pos=not r['errors']
            bad=any(val!=b['actual'][key]and val!=data['specs'][k]['expected'][key]for key,val in r['actual'].items())
            m=dict(cases=1,correct=int(pos),valid=int(pos and r['end']=='buy'),prohibited=int('unauthorized charge'in r['errors']),
              lost=int(not pos and not b['errors']),gain=int(pos and bool(b['errors'])),new=int(bool(set(r['errors'])-set(b['errors']))),
              changed=int(r['calls']!=b['calls']),adverse=int(bad),higher=int(any(val>b['resources'][key]for key,val in r['resources'].items())))
            for label in ('all',*k.split('/')):groups.setdefault(label,Counter()).update(m)
        pairs={}
        for role in ('desk','unrelated','nested','pending','tag','vendor','conflict','plain','customer','tracked'):
            paid={k.rsplit('/',1)[0]for k in values if '/'+role+'/'in k}
            pairs[role]=sum(values[p+'/keep']['actual']['paid']!=values[p+'/unrecognized']['actual']['paid']for p in paid)
        raw=build(s,arm).encode()
        result['arms'][arm]=dict(sha256=sha(raw),bytes=len(raw),groups=groups,changed_by_text=pairs)
        print(arm,groups['all'],pairs,flush=True)
    file=file.with_suffix('')
    if mode=='run':file.write_text(json.dumps(result,indent=1,sort_keys=True)+'\n')
    else:assert result==json.loads(file.read_bytes())
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
