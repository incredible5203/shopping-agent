"""Map changed functions to static and observed callers."""
import csv,io
from trial36 import get

def methods(graph,arm):
    changed=get(arm,'compare')['changed']
    paths=get(arm,'paths36')
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('method v35_span v35_callers v35_calls v35_reads v35_writes v35_mutations observed_parents entrypoint_traces downstream_traces visits'.split())
    for name in changed:
        prev=graph['functions'].get(name,{})
        seen={k:p['events'][name] for k,p in paths.items() if name in p['events']}
        assert seen
        table.writerow([name,'-'.join(map(str,prev.get('lines',[]))) or 'added',
            *[' '.join(prev.get(field,[])) for field in ('callers','calls','read','write','mutate')],
            ' '.join(sorted(set().union(*(row['callers'] for row in seen.values())))),
            *[' '.join(k for k in sorted(seen) if paths[k]['entry']==mode) for mode in ('agent_main','fixture')],
            sum(row['calls'] for row in seen.values())])
    return buf.getvalue()
