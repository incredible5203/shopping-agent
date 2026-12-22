"""Trace branch variables from observation to the final store response and check instrumentation transparency."""
from pathlib import Path
import runpy,sys,json,functools,re
J=Path(__file__).resolve().parent
C=runpy.run_path(str(J/'causes-Codex.py'))
P=runpy.run_path(str(J/'panels-Codex.py'))
E=P['E']
load=lambda key:P['raw'](J/(key+'-Codex.json.xz'))
def watch(pair):
    cls=pair[0].Loom
    reply=cls.note_reply
    events=C['watch'](pair)
    wrapper=cls.note_reply
    local='reply sent number text er adj tn ev raw who bd dp txt ask au content lim src msg req tp q sc pr got pf std ban w lit ok pc pay edit changed eligible waived marked m pe kn cap'.split()
    shared='msg_used step cart_at cart_seen_at process mandate approval_due reply_failed delivery_turn delivery_term pay_term copy_left grant_note swap_at waived_swap waived_grant cancelled_order cart_pause held_grant'.split()
    observed=[]
    def printable(value):
        if isinstance(value,re.Match):return [value.group(),value.groups()]
        return json.loads(json.dumps(value,default=str))
    def record(frame,event,arg):
        if frame.f_code is not reply.__code__:return
        if event=='call':observed.append(dict(line=frame.f_lineno,changes=[]))
        if event in ('line','return'):
            names=frame.f_locals
            state=vars(names['self'])
            row=observed[-1]
            record={k:printable(names[k])for k in local if k in names}
            record.update({'self.'+k:printable(state[k])for k in shared if k in state})
            old=row.get('final',{})
            delta={k:v for k,v in record.items()if k not in old or v!=old[k]}
            if delta:row['changes'].append([frame.f_lineno,delta])
            row['final']=record
        return record_frame
    record_frame=record
    @functools.wraps(reply)
    def trace(*a,**kw):
        previous=sys.gettrace()
        try:
            sys.settrace(record_frame)
            return wrapper(*a,**kw)
        finally:sys.settrace(previous)
    cls.note_reply=trace
    return events,observed
def main(q,out):
    shops=P['cases']()
    old=load('base-panels')['rows']
    trial=old|load('letter-panels')['rows']
    check=runpy.run_path(str(J/'challenge-Codex.py'))
    E['workshop'].__globals__['examples']=check['examples']
    shops['extra']=E['workshop']()
    challenge=load('challenge')
    for key,v in challenge['rows']['base'].items():
        alias='extra/'+key.split('/',1)[1]
        old[alias]=v
        trial[alias]=challenge['rows']['letter'].get(key,v)
    results={}
    for arm,expected in [('base',old),('selected',trial)]:
        path=q/f'arms/{arm}.py'
        pair=shops['ceramic'][0]['FIX']['load'](str(path))
        events,observed=watch(pair)
        for key,row in expected.items():
            n,k=key.split('/',1)
            if not k.endswith('single/full/direct') and not k.endswith('linked/sparse/finish'):continue
            api,inputs=shops[n]
            c=inputs[k]
            events.clear();observed.clear()
            visit=json.loads(P['pack'](api['visit'](pair,c)))
            assert row['visit']==visit,(key,arm)
            assert len(observed)==sum(e['method']=='note_reply'for e in events)
            results.setdefault(key,{})[arm]=dict(events=list(events),replies=list(observed),errors=row['errors'])
        print(arm,len(results),flush=True)
    total={arm:sum(len(v[arm]['replies'])for v in results.values())for arm in ('base','selected')}
    P['save'](out,'trace-pairs',results,dict(cases=len(results),turns=total))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
