"""Branch before the last contact or at decline, without reusing a buyer reply."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import dispatch27 as d
from split27 import v,SELECT,ARM

def run():
    data=v.c.read(v.HERE/'out/paid27.json')['tasks']
    records={}
    for code in ('base',SELECT,ARM):
        agent=d.h.load(v.write(code))
        rows={}
        for c,r,a,g in d.h.panel():
            t=data[c['task']]
            if t['group']!='decline_fit_approval_missing':continue
            last=t['asks'][-1]['i']
            row=dict(change=t['change'],slots=3-len(t['asks']),last=t['contacts'][-1],
                     last_at=last,last_edit=t['edits'][-1]['i'],steps=len(a))
            for where,cut in [('exit',len(a)),('last_contact',last)]:
                # The last action passed to the gate driver is a boundary only.
                # Require a full locally verified cart before proposing any message.
                state=d.drive(agent,c,a[:cut-1],tail='stop')
                assert state['matched']
                row[where]=dict(ready=state['ok'],due=state['due'],used=state['messages'])
                if state['ok'] and state['due'] and state['messages']<3:
                    branch=d.drive(agent,c,a[:cut],tail='gate',proposal='May I place this order?')
                    row[where]['branch']=branch
                    assert branch['messages']<=3 and branch['steps']<=55
            rows[c['task']]=row
        records[code]=dict(sha256=agent.source_digest,rows=rows)
    assert len(rows)==11 and all(r['rows']==rows for r in records.values())
    return dict(pins={k:r['sha256'] for k,r in records.items()},rows=rows)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
