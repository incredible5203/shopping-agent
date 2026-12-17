"""Record actual execution of routines changed since v10, on public local fixtures only."""
import ast
import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def routines(source):
    result = {}
    for node in ast.parse(source).body:
        if isinstance(node,ast.FunctionDef):
            result[node.name]=ast.dump(node)
        if isinstance(node,ast.ClassDef):
            for f in node.body:
                if isinstance(f,ast.FunctionDef):
                    result[node.name+'.'+f.name]=ast.dump(f)
    return result


def direct(m):
    for cls in (m.Cairn,m.KmAsk):
        buyer=m.Cairn(dict(environment=dict(binding={},policy_view=dict(query='Buy two bowls.',tools=[],max_steps=20))))
        o=buyer if cls is m.Cairn else buyer.km_engine()
        o.items=[m.Item('bowl','bowl',2,[])]
        o.schemas={'search':dict(properties=dict(cursor=dict(type='string')))}
        o.ask_json=lambda *a,**kw:dict(rows='items',price='price',count='total',next='more',next_arg='cursor')
        page=dict(items=[dict(price=10),dict(price=12)],total=4,more='two')
        assert o.paging('search',page)==(4,2,'cursor','two')
        o.ask_json=lambda *a,**kw:dict(budget=18)
        o.brief.update(budget_unit='USD')
        o.take_note(['New budget is USD 18.'])
        assert o.budget==18
        m._update_limits(o,'My new budget is USD 17.')
        step,words,spans=o.limit_turns[-1]
        assert step==o.step and words=='My new budget is USD 17.' and spans[-1][-1]==(17,False)
        if cls is m.Cairn:
            o.drop_condition_musts()
            assert isinstance(o.review_mark(),str)
            assert m._change_units(o,[])==[]
            assert o.review_buy()==(False,'')
        else:
            ask='contact_shopper'
            o.roles['ask']=ask
            o.schemas[ask]=dict(type='object',properties=dict(message=dict(type='string')),required=['message'])
            o.msg_limit=2
            m._km_env.reply='My new budget is USD 16.'
            question='What is your revised spending limit?'
            assert o.send([(1,'',question)])==[(1,question,m._km_env.reply)]
            assert buyer.budget==o.budget==16 and o.limit_turns[-1][1]==m._km_env.reply
            assert [v['name'] for v in m._km_env.events]==[ask]


def main(parent,src):
    pin = sha256(src.read_bytes()).hexdigest()
    assert sha256(parent.read_bytes()).hexdigest()==runpy.run_path(str(HERE/'build.py'))['PARENT']
    before=routines(runpy.run_path(str(HERE/'space.py'))['patch'](parent.read_text()))
    after=routines(src.read_text())
    changed={k for k in after if before.get(k)!=after[k]}
    monitor=sys.monitoring
    def observe(code,offset):
        if code.co_filename==str(src) and code.co_qualname in changed:
            hits.setdefault(code.co_qualname,dict(fixture=label,first_line=code.co_firstlineno))
        return monitor.DISABLE
    hits={}
    same=[]
    monitor.use_tool_id(4,'local function entries')
    monitor.register_callback(4,monitor.events.PY_START,observe)
    monitor.set_events(4,monitor.events.PY_START)
    try:
        label='shared_checks'
        checks=runpy.run_path(str(HERE/'shared_checks.py'))
        m=checks['load'](src)[0]
        assert len(list(checks['operations'](m)))==94
        label='controller examples'
        direct(m)
        with tempfile.TemporaryDirectory() as work:
            for label in ('limits','repairs','intent','bills'):
                for name in ('src','src.agent','src.agent.proxy_client'):
                    sys.modules.pop(name,None)
                tempfile.tempdir=work
                script=HERE/({'repairs':'recovery','bills':'bill'}.get(label,label)+'_checks.py')
                out=Path(work)/(label+'.json')
                sys.argv=[str(script),str(src)]+([] if label=='bills' else [pin])+[str(out)]
                with contextlib.redirect_stdout(io.StringIO()):
                    try:
                        runpy.run_path(str(script),run_name='__main__')
                    except SystemExit as exc:
                        assert exc.code in (0,None)
                reference=src.parent/'public'/out.name
                assert json.loads(out.read_bytes())==json.loads(reference.read_bytes()),label
                same.append(label)
    finally:
        monitor.set_events(4,0)
        monitor.free_tool_id(4)
    assert sha256(src.read_bytes()).hexdigest()==pin
    print(json.dumps(dict(sha256=pin,changed=len(changed),observed=len(hits),first_entries=hits,
                          identical_reports=same,missing=sorted(changed-hits.keys())),indent=2))


if __name__=='__main__':
    assert __debug__
    main(*[Path(name).resolve() for name in sys.argv[1:]])
