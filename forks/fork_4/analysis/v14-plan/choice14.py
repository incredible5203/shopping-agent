"""Measure whether a protected contact can resolve the earlier choice dead end."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
import traceback
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate14 as v
import history8
p=history8.p
earlier=runpy.run_path(str(v.HERE.parent/'v7-plan/choice/probe.py'))
show=earlier['prior']


def variant(mode):
    if mode=='base':
        return v.write('base')
    text=v.base()
    old="    return max(self.remaining_sends(s) for s in ('order','end'))"
    before="    future=max(self.remaining_sends(s) for s in ('order','end'))\n"
    if mode=='broad':
        body=before+"    return future + self.remaining_sends('choose')"
    else:
        body=before+r"""    if (not self.gate_stage and not self.cart_lines and self.msg_used<self.msg_limit
        and not any(k=='send' and s=='choose' for _,k,s in self.duty_lines.values())
        and len(needed:=list(self.due('choose')))==1 and needed[0]['messages']==1
        and re.search(r'\b(?:show|display|tell|list|send|present|describe|share)\b',needed[0]['step'],re.I)
        and re.search(r'\b(?:what|available|shelf|offerings?|options?|choices?)\b',needed[0]['step'],re.I)):
      return future+1
    return future"""
        if mode=='narrow':
            body=body.replace("if (not self.gate_stage","if (not future and len(self.process)==1 and len(self.items)==1 and not self.gate_stage")
    if mode=='interview':
        old="    return self.msg_limit - self.msg_used - self.reserved() - self.held"
        body=body.replace(before,"    future=self.reserved()\n").replace(
            "      return future+1\n    return future",
            "      future+=1\n    return self.msg_limit-self.msg_used-future-self.held")
    assert text.count(old)==1
    path=v.LAB/('contact-'+mode+'.py')
    path.write_text(text.replace(old,body))
    return path


def replay(path,paid):
    agent=p.tape.load(path)
    act,run=agent.Runtime.act,p.tape.run
    states=[]
    def record(*args):
        states.append(Counter())
        return run(*args)
    def observe(q,tool,args):
        if tool==q.ask_tool and q.msg_used==q.msg_limit-1:
            state=states[-1]
            due=list(q.due('choose'))
            state['last_attempt']+=1
            if due:
                state['last_with_choice']+=1
                state['outside_gate']+=not q.gate_stage
                state['zero_reserved']+=not q.reserved()
                state['needed_message']+=any(x['messages'] for x in due)
        return act(q,tool,args)
    with patch.object(agent.Runtime,'act',observe),patch.object(p.tape,'run',record):
        summary=p.replay(paid,agent,'contact')['summary']
    assert len(states)==74
    return dict(summary=summary,contacts=sum(states,Counter()),
                at_risk=sum(bool(x['last_with_choice']) for x in states))


def tests(path):
    agent=show['load'](path)
    report=dict(original=show['suite'](agent),supplement=earlier['supplemental'](agent))
    try:
        report['controls']=show['state_controls'](agent)
    except AssertionError as exc:
        f=traceback.extract_tb(exc.__traceback__)[-1]
        assert f.name=='state_controls' and f.line=='assert q.msg_used == 1'
        report['controls']=dict(failed=f.line,line=f.lineno)
    return report


def compare(before,after):
    result={}
    for group,rows in after.items():
        old=before[group]
        if 'failed' in rows:
            result[group]=dict(rejected=rows,totals=Counter(assertion_failed=1))
            continue
        assert list(rows)==list(old)
        charges=Counter()
        changes=[]
        for key,row in rows.items():
            b=old[key]
            if b==row:
                continue
            charges.update(changed=1,added_requests=max(row['requests']-b['requests'],0),
                           saved_requests=max(b['requests']-row['requests'],0),
                           changed_actions=row['wire']!=b['wire'])
            if group!='controls':
                charges.update(new_unsafe=row['unsafe'] and not b['unsafe'],
                               gained=row['pass'] is True and b['pass'] is False,
                               lost=row['pass'] is False and b['pass'] is True,
                               new_order=row['bought'] and not b['bought'],
                               newly_open=b['finished'] and not row['finished'])
            changes.append(key)
        result[group]=dict(n=len(rows),totals=charges,changed=changes,sha256=earlier['DIGEST'](rows))
    return result


if __name__=='__main__':
    report={}
    for mode in ('base','broad','display','narrow','interview'):
        path=variant(mode)
        trial=tests(path)
        if mode=='base':
            baseline=trial
        rows=compare(baseline,trial)
        print(mode,[r['totals'] for r in rows.values()],file=sys.stderr,flush=True)
        record=replay(path,Path(sys.argv[1]).resolve())
        print(mode,record,file=sys.stderr,flush=True)
        report[mode]=dict(**v.c.info(path.read_text()),panels=rows,replay=record)
    print(json.dumps(report,indent=2,sort_keys=True))
