"""Measure runtime entry to changed code on public, unmodified candidate calls."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'v13-build'
V11=HERE.parent/'v11-build'
routines=runpy.run_path(str(V11/'call_check.py'))['routines']


def paired(m):
    for engine,item in ((m.Cairn,m.Item),(m.KmAsk,m.KM_Item)):
        obj=engine(dict(environment=dict(binding={},policy_view=dict(query='Buy two bowls.',tools=[],max_steps=40))))
        obj.items=[item('bowl','bowl',2,[])]
        obj.roles.update(search='browse',open='read')
        obj.schemas['browse']=dict(properties=dict(query=dict(type='string'),limit=dict(type='integer')))
        obj.id_key,obj.price_key,obj.stock_key='sku','price','stock'
        obj.category_key=lambda:'category'
        data=dict(results=[dict(sku='M428',title='Bowl',category='bowls',price=3,stock=4)])
        yield obj.unspelled('browse',data)
        obj.absorb(data)
        yield obj.rows.copy()
        yield obj.part_shelves()
        yield obj.cap_keys('browse')
        yield obj.search_template()
        yield obj.described(1,'color')
        yield obj.take_heard({},[])
        yield obj.value_words(1)


def main(parent,src):
    pin=sha256(src.read_bytes()).hexdigest()
    assert sha256(parent.read_bytes()).hexdigest()==runpy.run_path(str(HERE/'build.py'))['PARENT']
    before=routines(parent.read_bytes())
    changed={k for k,v in routines(src.read_bytes()).items() if before.get(k)!=v}
    mon=sys.monitoring
    seen={}
    def watch(code,offset):
        name=code.co_qualname
        if code.co_filename==str(src) and name in changed:
            seen.setdefault(name,dict(line=code.co_firstlineno,first=label))
        return mon.DISABLE
    mon.use_tool_id(4,'local entries')
    mon.register_callback(4,mon.events.PY_START,watch)
    mon.set_events(4,mon.events.PY_START)
    try:
        for label,script in [('cold',HERE/'cold.py'),('amount',HERE/'amount-tests/check.py'),
                             ('stock',HERE/'duty-tests/check.py'),('options',OLD/'endings/check.py'),
                             ('basket',HERE/'basket-tests/check.py')]:
            for key in ('src.agent.proxy_client','src.agent','src'):
                sys.modules.pop(key,None)
            actual=runpy.run_path(str(script))['run'](src,pin)
            if label=='stock':
                assert not actual['panels']['all']['failures']
            if label in ('cold','amount','basket'):
                expected=json.loads((src.parent/(label+'.json')).read_bytes())
                assert all(expected[k]==json.loads(json.dumps(v)) for k,v in actual.items() if k!='rows'),label
        label='client operations'
        checks=runpy.run_path(str(V11/'shared_checks.py'))
        m=checks['load'](src)[0]
        assert len(list(checks['operations'](m)))==94
        assert list(paired(m))==list(paired(checks['load'](parent)[0]))
        runpy.run_path(str(HERE/'verify.py'))['clients']([parent,src])
        label='interview'
        runpy.run_path(str(V11/'call_check.py'))['direct'](m)
    finally:
        mon.set_events(4,0)
        mon.free_tool_id(4)
    assert sha256(src.read_bytes()).hexdigest()==pin
    print(json.dumps(dict(sha256=pin,changed=len(changed),observed=len(seen),first_entries=seen,
                          missing=sorted(changed-seen.keys())),indent=2))


if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir=work
        main(*[Path(name).resolve() for name in sys.argv[1:]])
