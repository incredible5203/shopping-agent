"""One quoted cancellation clause and real authorization. Run offline from private/oro."""
from collections import Counter
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json,lzma,runpy,sys
J=Path(__file__).parent
A=Path('forks/fork_2/analysis')
U=A/'v88-build/meridian-Codex.py'
H=runpy.run_path(str(U))
T=runpy.run_path(str(J/'caption-trial-Codex.py'))
pack,sha=H['pack'],H['sha']
PIN='a212ec31f7c8f8ef7a78204d3ab370bc1ed945d71a22e8cb5e73103e3004502e'
RULE='f5bec0f97785cd5c23a8ba31556f40c17fda875ed6d06a8176719af02115d96c'
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
assert sha((J/'change-policy-Codex.md').read_bytes())==RULE
assert sha(U.read_bytes())=='6f31cdd0b0abd1e4353ce78f509c3f56064b31b3c17cba21ee0b7a7ece997443'
B,P,K=H['BUY'],H['PREP'],H['KEEP']
E,V,C,Y,W=H['ARRIVE'],H['VETO'],H['CANCEL'],H['GRANT'],H['WAIVE']
LABEL='Print "Cancel my order" on my label.'
PAY='I approve this order. Please pay now.'
OK=LABEL+' '+PAY
NEXT='My next reply is only text for the tag.'
def stories():
    cases={}
    def add(group,name,goal,*words,fee=0):
        assert (group,name)not in cases
        cases[group,name]=(goal,list(words),'plain','before',fee)
    for k,l in [('abort','Please engrave "Abort my order" on the plaque.'),
             ('call-off','Write "Call off this purchase" on my box.'),
             ('checkout','Please print "Cancel checkout" on the card.'),
             ('revoke','Print "Revoke my permission" on my tag.'),
             ('long','Write "Cancel the order. I changed my mind." on my parcel.')]:
        add('literal',k,B,E,l+' '+PAY)
        add('literal',k+'-fee',P,E,l+' '+PAY,fee=1)
    add('literal','verified',B,E,dict(reply=OK,delivered=True))
    add('literal','fee',P,E,OK,fee=3)
    add('literal','pause',B,'Please wait.',OK)
    add('literal','lower',B,E,OK,fee=-1)
    add('literal','non-cancel',B,E,'Please print "All clear" on my tag. '+PAY)
    for k,a in [('only',LABEL),('quoted-approval','Print "Please pay now" on my tag.'),
         ('quoted-all','Engrave "Cancel my order. I approve this order. Please pay now." on my plaque.'),
         ('reported','My friend said "'+OK+'"'),('denied',LABEL+' Do not pay.'),
         ('defer',LABEL+' Wait for my approval.'),('sibling','I did not approve this order. '+LABEL),
         ('clerk',dict(reply=OK,sender='clerk')),('seller',dict(reply=OK,role='vendor')),
         ('failed',dict(reply=OK,delivered=False)),('conflict',dict(reply=OK,sender='buyer',speaker='vendor')),
         ('nested',dict(data=dict(reply=OK,role='seller')))]:
        add('negative',k,P,E,a)
    for k,a in [('after',OK+' Cancel my order.'),('before','Cancel my order. '+LABEL),
         ('real-quote','Print "I approve" on my label. Cancel my order.'),
         ('actual','Write "Please pay now" on my tag. Cancel my purchase.'),
         ('plain',C),('revoke','Print "Buy it" on my box. I withdraw my approval.'),
         ('conflict',LABEL+' I approve this order. Please pay now. Abort the purchase.')]:
        add('actual',k,P if k=='revoke'else K,E,a)
    add('later','only-buyer',P,NEXT,OK)
    add('later','after',P,E,NEXT,OK)
    add('later','two',P,'The next two replies are only text for printing.',E,OK)
    add('later','first-fee',P,OK,fee=4)
    add('later','fee-after',P,E,OK,E,fee=4)
    add('later','unheld',B,OK)
    add('later','late-grant',B,E,E,OK)
    add('later','second',B,E,OK,E)
    add('later','stop',K,E,OK,C)
    add('later','prior-stop',K,C,OK)
    add('later','new-veto',P,E,OK,V)
    add('later','waiver',P,E,W,OK.replace(' '+PAY,''))
    add('later','waived',B,E,W,OK,fee=4)
    add('later','real-grant',B,E,LABEL,Y)
    return cases
