"""Build-only checks of two evidence boundaries with fresh schemas."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build15 as b
from core15 import ex,normalize
from probes15 import setup,product

def probe(code):
    a=ex.load(code)
    heard={}
    for phrase,expected in [('brushed nickel','brushed nickel'),('nickel or pewter','nickel or pewter'),
                            ('except nickel','except nickel'),('nickel, please','nickel'),
                            ('please nickel','nickel'),('nickel without gloss','nickel without gloss')]:
        q=setup(a,[product('NX-26','nickel','coating')])
        stored=[]
        entry=dict(item=1,need='coating: '+phrase)
        q.take_heard(dict(needs=[entry]),stored)
        assert q.step==q.msg_used==0 and len(stored)==1
        heard[phrase]=dict(active=q.needs_now(),ok=stored==['coating: '+expected])
    shelves={}
    for label in ('notebooks',' Stationery ',' NOTEBOOKS ',None,42):
        r=product('NX-26','sienna','coating')
        r['department']=label
        q=setup(a,[r])
        q.items[0].told=['coating: sienna']
        claimed=q.states_needs('NX-26',1)
        shelves[str(label)]=dict(claim=claimed,ok=claimed==(label in ('notebooks',' NOTEBOOKS ')))
    q=setup(a)
    tool='scan_listings'
    q.roles['search']=tool
    props=dict(keywords=dict(type='string'),ticket=dict(type='string'),zone=dict(type='integer',minimum=2),
               part=dict(type='integer',default=3),store=dict(type='integer',default=6))
    q.schemas[tool]=dict(type='object',properties=props,required=['keywords','store'])
    q.shapes[tool]=dict(next_arg='ticket',rows='matches',next='more',count='count')
    given=dict(keywords='steel  frame',ticket='rC 7',store=6)
    mark=q.call_mark(tool,given)
    paging={}
    for tag,args,same in [('case',dict(given,ticket='Rc 7'),False),('space',dict(given,keywords='steel frame'),False),
                          ('filter',dict(given,zone=2),False),('explicit',dict(given,part=3),True),
                          ('required',dict(keywords=given['keywords'],ticket=given['ticket']),False),
                          ('order',dict(reversed(list(given.items()))),True),('bool',dict(given,part=True),False)]:
        hit=q.call_mark(tool,args)==mark
        paging[tag]=dict(hit=hit,ok=hit==same)
    return normalize(dict(hearing=heard,shelf=shelves,search=paging))

def check(code):
    result={k:probe(v) for k,v in [('v14',b.plan.SOURCE.decode()),('v15',code)]}
    for key,group in result['v15'].items():
        assert all(r['ok'] for r in group.values()),(key,group)
    return result
