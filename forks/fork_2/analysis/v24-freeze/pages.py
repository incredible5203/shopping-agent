"""Compare the pinned development control and one or more v24 candidates on 21 page cases."""
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import json
import runpy
import sys

fork = Path('forks/fork_2')
lib = runpy.run_path(str(fork/'analysis/v21-instruments/fixture_store.py'))
base = Path(sys.argv.pop(1))
assert sha256(base.read_bytes()).hexdigest() == 'cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926'


def probe(source):
    m, _ = lib['load'](str(source.resolve()))
    rows = {}
    def instance(schema):
        ep = object.__new__(m.Loom)
        ep.scope = []
        ep.schemas = {'find': schema}
        ep.read_cache = {'old': (2, 1, 'saved')}
        ep.paged_obs = []
        ep.version = 3
        ep.env = SimpleNamespace(step=5,finished=False)
        ep.pages_read = 0
        ep.rows = {'before': {}}
        ep.shapes = {'find': dict(rows='rows', count='total', next='next', next_arg='page')}
        ep.events = []
        def show(seen):
            assert ep.paged_obs[-1] is seen
            ep.events.append(('show', seen, len(ep.paged_obs), len(ep.read_cache)))
            return m._dump(seen)
        def act(name, args):
            ep.env.step += 1
            ep.events.append(('act',name,args))
            return {'observation': obs(args['page'])}
        def observe(name, seen):
            ep.events.append(('observe',name,seen))
            ep.rows[str(ep.step)] = seen
        def extend(name, call, seen, where, wanting, had):
            ep.events.append(('extend', name, call, seen, where, wanting, sorted(had)))
            return [({'page': 3}, obs(3))]
        ep.act, ep.observe, ep.show = act, observe, show
        ep.query_words = lambda *a: 2
        ep.deep_on = extend
        return ep
    def obs(i):
        return dict(total=3, rows=[dict(title='café '+str(i))], next=i+1 if i < 3 else None)
    def save(key, ep, answer):
        rows[key] = dict(answer=answer, events=ep.events, pages=ep.paged_obs,
                         reads=ep.pages_read, cache=ep.read_cache, steps=ep.step)
        assert ep.read_cache['old'] == (2, 1, 'saved')

    valid = dict(type='object',properties={'page': dict(type='integer', maximum=3)})
    for name in ('tell_deep_pages', 'tell_narrow_pages', 'tell_changed_pages'):
        for label, got in [('empty', []), ('normal', [({'page': i}, obs(i)) for i in (2,3)]),
                           ('absent', [({}, {})]), ('reused', [({'page':2},obs(i)) for i in (1,2)])]:
            ep = instance(valid)
            result = getattr(ep,name)(iter(got), 'find', iter([2,4]))
            assert len(got) == len(ep.paged_obs) == len(ep.events)
            assert len(ep.read_cache) == 1 + len({m._dump(call) for call,_ in got})
            save(name+'-'+label, ep, result)
    for count,pick,want in [(0,'any',0), (1,'any',1), (1,'cheapest',2), (3,'cheapest',2)]:
        ep = instance(valid)
        result = ep.read_next_pages(count,'page',{},2,'find',pick)
        assert len(result[0]) == len(ep.paged_obs) == want
        assert ep.pages_read == min(count,2)
        assert len(ep.read_cache) == 1 + want
        save(str(count)+'-'+pick, ep, result)
    for index,schema in enumerate([valid, {}, None, {'properties': None}, {'properties':{'page':{'maximum':True}}}]):
        ep = instance(schema)
        shape = ep.shape_named(obs(1), 'rows', 'find', ep.shapes['find'])
        top = ep.page_top('find', 'page')
        assert top == (3 if index == 0 else None)
        assert shape['next_arg'] == ('page' if index in (0,4) else None)
        save('schema-'+str(index),ep,(shape,top))
    return rows


def digest(rows):
    return sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()


reference = probe(base)
assert len(sys.argv)>1
for path in [base,*map(Path,sys.argv[1:])]:
    current = probe(path)
    assert current == reference, [k for k in current if current[k] != reference[k]]
    print(json.dumps(dict(source=sha256(path.read_bytes()).hexdigest(),cases=len(current),digest=digest(current))))
