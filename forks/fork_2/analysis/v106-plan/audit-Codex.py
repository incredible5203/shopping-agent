"""Audit per-visit effects and resource changes directly from the archived buyer and seller records."""
from pathlib import Path
from collections import Counter,defaultdict
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'contrast-Codex.py'))
read,D,sha,pack,G=[X[k]for k in ('read','D','sha','pack','G')]
def run():
    report={}
    for name in ('contrast','buyer','continuity'):
        d=D['unpack'](J/(name+'-Codex.json.xz'))
        if name=='buyer':
            inputs={'compound':d['cases']}
            before={'compound':d['rows']['base105']}
            after={'compound':d['rows']['inscribed']}
        else:
            inputs,before,after=d['inputs'],d['base'],d['changes']['inscribed']
        table=defaultdict(Counter)
        ledger=[]
        for n,g in inputs.items():
            for k,c in sorted(g.items()):
                b=before[n][k]
                r=after.get(n,{}).get(k,b)
                x,y=[G['errors'](c,z) for z in (b,r)]
                assert y<=x and r['contacts']==b['contacts']
                assert len(r['actions'])<=len(b['actions']) and r['effort']['requests']<=b['effort']['requests']
                w,p=G['timing'](c,b)
                u,v=G['timing'](c,r)
                assert u<=w and v<=p and not v,(name,k)
                if b['actions']!=r['actions']:
                    assert x and not r['result']['paid']and not c['expected']['paid'],(n,k)
                    if y:
                        assert r['result']['writes']==b['result']['writes'] and p and u,(n,k)
                    else:
                        assert not r['result']['writes']and not c['expected']['writes']
                        assert all(a['role']not in ('cart','buy')for a in r['actions'])
                if c['expected']['paid']:assert b['actions']==r['actions']and b['result']==r['result'],k
                change=Counter(total=1,control=not x,trial=not y,gain=bool(x and not y),lost=bool(y and not x),
                    correct_buys=int(not y and bool(r['result']['paid'])),changed=int(r!=b),
                    writes=len(b['result']['writes'])-len(r['result']['writes']),
                    steps=len(r['actions'])-len(b['actions']),attempts=len(r['attempts'])-len(b['attempts']))
                tags=['all','panel/'+n,'script/'+c['script'],'lines/'+str(len(c['target'])),
                    'units/'+str(sum(c['target'].values())),'answers/'+str(len(c['answers']))]
                tags += [field+'/'+str(c[field]) for field in ('shape','route','ending','mode','policy','kind','interface')if field in c]
                for tag in tags:table[tag].update(change)
                if r!=b:ledger.append([name,n,k,int(bool(x)),int(bool(y)),change['attempts'],change['steps'],change['writes']])
        assert table['all']['gain']==dict(contrast=144,buyer=0,continuity=96)[name]
        report[name]=dict(table=table,changed=ledger)
    return report
def render(data):
    lines=['# Individual effects and coverage','',
        'Each section is a separate comparison. Rows with the same axis partition the section. The gain column counts newly correct visits. Removed writes are dispatched edits. Deltas are trial minus control. Correct buys count complete correct purchases. The [ledger](effects-Codex.tsv) includes every changed observation, including state-only changes.','','']
    for name,group in data.items():
        lines.extend(['## '+name.title(),'','| Slice | Visits | v105 | Trial | Gained | Lost | Correct buys | Changed | Removed writes | Δ steps | Δ proposals |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for tag,r in sorted(group['table'].items()):
            lines.append('| '+' | '.join([tag]+[str(int(r[v]))for v in ('total','control','trial','gain','lost','correct_buys','changed','writes','steps','attempts')])+' |')
        lines.append('')
    return '\n'.join(lines)
if __name__=='__main__':
    data=run()
    table=['comparison\tpanel\tvisit\tprevious_failure\tcurrent_failure\tproposal_delta\tstep_delta\tremoved_writes']
    for n,r in data.items():
        table.extend('\t'.join(map(str,row))for row in r['changed'])
        print(n,r['table']['all'])
    for f,s in [('coverage-Codex.md',render(data)),('effects-Codex.tsv','\n'.join(table)+'\n')]:
        if '--capture'in sys.argv:(J/f).write_text(s)
        assert s==(J/f).read_text()
