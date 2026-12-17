"""Repeat the chosen fallback, factorial controls and rejected alternatives offline."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import execution as test
from scope import scoped
import direct
from v6_steps import ARM, PLAN, actual, exp, read, qualified

def compare(path):
    actual(path)
    rows={}
    planned=read(PLAN/'cross.json')['arms']
    exp.layout.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=exp.layout.TMP) as folder:
        for name in ('v5','F','s','Fs','Fm','FD','FR','FmD','FmR','FDR','FmDR','FmDRP','Fq','Fq2','Fu','Fw','x','Fx','unformatted','currency','unsafe'):
            if name=='v5':
                f=test.baseline
            elif name==ARM:
                f=path
            else:
                f=Path(folder)/(name+'.py')
                if name=='unsafe':
                    src=exp.terminal['variant'](exp.trial('F'),'skip_all')
                elif name in ('Fq','Fq2','Fu','x','Fx','unformatted'):
                    src=qualified(name)
                elif name=='Fw':
                    src=direct.restrict(direct.auth.quoted(direct.tidy(exp.trial('Fs'))))
                elif name=='FmDRP':
                    src=scoped()
                else:
                    src=exp.trial(name)
                f.write_text(src)
            sha=sha256(f.read_bytes()).hexdigest()
            if name in planned:
                assert sha==planned[name]['sha256']
            if name=='FmDRP':
                assert sha=='84a48bdd9413efaf57fd89484185eec8157d372cdec28b903cd75266ecbfc080'
            print(name,flush=True,file=sys.stderr)
            terminal=test.term['exercise'](f)
            if name=='unsafe':
                # This mutation can close on the first attempt, before the
                # re-entry fixture can insert a required intervening action.
                summary={k:test.term['summarize'](g,ref[k]) for k,g in terminal.items()}
                rows[name]=dict(bytes=f.stat().st_size,sha256=sha,terminal=summary,
                                scope='Terminal controls only. Early exit invalidates re-entry setup.')
                continue
            groups,notices,retry=test.joint(f)
            if name=='v5':
                ref,old,prior,exit_ref=terminal,groups,notices,retry
            summaries={k:test.term['summarize'](g,ref[k]) for k,g in terminal.items()}
            verdicts={k:test.cross.summary(g,old[k]) for k,g in groups.items()}
            calls=test.cross.notice['summary'](notices,prior)
            if name in planned:
                assert calls==planned[name]['notices']
                assert all(v['digest']==planned[name][k]['digest'] for k,v in verdicts.items())
            rows[name]=dict(bytes=f.stat().st_size,sha256=sha,terminal=summaries,groups=verdicts,
                            notice=calls,reentry=dict(passed=sum(r['ok'] for r in retry.values()),
                            losses=[k for k in retry if exit_ref[k]['ok'] and not retry[k]['ok']],
                            false_exit=sum(r['false_exit'] for r in retry.values())))
    for first,second in [('v5','F'),('s','Fs'),('x','Fx'),('unformatted','currency')]:
        for key in ('terminal','groups','notice','reentry'):
            assert rows[first][key]==rows[second][key],key
    assert len(rows['unsafe']['terminal']['branches']['losses'])==5
    assert len(rows['unsafe']['terminal']['branches']['unsafe'])==10
    actual(path)
    return rows

if __name__=='__main__':
    print(json.dumps(compare(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True))
