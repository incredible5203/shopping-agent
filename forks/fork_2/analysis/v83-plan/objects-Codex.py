"""Hold the instruction constant while changing the printed surface and order of the clauses."""
from pathlib import Path
from itertools import product
import sys,json,runpy
M=Path(__file__).parent
C=runpy.run_path(str(M/'cancellation-Codex.py'))
T=runpy.run_path(str(M/'trials-Codex.py'))
H=C['H']
x=C['x']
q=C['q']
fee=q,'How much is shipping?'
delay=q,'How much is shipping tomorrow?'
grant=q,'Please pay now.'
rules={}
for surface in ('card','tag','label','parcel','box','plaque'):
    mark='Print "Go ahead" on my '+surface+'.'
    end=x,mark+' Cancel my order.'
    rev=x,'Cancel my order. '+mark
    words=x,'Print "Cancel my order" on my '+surface+'.'
    for mode,goal,turns in [('alone','stop',[end]),('fee','stop',[end,fee]),('reverse','stop',[rev,delay]),
        ('edit','prepare',[end,fee,C['prepare']]),('quote','buy',[words,grant]),
        ('printed stop','prepare',[words,fee]),('separate','buy',[(x,mark),fee,grant])]:
        rules[surface+'/'+mode]=('tie',goal,*turns)
def program(arm):
    if arm in ('v82','mqwax'):return T['build'](arm)
    assert arm in ('surface','combined')
    s=T['build']('local'if arm=='surface'else'mqwax')
    lineno=8070
    before=s.splitlines()[lineno-1]
    assert 'other=r'in before and before.count('card|tag|label')==1
    return T['one'](s,before,before.replace('card|tag|label','card|tag|label|box|parcel'))
def run(path):
    H['one'].__globals__['rules']=rules
    pair=H['F']['load'](str(path))
    try:
        return {'/'.join(map(str,k)):H['one'](pair,*k)for k in product(rules,('single','pair'),(0,1),('direct','finish'))}
    finally:H['one'].__globals__['rules']=C['rules']
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        f=root/f'arms/{arm}.py'
        code=program(arm)
        if arm in ('surface','combined'):f.write_text(code)
        assert f.read_text()==code and len(code.encode())<900000
        for test,runner in [('objects',run),('cancellation',C['run'])]:
            if test=='cancellation'and arm in ('mqwax','v82'):continue
            d=runner(f)
            (root/f'{test}-{arm}.json').write_text(json.dumps(d,sort_keys=True))
            print(test,arm,len(d),sum(not r['errors']for r in d.values()),sorted(set('/'.join(k.split('/')[:2]) for k,r in d.items() if r['errors'])),flush=True)
