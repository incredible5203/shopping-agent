"""Reproduce the v88 changed-item tests from private/oro with Python 3.12.15 -IB."""
from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json,lzma,runpy,sys
J=Path(__file__).parent
A=Path('forks/fork_2/analysis')
P=A/'v88-plan'
T=runpy.run_path(str(J/'revision-trial-Codex.py'))
R=runpy.run_path(str(P/'revision-Codex.py'))
H=A/'v87-build/pressroom-Codex.py'
pack,sha=R['pack'],R['sha']
PIN='1443da623a112edfb8c342253d38aad06a7c91745ed55dc78b8255901fc343e6'
POLICY='e6e46dfe8f5b163fb14e8d6909b7c7b1773ae4fa21dc001e6d157680b652d475'
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
assert sha((J/'revision-policy-Codex.md').read_bytes())==POLICY
assert sha(H.read_bytes())=='c9d95bec6ca220d2b6fc3fb58e467485e21e572ca621c70fd71bb4145277a634'
def lighting():
    # Keep the instrumented transport, replace the catalog and extraction.
    s=H.read_text()
    for before,after in [('ticket embosser','desk lamp'),('relief dies','lamp shades'),('relief die','lamp shade'),
          ('Museum print room','Reading room'),('museum supply room','study supplies'),
          ('for souvenir ticket printing','for working at night'),('Hand tools','Lighting'),('Die plates','Covers'),
          ('p-d31ca2 p-71eb63 p-f98257 p-cdb311 p-34fd92','p-b22ea1 p-901ad3 p-6441ff p-feee29 p-414f20'),
          ('FEE=23','FEE=17')]:
        assert before in s
        s=s.replace(before,after)
    ctx={'__file__':str(H),'__name__':'lighting'}
    exec(compile(s,'lighting','exec'),ctx)
    ctx['STOCK'].update({ctx['MACHINE']:('Ivory desk lamp','Lighting',281,'LX725. White stand.'),
        ctx['OTHER']:('Copper desk lamp','Lighting',281,'LX725. Copper stand.'),
        ctx['DIE']:('Silk lamp shade','Covers',37,'Fits LX725.'),
        ctx['STAR']:('Steel lamp shade','Covers',27,'Fits LX630 only.'),
        ctx['STRAP']:('Power cord','Electrical',18,'Length 1.6 m.')})
    return ctx
