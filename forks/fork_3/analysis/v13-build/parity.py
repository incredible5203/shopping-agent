"""Compare the active constants, initialization and normalized lookups on three build stages."""
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
load = runpy.run_path(str(HERE.parent/'v11-build/shared_checks.py'))['load']


def exercises(m):
    def new(cls):
        return cls(dict(environment=dict(binding={},policy_view=dict(query='Buy two bowls.',tools=[],max_steps=40))))
    for cls in (m.Cairn,m.KmAsk):
        first,second=new(cls),new(cls)
        fields=vars(first).copy()
        assert set(fields)==set(vars(second))
        for key,val in fields.items():
            if isinstance(val,(dict,list,set)):
                assert val is not getattr(second,key), (cls.__name__,key)
        if 'override_held' in fields:
            assert fields.pop('override_held')==set()
        for key in ('started','sent_at','pace_lock','local','store_lock','model_lock'):
            if key in fields:
                fields[key]=type(fields[key]).__name__
        yield cls.__name__,fields
    c=new(m.Cairn)
    c.items=[m.Item('tumbler','drinkware',2,[])]
    def pool(labels):
        return {str(k):{'shelf':v} for k,v in enumerate(labels)}
    c.owns=lambda item,name:name!='other'
    lists=[[],['other'],['mug','Cups'],['Cups','mug','MUG'],['tumbler','mug','mug'],
           ['tumbler','Drinkware','mug','mug'],[' drinkware  ','Tumbler'],[None,'',False]]
    for key,full,rows in product([None,'shelf'],lists,lists):
        c.category_key=lambda:key
        c.full,c.rows=pool(full),pool(rows)
        yield 'home',c.home_label(1)
    k=new(m.KmAsk)
    table=[('tumbler','finish',1,['matte','glazed']),('cup','Size',2,['large','small']),
           ('bowl','colour',1,['blue','orange']),('cup','finish',1,['red','blue'])]
    for keys,labels,needs in product([[],table,table[::-1]],
            [[],['finish','size','colour'],['Size','colour','finish'],['finish','Finish'],['material']],
            [[],['finish: blue'],['color: red'],['texture: matte'],['other: blue'],['other: absent'],
             ['Finish: red','Size: small'],['Size: small','Finish: red'],['shade: orange','surface: glazed'],['n/a']]):
        k.key_table=lambda:keys
        yield 'answered',k.answered_label(labels,needs)


def run(paths):
    versions=[load(p) for p in paths]
    build=runpy.run_path(str(HERE/'build.py'))
    assert [pin for m,pin in versions[:2]]==[build['PARENT'],build['NEUTRAL']]
    old,clean,final=[m for m,pin in versions]
    constants={k:v for k,v in vars(old).items() if isinstance(v,str) and len(v)>96 and not k.startswith('__')}
    removed={k for k in constants if not hasattr(clean,k)}
    assert removed=={'OVERRIDE_MARK','OVERRIDE_FOR','OVERRIDE_TAKEN','CHECK_END_V14'}
    assert all(getattr(m,k)==v for k,v in constants.items() if k not in removed for m in (clean,final))
    outputs=[list(exercises(m)) for m,_ in versions]
    assert outputs[0]==outputs[1]==outputs[2]
    assert [sha256(p.read_bytes()).hexdigest() for p in paths]==[pin for _,pin in versions]
    return dict(pins=[pin for _,pin in versions],trials=Counter(k for k,_ in outputs[0]),
                identical=True,independent_mutable_fields=True,active_long_strings=len(constants)-len(removed),
                removed_inactive=sorted(removed))


if __name__=='__main__':
    assert __debug__
    print(json.dumps(run([Path(p).resolve() for p in sys.argv[1:]]),indent=2))
