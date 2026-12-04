"""R7: X1 proposals that use JSON null for an optional key (a common JSON-mode habit). v1 vs v2, suite world (generic)."""
from common7 import X1, old_path
from x1world import SuiteWorld, run, summary

TOP = ['updates', 'profile', 'members', 'dispositions']
GOALS = ['clauses', 'relations', 'fallbacks', 'choices', 'duties', 'logic']


def hook_for(where, key):
    def hook(world, snapshot, p):
        if where == 'top':
            p[key] = None
        elif 'goals' in p:
            p['goals'][key] = None
        return p
    return hook


for where, keys in (('top', TOP), ('goals', GOALS)):
    for key in keys:
        row = []
        for tag, path in (('v1', old_path('x1')), ('v2', X1)):
            w = SuiteWorld(generic=True, hooks=[hook_for(where, key)])
            M, d, t, e, c = run(w, path=path)
            s = summary(w, t, e, c)
            row.append('%s bought=%-7s steps=%-2d calls=%-2d %s' % (tag, s['bought'] or '-', s['steps'], s['model_calls'], (s['last_diags'][-1:] or [''])[0][:50]))
        print('%-5s %-13s %s | %s' % (where, key + '=null', row[0], row[1]))
