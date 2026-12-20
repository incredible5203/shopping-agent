"""Contrast storage, an unsafe token heuristic and a proposed equality contract given independently grounded fields."""
import sys,json,runpy,re
from decimal import Decimal
from pathlib import Path
C=runpy.run_path(str(Path(__file__).with_name('pack-Codex.py')))
# Inputs are analyst-supplied readings. No claim about extracting them from raw sentences.
# (displayed text, operator, value, unit, independent scope metadata)
def make(raw,op,val,unit='',**kw):
    d=dict(actor='customer',line=1,field='width',op=op,value=val,unit=unit,reference=None,epoch=1)
    return raw,d|kw
def key(d):
    d=d.copy()
    if d['unit'] in ('cm','m','mm','in'):
        d['value']=Decimal(d['value'])*Decimal({'cm':'10','mm':'1','m':'1000','in':'25.4'}[d['unit']])
        d['unit']='mm'
    return d
def trials():
    one=make('width: at most 1 m','<=','1','m')
    grey=make('color: grey','=','grey',field='colour')
    ref=make('finish: same as listing A','match',None,field='finish',reference=('A','B'))
    for b in (one,make('width: at most 100 cm','<=','100','cm'),make('width: no wider than 1000 mm','<=','1000','mm')):
        yield True,one,b
    yield True,grey,make('colour: grey','=','grey',field='colour')
    yield True,ref,make('finish: match the page linked by A','match',None,field='finish',reference=('A','B'))
    yield True,make('width: exactly 1 inch','=','1','in'),make('width: 25.4 mm','=','25.4','mm')
    for b in (make('width: under 1 m','<','1','m'),make('width: at least 1 m','>=','1','m'),
              make('width: at most 1 in','<=','1','in'),make('width: at most 1 m','<=','1','m',line=2),
              make('width: at most 1 m','<=','1','m',epoch=2),make('width: at most 1 m','<=','1','m',actor='shop')):
        yield False,one,b
    yield False,grey,make('colour: not grey','!=','grey',field='colour')
    yield False,grey,make('trim color: grey','=','grey',field='trim colour')
    yield False,ref,make('finish: same as listing A','match',None,field='finish',reference=('A','C'))
    yield False,ref,make('finish: different from listing A','exclude',None,field='finish',reference=('A','B'))
    yield False,make('plug: USB A to USB C','=','a-c',field='plug'),make('plug: USB C to USB A','=','c-a',field='plug')
    yield False,make('capacity: 700 MB','=','700','MB',field='capacity'),make('capacity: 700 MB or more','>=','700','MB',field='capacity')
def storage(arm):
    C['use'](arm)
    e=C['h'].run('R59-03-tight-messages',mod=C['h'].load())['_ep']
    data=[]
    for expected,(a,left),(b,right) in trials():
        assert (key(left)==key(right))==expected
        row=dict(expected_same=expected,text=[a,b],slots=[left,right],tokens=set(re.findall(r'\w+',a.lower()))==set(re.findall(r'\w+',b.lower())))
        if all(left[k]==right[k]for k in ('line','actor','epoch','reference')):
            e.items[0].told=[]
            added=[]
            for n in (a,b):e.take_heard(dict(needs=[dict(item=1,need=n)]),added)
            row['v73_stored']=list(e.items[0].told)
        data.append(row)
    e.hear_reads=1
    e.items[0].told=[]
    skips={r:e.quiet_reply([(1,'What color would you like for the smartphone?',r)])for r in (
        'Grey.', 'Please make it grey.', 'Color must be grey.', 'Blue.', 'Anything works for me.', 'One question at a time.', 'Not blue.')}
    e.items[0].musts=['color: grey','width: at most 1 m']
    e.items[0].dropped=[]
    e.take_changes({'free':[{'item':1,'property':'color'}]},[])
    return dict(pairs=data,quiet=skips,free_dropped=e.items[0].dropped)
control=storage('v73')
assert storage('uz')==storage('k')==control
print(json.dumps(control,indent=1,sort_keys=True))
