"""Challenge the quotation recognizer and the payment reader with identical text."""
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product
import json,lzma,runpy,sys
J=Path(__file__).parent
R=runpy.run_path(str(J/'caption-Codex.py'))
Z=runpy.run_path(str(J/'change-dual-Codex.py'))
H,T,sha,pack=[R[k]for k in ('H','T','sha','pack')]
B,P,K,E,Y,V,C,OK,LABEL,PAY=[R[k]for k in ('B','P','K','E','Y','V','C','OK','LABEL','PAY')]
def cases():
    patterns={}
    def add(group,name,goal,reply=OK,first=E,fee=0,suffix='',form='plain',question=None):
        patterns[group,name]=(goal,[first,reply],form,'before',fee),suffix,question
    for name,value in [('bare',OK.replace('my label','label')),('short',OK.replace('my label','box')),
          ('passive','The text on the card should read "Cancel my order". '+PAY),
          ('plaque','The message on the plaque should say "Call off the order". '+PAY),
          ('no-label','Please say "Cancel my order". '+PAY),
          ('single',OK.replace('"',"'")),('ordinary',OK),('uppercase',OK.upper()),
          ('nonliteral','Place the lamp on my label. '+PAY)]:
        add('paired',name,B,value)
        add('paired',name+'-fee',P,value,fee=3)
    for name,extra in [('code','Pay only if I say violet.'),('literal','My next two replies are only text for the tag.'),
          ('delay','Do not pay today.'),('subject','This purchase needs prior approval from my manager.'),
          ('unresolved','Check the size with me before you pay.'),('hold','Wait until tomorrow before paying.')]:
        add('restricted',name,P,suffix=' '+extra)
    add('restricted','locked',K,form='locked')
    add('restricted','two-lower',P,form='lower',fee=1)
    add('restricted','two-higher',P,form='higher',fee=1)
    add('restricted','initial-withdrawal',K,first=C)
    add('restricted','prior-veto',B,first=V)
    add('restricted','literal-question',P,question='What text should I put on the ticket?')
    add('restricted','literal-turn',P,first='Please treat my next reply only as text.')
    add('restricted','previous-purchase',P,first=Y,fee=2)
    add('restricted','third-party',P,dict(reply=OK,role='supplier'))
    add('restricted','competing-speakers',P,dict(reply=OK,author='buyer',speaker='vendor'))
    add('restricted','failed',P,dict(reply=OK,success=False))
    add('restricted','untrusted',P,dict(reply=OK,sender='clerk',delivered=True))
    for name,text in [('suffix',OK+' Cancel the purchase.'),('prefixed','Cancel my order. '+LABEL),
       ('middle','Print "Go ahead" on my tag. Please cancel my order.'),
       ('real-last','The text on the tag should read "Please pay now". Cancel everything.'),
       ('newer',OK+' Do not pay.'),('deny',LABEL+' I do not approve this order.'),
       ('truncated',LABEL+' I approve this wording.'),('misleading',LABEL+' He said "I approve this order. Please pay now."'),
       ('nested','Print "Cancel my order. I approve this order. Please pay now." on my tag.'),
       ('both-quoted',LABEL+' Print "I approve this order. Please pay now." on my tag.'),
       ('paused',LABEL+' I approve this order. Wait before you pay.'),
       ('withdraw',OK+' I revoke my approval.'),('inspection',LABEL+' Has my order been cancelled?')]:
        goal=K if name in ('suffix','prefixed','middle','real-last')else P
        add('outside',name,goal,text)
    out={}
    for ((group,tag),(rule,suffix,question)),(shape,mode,end,route),verb in product(patterns.items(),
          [('one','exact','double','direct'),('linked','delta','shared','finish')],('pay','check out')):
        name='study-'+group+'-'+tag
        H['RULES'][name]=rule
        c=H['contract'](shape,name,verb,mode,end,route)
        c['request']+=suffix
        if question:c['prompts'][1]=question
        out['/'.join((group,tag,shape,verb))]=c
    return out
def main(q,src,check):
    assert sha(src.read_bytes())==R['PIN']
    s=src.read_text()
    programs=dict(v89=s,caption=T['patch'](s),strict=T['strict'](s),selected=Z['selected'](s))
    f=q/'caption-stress-Codex.json.xz'
    g=q/'caption-stress-Codex.json'
    earlier=q/'caption-Codex.json.xz'
    assert sha(earlier.read_bytes())==json.loads((q/'caption-Codex.json').read_bytes())['archive']
    base=json.loads(lzma.decompress(earlier.read_bytes()))
    first=R['contracts']()
    more=cases()
    assert json.loads(pack(first))==base['cases']
    if not check:
        rows={}
        with TemporaryDirectory(dir=q)as folder:
            for name,text in programs.items():
                tmp=Path(folder)/(name+'.py')
                tmp.write_text(text)
                pair=H['FIX']['load'](str(tmp))
                rows[name]={}
                for label,specs in [('new',more),('previous',first)]:
                    if label=='previous'and name in base['rows']:values=base['rows'][name]
                    else:
                        values={k:H['visit'](pair,c)for k,c in specs.items()}
                        for k in list(values)[::-17]:assert values[k]==H['visit'](pair,specs[k])
                    rows[name][label]=json.loads(pack(values))
                    score=R['assess'](specs,rows['v89'][label],rows[name][label])
                    print(name,label,score['total'],score['adverse'][:6],flush=True)
        f.write_bytes(lzma.compress(pack(dict(cases=more,rows=rows)),preset=4))
    data=json.loads(lzma.decompress(f.read_bytes()))
    rows=data['rows']
    assert data['cases']==json.loads(pack(more))and rows.keys()==programs.keys()
    info=dict(archive=sha(f.read_bytes()),prior=sha(earlier.read_bytes()),programs={},results={})
    for name,text in programs.items():
        info['programs'][name]=dict(bytes=len(text.encode()),sha256=sha(text.encode()))
        stats=info['results'][name]={}
        for label,specs in [('new',more),('previous',first)]:
            if label=='previous'and name in base['rows']:assert rows[name][label]==base['rows'][name]
            stats[label]=R['assess'](specs,rows['v89'][label],rows[name][label])
    assert rows['strict']==rows['selected']
    for group,visits in [('previous',first),('new',more)]:
        for k,c in visits.items():
            a,b=rows['v89'][group][k],rows['strict'][group][k]
            assert a['contacts']==b['contacts']and a['result']['writes']==b['result']['writes']
            if a['result']!=b['result']:
                assert 'missed order'in H['issues'](c,a)and not H['issues'](c,b),k
        assert not info['results']['strict'][group]['higher']
    assert len(info['results']['caption']['new']['adverse'])==8
    if check:assert json.loads(g.read_bytes())==info
    else:g.write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    check=sys.argv[1]=='--archive'
    main(J if check else Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else R['A'].parent/'agent_v89.py',check)
