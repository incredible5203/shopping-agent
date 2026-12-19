"""Preserve the negative comparison on annotation removal and the forced classifier seam."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial20 import *
import stress6

def report():
    try:endpoint('space','compare')
    except AssertionError as e:
        bad=e.args[0]
        assert isinstance(bad,dict) and bad
    else:raise AssertionError('Expected peer matches')
    funcs={key for r in bad.values() for key in r['functions']}
    names=release.audit.fingerprints(space()[0].encode())['functions']
    same={k:names[k] for k in sorted(funcs)}
    try:stress6.ownership(ex.load(variant('local')))
    except TypeError as e:
        reason=str(e)
        assert 'positional' in reason
    else:raise AssertionError('Expected arity mismatch')
    old,new=(stress6.ownership(ex.load(variant(k))) for k in ('v19','short-local-single'))
    assert old==new
    return dict(control=pin(),annotations=space()[1],matches=same,affected_peers=len(bad),
                count=len(same),legacy_callback=reason,unchanged_controls=len(old))
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    result=normalize(report())
    if '--record' in sys.argv:save('rejected.json',result)
    assert result==read('rejected.json')
    print(result['count'],result['affected_peers'])
