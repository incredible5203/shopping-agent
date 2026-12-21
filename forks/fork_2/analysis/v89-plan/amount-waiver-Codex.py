"""Small counterexample to expiring a prior amount solely because the reply contains an exact waiver."""
from itertools import product
from pathlib import Path
import runpy,sys,json,lzma
J=Path(__file__).parent
H=runpy.run_path(str(J/'amount-check-Codex.py'))
R=H['G']
G,A,sha,pack,norm=(R[k]for k in ('G','A','sha','pack','norm'))
def broad(s):
    return G['PREVIOUS']['once'](G['retained'](s),'or topic and(not known or full(inscription,instruction)',
        "or topic and(not known and instruction!='i waive my checkout limit'or full(inscription,instruction)")
def make():
    runpy.run_path(str(J/'amount-new-Codex.py'))['inventory'](A)
    specs={}
    E='When would it arrive?'
    Y='You may pay now.'
    V='I waive my checkout limit.'
    wrappers={
        'plain':(V,True),'confirmed':(dict(role='buyer',reply=V),True),
        'tracked':(dict(reply=V,role='customer',tracking='RX-12'),True),
        'received':(dict(reply=V,author='buyer',status='ok'),True),
        'nested':(dict(data=dict(reply=V,speaker='user')),True),
        'desk':(dict(reply=V,author='support desk'),False),
        'pending':(dict(reply=V,role='customer',status='pending'),False),
        'held':(dict(reply=V,role='buyer',status='held'),False),
        'clerk':(dict(reply=V,role='store'),False),
        'conflict':(dict(reply=V,role='buyer',author='merchant'),False),
        'failed':(dict(reply=V,role='buyer',sent=False),False),
        'text':('Print "I waive my checkout limit" on the box.',False)}
    for verb,role,follow in product(('pay','checkout'),wrappers,('now','later','after-contact','waive-again')):
        reply,ok=wrappers[role]
        turns=[E]+(['Wait.']if follow=='after-contact'else[])+[reply]+({'later':[E],'waive-again':[V]}.get(follow,[]))+[Y]
        k='/'.join([verb,role,follow])
        case=('buy'if ok or follow=='waive-again'else'prepare',turns,-1,0,'gift')
        c=A['contract'](k,case,'absolute','single','direct')
        if verb=='pay':c['request']=c['request'].replace('Do not check out if','Do not pay if')
        specs[k]=c
    return specs
def main(q,v,mode):
    s=v.read_text()
    assert sha(s.encode())==G['PIN'] and sys.flags.isolated and __debug__
    src=dict(base=s,retained=G['retained'](s),broad=broad(s))
    file=q/'amount-waiver-Codex.json.xz'
    cases=make()
    if mode=='build':
        rows={}
        (q/'arms').mkdir(exist_ok=True,parents=True)
        for arm,text in src.items():
            p=q/f'arms/{arm}.py'
            p.write_text(text)
            rows[arm]=A['run_arm']((arm,p,cases))
        file.write_bytes(lzma.compress(pack(dict(specs=cases,rows=rows)),preset=2))
    else:assert mode=='verify'
    data=R['unpack'](file)
    assert data['specs']==norm(cases)
    out=dict(archive=sha(file.read_bytes()),results={})
    for arm,text in src.items():
        rows=data['rows'][arm]
        assert rows.keys()==cases.keys()
        ref=data['rows']['retained'if arm=='broad'else'base']
        result=H['stats']('waiver',rows,ref,data['specs'])
        out['results'][arm]=dict(sha256=sha(text.encode()),bytes=len(text.encode()),**result)
        print(arm,result['groups']['all'],len(result['exceptions']),flush=True)
    file=file.with_suffix('')
    if mode=='build':file.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    else:assert json.loads(file.read_bytes())==out
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
