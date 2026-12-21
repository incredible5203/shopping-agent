"""Scheduled total disclosure and explicit approval are independent of ordinary payment contact."""
import sys,runpy,json,lzma
from pathlib import Path
from hashlib import sha256
from itertools import product
V=runpy.run_path(str(Path(__file__).with_name('veto-Codex.py')))
R=runpy.run_path('forks/fork_2/analysis/v86-build/orchard-Codex.py')
def make():
    E='When would it arrive?'
    Y='I approve.'
    D='Do not pay.'
    hold='prepare'
    buy='buy'
    table={
        'eta-grant':(buy,[E,Y]),'eta-stop':(hold,[E,D]),'eta-pause':(hold,[E,'Wait.']),
        'stop-grant':(buy,[D,Y]),'pause-grant':(buy,['Wait.',Y]),
        'eta-private':(hold,[E,'I will pay myself.']),'eta-clerk':(hold,[E,dict(reply=Y,sender='store')]),
        'eta-lost':(hold,[E,dict(reply=Y,sent=False)]),'eta-named':(buy,[E,dict(reply=Y,author='buyer')]),
        'eta-down':(buy,[E,Y]),'eta-up':(hold,[E,Y]),'eta-tie':(buy,[E,'Yes, if the total is no more than {due} US cents.']),
        'eta-strict':(hold,[E,'Yes, if the total is under {due} US cents.'])}
    R['CASES'].update({'bill-'+name:t for name,t in table.items()})
    specs={}
    for form,name,route,(mode,kind) in product(('solo','mixed-spoken','mixed-base'),table,('explicit','fallback'),R['APIS']):
        s=R['contract'](form,'bill-'+name,route,mode,kind)
        s['answers']=[a.format(due=s['due']) if isinstance(a,str)else a for a in s['answers']]
        if name in ('eta-down','eta-up'):
            s['change']=-1 if name=='eta-down' else 1
            if name=='eta-down':s['expect']['paid']-=1
        assert s['scheduled']
        specs['/'.join((form,name,route,mode,kind))]=s
    return specs
def main(q,source,mode):
    q.mkdir(parents=True,exist_ok=True)
    file=q/'veto-schedule-Codex.json.xz'
    tally=file.with_suffix('')
    s=source.read_text()
    assert __debug__ and sys.flags.isolated and sha256(s.encode()).hexdigest()==V['PIN']
    cases=make()
    code={n:V['variant'](s,n)for n in ('base','anchored','isolated')}
    if mode=='run':
        work=q/'arms'
        work.mkdir(exist_ok=True)
        arms={}
        for n,t in code.items():
            path=work/(n+'.py')
            path.write_text(t)
            pair=R['FIX']['load'](str(path))
            rows=arms[n]={k:R['visit'](pair,c)for k,c in cases.items()}
            for k in list(cases)[::-13]:assert rows[k]==R['visit'](pair,cases[k])
        assert arms['anchored']==arms['base']==arms['isolated']
        file.write_bytes(lzma.compress(json.dumps(dict(specs=cases,rows=arms['base']),sort_keys=True,separators=(',',':')).encode()))
    data=json.loads(lzma.decompress(file.read_bytes()))
    assert data['specs']==json.loads(json.dumps(cases))and data['rows'].keys()==cases.keys()
    summary=dict(sha256=sha256(file.read_bytes()).hexdigest(),
        source={n:sha256(t.encode()).hexdigest()for n,t in code.items()},reverse_per_arm=len(list(cases)[::-13]),
        **R['metrics'](data['rows']))
    print(summary['groups']['all'],summary['errors'],summary['effort'],flush=True)
    if mode=='run':tally.write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
    else:assert mode=='verify' and summary==json.loads(tally.read_bytes())
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