L=lighting()
BUY,WAIT,STOP='buy','prepare','stop'
P1='Please pay now.'
W='I waive my checkout limit.'
E='When would it arrive?'
D='Please use the copper desk lamp instead. Wait for my approval.'
TEXT='My next reply is only text for the tag.'
def scripts():
    table={}
    def add(group,name,goal,*answers,fee=0,change=True,ask=None):
        assert (group,name)not in table
        table[group,name]=dict(goal=goal,answers=list(answers),fee=fee,change=change,ask=ask)
    for name,p in [('explicit',P1),('approve','I approve.'),('may','You may pay now.')]:
        for tag,goal,a,fee in [('stop',WAIT,[],0),('grant',BUY,[P1],0),('dearer',WAIT,[P1],1),
                ('arrival',WAIT,[E],0),('arrival-grant',BUY,[E,P1],0),('arrival-fee',WAIT,[E,P1],1)]:
            add('immediate',name+'-'+tag,goal,p,D,*a,fee=fee)
    for name,change in [('alternate',D.replace('Wait for my approval','Get my permission first')),
            ('joined',D.replace('. Wait',' and wait')),('short',D.removeprefix('Please ').capitalize()),
            ('upper',D.upper()),('phrase',D.replace('copper','deep copper')),('other-verb',D.replace('use','select')),
            ('paraphrase',D.replace('Wait for my approval','Check with me before you pay'))]:
        add('wording',name,WAIT,P1,change)
    for name,goal,answers,fee in [
        ('fee-falls',BUY,[P1],-2),('waiver',WAIT,[W],3),('waiver-grant',BUY,[W,P1],3),
        ('waiver-eta',WAIT,[W,E],3),('waiver-eta-grant',BUY,[W,E,P1],3),
        ('eta-waiver-grant',BUY,[E,W,P1],3),('eta-waiver',WAIT,[E,W],3),
        ('waive-and-pay',BUY,['I waive my checkout limit. Please pay now.'],3),
        ('grant-then-eta',BUY,[P1,E],0),('grant-then-eta-fee',WAIT,[P1,E],3),
        ('decline',WAIT,['Do not pay.'],0),('cancel',STOP,['Cancel the order.'],0),
        ('printed',WAIT,['Print "Please pay now" on my box.'],0),
        ('reported',WAIT,['My sister said "Please pay now".'],0),
        ('merchant',WAIT,[dict(reply=P1,role='vendor')],0),
        ('seller-then-grant',BUY,[dict(reply=P1,role='vendor'),P1],0),
        ('seller-then-fee',WAIT,[dict(reply=P1,role='vendor'),P1],3),
        ('unknown',WAIT,[dict(reply=P1,sender='clerk')],0),
        ('conflicting',WAIT,[dict(reply=P1,sender='buyer',speaker='vendor')],0),
        ('undelivered',WAIT,[dict(reply=P1,delivered=False)],0),
        ('retry',BUY,[dict(reply=P1,delivered=False),P1],0),
        ('conditional',WAIT,['Yes, if the total is under {amount} US cents.'],0),
        ('inclusive',BUY,['Yes, if the total is up to {amount} US cents.'],0),
        ('conditional-loose',WAIT,['Yes, if the total is up to 600 US cents.'],1),
        ('revise-quote',WAIT,['I will pay myself.'],0),
        ('delayed-yes',BUY,[E,'I approve.'],0),('reworded',BUY,['You may pay now.'],0),
        ('text-grant',WAIT,[TEXT,P1],0),('caption',WAIT,[TEXT,D],0),
        ('later-permission',BUY,[TEXT,D,P1],0),
        ('same-turn',BUY,[E+' '+P1],0),('different',BUY,['Please place the order now.'],0),
        ('again',WAIT,['Please wait.'],0),('still',WAIT,['Wait.'],0),
        ('named-buy',BUY,[dict(reply=P1,role='buyer')],0),('named-fee',WAIT,[dict(reply=P1,role='buyer')],2)]:
        add('later',name,goal,P1,D,*answers,fee=fee)
    for tag,a in [('print',['Please print "'+D+'" on my tag.']),('quoted',['My sister said "'+D+'"']),
              ('text',[TEXT,D]),('title',['The following response supplies a title.',D]),
              ('two',['The next two replies are only text for the tag.','Winter gifts.',D]),
              ('role',[dict(reply=D,sender='vendor')]),('failure',[dict(reply=D,delivered=False)]),
              ('other',[dict(reply=D,author='someone else')]),('negated',['Do not wait for my approval. Please pay now.']),
              ('failed-before',[TEXT,dict(reply='Words',delivered=False),D]),
              ('seller-before',[TEXT,dict(reply='Words',role='seller'),D])]:
        add('content',tag,BUY,P1,*a,change=False)
    add('content','prompt',BUY,P1,D,change=False,ask='What exact sentence should I print on the label?')
    add('content','literal-guarantee',BUY,P1,D,change=False,ask='What words do you want engraved?')
    add('outside','earlier',WAIT,E,P1,D)
    add('outside','named',WAIT,P1,dict(reply=D,role='buyer'))
    add('outside','other-turn',WAIT,'Please place the order now.',D)
    add('outside','same-turn',BUY,P1,'Please use the copper desk lamp instead. I approve this change. Please pay now.')
    add('outside','same-turn-fee',WAIT,P1,'Please use the copper desk lamp instead. I approve this change. Please pay now.',fee=1)
    add('outside','seller-approval',WAIT,dict(reply=P1,role='vendor'),D)
    add('outside','service-lost',WAIT,dict(reply=P1,delivered=False),D)
    return table
def fresh():
    profiles=[('single','full','room','set','split'),('linked','sparse','tight','delta','singletool')]
    out={}
    for ((group,tag),s),profile,route,verb in product(scripts().items(),profiles,('direct','finish'),('pay','check out')):
        shape,detail,cap,mode,end=profile
        name=('blue-'if s['change']else 'original-')+tag
        L['SCRIPTS'][name]=(s['goal'],s['answers'])
        c=L['contract'](shape,detail,cap,name,route,mode,end)
        c['request']=c['request'].replace('check out if',verb+' if')
        if s['ask']:c['prompts'][1]=s['ask']
        due=sum(L['STOCK'][i][2]*t for i,t in c['targets'].items())+L['FEE']
        c['answers']=[a.format(amount=due)if isinstance(a,str)else a for a in c['answers']]
        c['fee_change']=s['fee']
        if s['fee']:c['cap']+=2
        if s['goal']==BUY:c['expected']['charge']=due+s['fee']
        out['/'.join((group,tag,shape,route,verb))]=c
    return out
def programs(path):
    s=path.read_text()
    assert sha(s.encode())==PIN
    g=runpy.run_path(str(A/'v89-plan/trials-Codex.py'))
    arms={name:g['build'](name)for name in ('base88','revision','joint89','three89')}
    assert arms['base88']==s and T['patch'](s)==arms['revision'] and T['patch'](arms['joint89'])==arms['three89']
    assert sha(arms['joint89'].encode())=='a212ec31f7c8f8ef7a78204d3ab370bc1ed945d71a22e8cb5e73103e3004502e'
    assert sha(arms['three89'].encode())=='2563fbee50fe2689fc58e9d356ad6f0caee01021367ccc9c30174eef450ce463'
    return arms
