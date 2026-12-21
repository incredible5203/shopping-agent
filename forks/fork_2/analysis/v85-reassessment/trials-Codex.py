"""Generate scratch programs only. Keep adverse controls outside the build."""
from pathlib import Path
import ast, json, runpy, sys

J = Path(__file__).parent
T = runpy.run_path(str(J.parent/'v85-plan/trials-Codex.py'))
D, W, B = [runpy.run_path(str(J/(f+'-trial-Codex.py'))) for f in ('directions','withdrawals','baskets')]
programs = ('plain','drop','verbs','both','price','pricedrop','priceverbs','joint')
pin = '4ebe21ec89243a0f49e69847b5550155b52b939b8c990e3ed0d743d5d6758b8a'
assert __debug__ and T['H'](T['build']('priced')) == pin

def share(s):
    # Re-evaluate the exact expression at each original use, including after act().
    expr = next(t.strip()[6:].split("+')")[0] for t in s.splitlines() if
                t.strip().startswith("return'\\n[Aura] The requirements changed at the checkout: Aura put '"))
    words = "self.brief.get('search_words')if isinstance(self.brief.get('search_words'),dict)else{}"
    anchor = 'def _free_texts('
    assert s.count(anchor) == 1
    helpers = ''
    for key, args, body, n in [('_swap_text','ident,line,done',expr,2),('_search_map','self',words,3)]:
        call = key+'('+args+')'
        assert key not in s and s.count(body) == n
        helpers += 'def '+call+':return '+body+'\n'
        s = s.replace('return'+body,'return '+call) if n==2 else s.replace(body,call)
        assert s.count(call) == n
    return s.replace(anchor, helpers+anchor)

def proof(s):
    source = share(s)
    tree = ast.parse(source)
    class Expand(ast.NodeTransformer):
        def visit_Call(self, n):
            if isinstance(n.func,ast.Name) and n.func.id in funcs:
                f = funcs[n.func.id]
                assert [v.id for v in n.args] == [v.arg for v in f.args.args] and not n.keywords
                assert len(f.body)==1 and isinstance(f.body[0],ast.Return)
                return f.body[0].value
            return self.generic_visit(n)
    funcs = {f.name:f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in ('_swap_text','_search_map')}
    assert len(funcs)==2
    for f in funcs.values():tree.body.remove(f)
    assert ast.dump(Expand().visit(tree))==ast.dump(ast.parse(s))
    return len(s.encode())-len(source.encode())

def build(a):
    if a in ('advice','veto'):return B['patch' if a=='advice' else a](T['base'])
    if a=='flush':
        return build('drop').replace('            while need in item.dropped:', '            self.heard.clear()\n            while need in item.dropped:')
    if a=='unguarded':
        return ''.join(t for t in build('verbs').splitlines(True) if 'for x in field[\'enum\']):return props' not in t)
    if a not in programs:return T['build'](a)
    idx = programs.index(a)
    s = share(D['factor'](T['build']('priced' if idx&4 else 'reuse')))
    if idx&1:s=W['patch'](s)
    if idx&2:s=D['behavior'](s)
    return s

def prepare(q):
    p=q/'sources.json'
    data=json.loads(p.read_bytes())
    print('Saved', T['proof']('reuse'), proof(T['base']))
    for a in (*programs,'advice','veto','flush','unguarded'):
        raw=build(a)
        compile(raw,a,'exec')
        n=len(raw.encode())
        print(a,n,899999-n,T['H'](raw),flush=True)
        if a in programs:
            assert n<900000
            data['trials'][a]=dict(bytes=n,sha256=T['H'](raw),room=899999-n)
        (q/'arms'/f'{a}.py').write_text(raw)
    p.write_text(json.dumps(data,sort_keys=True))

if __name__=='__main__':prepare(Path(sys.argv[1]))
