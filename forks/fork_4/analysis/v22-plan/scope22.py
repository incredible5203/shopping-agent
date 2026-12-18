"""Replay the v20 task matrix plus a separate extended catalog, then bound the clock."""
from collections import Counter
import json
from pathlib import Path
import sys
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy22 import v,ARM


def scope():
    path=v.HERE.parent/'v14-plan/scope14.py'
    source=path.read_text()
    source=v.swap(source,'from anatomy14 import ARM,v','from anatomy22 import ARM,v')
    source=v.swap(source,"'DKA','TVR','HL'","'OT','PR'")
    source=v.swap(source,'for tools in (4,5):','for tools in (4,5,8):')
    line="            table.append(d.f.Shop.evaluate.__globals__['check'].tool('list_departments'))"
    source=v.swap(source,line,line+"""
        if tools==8:
            for role in ('list_departments','list_brands','list_colours','list_materials'):
                table.append(d.f.Shop.evaluate.__globals__['check'].tool(role))
        assert len(table)==tools""")
    api=dict(__file__=str(path),__name__='v22_scope')
    exec(compile(source,'scope22_matrix.py','exec'),api)
    matrix=api['run']()
    before=v.c.read(v.HERE.parent/'v21-plan/out/scope21.json')['matrix']['ERNSJWC']
    assert before['sha256']==v.c.read(v.HERE.parent/'v21-plan/out/verified.json')['identity']['sha256']
    for key,group in before['groups'].items():
        prior={k:n for k,n in group.items() if k not in ('protected_changes','extra_requests','changes','new_payments','newly_open')}
        assert all(matrix['base']['groups'][key][k]==n for k,n in prior.items())
    clocks={}
    for arm in ('base',ARM):
        a=api['d'].f.load(v.write(arm))
        stats=Counter()
        for limit in (1,3,4,8,32,128):
            for step in range(0,limit+5):
                for spent in (False,True):
                    q=SimpleNamespace(max_steps=limit,step=step,order_budget_spent=spent)
                    left=a.Runtime.left(q)
                    expected=0 if spent else limit-step
                    assert left==max(0,expected)
                    stats.update(n=1,negative=left<0,positive=left>0,spent=spent,admission_changes=(left<1)!=(expected<1))
        clocks[arm]=stats
    return dict(matrix=matrix,clocks=clocks)


if __name__=='__main__':
    print(json.dumps(scope(),sort_keys=True,indent=2))