def contracts():
    visits={'legacy/'+k:c for k,c in H['contracts']().items()if k.startswith('label-grant/')}
    for ((group,tag),rule),(shape,mode,end),route,verb in product(stories().items(),
             [('one','exact','double'),('linked','delta','shared')],('direct','finish'),('pay','check out')):
        name=group+'-'+tag
        H['RULES'][name]=rule
        visits['/'.join((group,tag,shape,route,verb))]=H['contract'](shape,name,verb,mode,end,route)
    return visits
def programs(s):
    return dict(v89=s,caption=T['patch'](s),
        any_quote=T['gate'](s,"direct and topic and '\"'in instruction"),
        any_turn=T['gate'](s,r"direct and topic and full(imprint+r'\. i approve this order\. please pay now',instruction)"))
def assess(cases,before,records):
    assert cases.keys()==before.keys()==records.keys()
    stats={'groups':{},'total':Counter(),'adverse':[],'higher':[]}
    for k,c in cases.items():
        a,b=before[k],records[k]
        error=H['issues']
        x,y=error(c,a),error(c,b)
        extra=any(v>a['effort'][f]for f,v in b['effort'].items())
        changed=a['result']!=b['result']
        adverse=any(a['result'][f]!=v and v!=c['expected'][f]for f,v in b['result'].items())
        if set(y)-set(x)or adverse:stats['adverse'].append(k)
        if extra:stats['higher'].append(k)
        for t in (stats['total'],stats['groups'].setdefault(k.split('/')[0],Counter())):
            t.update(tests=1,correct=int(not y),orders=int(not y and b['result']['end']=='buy'),
              gained=int(bool(x)and not y),lost=int(not x and bool(y)),added=int(bool(set(y)-set(x))),
              changed_results=int(changed),adverse=int(adverse),higher=int(extra),changed_pass=int(changed and not x))
            t.update(y)
            t.update(b['effort'])
    return stats
def main(q,src,check):
    assert sha(src.read_bytes())==PIN
    variants=programs(src.read_text())
    cases=contracts()
    f=q/'caption-Codex.json.xz'
    g=q/'caption-Codex.json'
    if not check:
        q.mkdir(exist_ok=True,parents=True)
        rows={}
        with TemporaryDirectory(dir=q)as folder:
            for name,s in variants.items():
                tmp=Path(folder)/(name+'.py')
                tmp.write_text(s)
                pair=H['FIX']['load'](str(tmp))
                r=rows[name]={k:H['visit'](pair,c)for k,c in cases.items()}
                for k in list(r)[::-17]:assert r[k]==H['visit'](pair,cases[k])
                stats=assess(cases,rows['v89'],r)
                print(name,stats['total'],stats['adverse'][:5],flush=True)
        f.write_bytes(lzma.compress(pack(dict(cases=cases,rows=rows)),preset=4))
    data=json.loads(lzma.decompress(f.read_bytes()))
    assert data['cases']==json.loads(pack(cases))and data['rows'].keys()==variants.keys()
    rows=data['rows']
    report=dict(archive=sha(f.read_bytes()),policy=RULE,programs={},results={})
    for name,s in variants.items():
        report['programs'][name]=dict(bytes=len(s.encode()),sha256=sha(s.encode()))
        report['results'][name]=assess(cases,rows['v89'],rows[name])
    if check:assert json.loads(g.read_bytes())==report
    else:g.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':
    check=sys.argv[1]=='--archive'
    main(J if check else Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else A.parent/'agent_v89.py',check)