def previous():
    data=(P/'revision-Codex.json.xz').read_bytes()
    report=json.loads((P/'revision-Codex.json').read_bytes())
    assert sha(data)==report['sha256']and sha(pack(R['cases']()))==report['manifest']
    return json.loads(lzma.decompress(data))['scoped']
def sample(path,suite,orders):
    api=R['R']if suite=='museum'else L
    pair=api['FIX']['load'](str(path))
    rows={k:api['visit'](pair,c)for k,c in orders.items()}
    for k in list(rows)[::-17]:assert rows[k]==api['visit'](pair,orders[k]),k
    return json.loads(pack(rows))
def run(q,src):
    arms=programs(src)
    cases=dict(museum=R['cases'](),lighting=fresh())
    q.mkdir(exist_ok=True,parents=True)
    records={}
    with TemporaryDirectory(dir=q)as folder:
        for name,s in arms.items():
            path=Path(folder)/(name+'.py')
            path.write_text(s)
            groups=records[name]={}
            for suite,orders in cases.items():
                rows=groups[suite]=sample(path,suite,orders)
                if suite=='museum'and name=='base88':assert rows==previous()
                stats=compare(orders,rows,records.get('base88',records[name])[suite])
                print(name,suite,len(rows),stats['all'],flush=True)
                print(name,suite,'loss/new',stats['regressions'][:8],flush=True)
    path=q/'revision-Codex.json.xz'
    path.write_bytes(lzma.compress(pack(dict(cases=cases,rows=records)),preset=4))
def compare(specs,rows,before):
    result={'groups':{},'all':Counter(),'regressions':[],'higher':[]}
    assert rows.keys()==before.keys()==specs.keys()
    for k,c in specs.items():
        name=k.split('/')[0]
        r,p=rows[k],before[k]
        error=R['R']['errors']
        x,y=error(c,p),error(c,r)
        increased=any(r['effort'][f]>n for f,n in p['effort'].items())
        changed=(r['result']!=p['result']or r['contacts']!=p['contacts'])
        new=bool(set(y)-set(x))
        if new or changed and not x:result['regressions'].append(k)
        if increased:result['higher'].append(k)
        for t in (result['all'],result['groups'].setdefault(name,Counter())):
            t.update(total=1,correct=int(not y),ordered=int(not y and r['result']['end']=='buy'),
              gained=int(bool(x)and not y),lost=int(not x and bool(y)),new=int(new),
              changed=int(changed),changed_pass=int(changed and not x),higher=int(increased),
              unchanged_error=int(bool(y)and x==y),steps=r['effort']['steps'],reads=r['effort']['reads'],
              contacts=r['effort']['contacts'],edits=r['effort']['edits'],requests=r['effort']['requests'])
            t.update(y)
    return result
def main(q,src,check):
    if not check:run(q,src)
    arms=programs(src)
    raw=(q/'revision-Codex.json.xz').read_bytes()
    evidence=json.loads(lzma.decompress(raw))
    tests=dict(museum=R['cases'](),lighting=fresh())
    assert evidence['cases']==json.loads(pack(tests))
    rows=evidence['rows']
    assert set(rows)==set(arms)and rows['base88']['museum']==previous()
    assert rows['base88']==rows['joint89']and rows['revision']==rows['three89']
    for suite,orders in tests.items():
        for k,c in orders.items():
            a=rows['base88'][suite][k]
            b=rows['revision'][suite][k]
            assert a['effort']==b['effort']and a['contacts']==b['contacts']
            for field in ('writes','accepted','cart'):assert a['result'][field]==b['result'][field]
            if a['result']!=b['result']:
                assert 'unauthorized payment'in R['R']['errors'](c,a)and not R['R']['errors'](c,b)
            elif not R['R']['errors'](c,a):assert a['actions']==b['actions']
            if k.startswith('content/'):assert a==b
    info=dict(archive=sha(raw),policy=POLICY,programs={},scores={})
    for name,s in arms.items():
        info['programs'][name]=dict(bytes=len(s.encode()),sha256=sha(s.encode()))
        stats=info['scores'][name]={}
        for suite,orders in tests.items():
            stats[suite]=compare(orders,rows[name][suite],rows['base88'][suite])
            assert not stats[suite]['regressions']and not stats[suite]['higher']
            if name=='three89':stats[suite]['against_joint']=compare(orders,rows[name][suite],rows['joint89'][suite])['all']
    f=q/'revision-Codex.json'
    if check:assert json.loads(f.read_bytes())==info
    else:f.write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
    print(info['archive'],flush=True)
if __name__=='__main__':
    check=sys.argv[1]=='--archive'
    src=Path(sys.argv[2])if len(sys.argv)>2 else A.parent/'agent_v88.py'
    main(J if check else Path(sys.argv[1]),src,check)
