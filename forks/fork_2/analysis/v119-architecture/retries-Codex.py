"""Permission exhaustion and repeated checkout proposals. A refusal must be valid and possible."""
from pathlib import Path
import runpy,sys,json,inspect
from collections import Counter
K=Path(__file__).resolve().parent
A=runpy.run_path(str(K/'episodes-Codex.py'))
E=A['E']
def main(q,out):
    runner=inspect.getsource(A['run'])
    a='        def note_reply(s,*a,**kw):'
    assert runner.count(a)==1
    change="""        def answer_turn(s,content,calls):
            super().answer_turn(content,calls)
            if s.finished or s.broke or not s.left()or len(calls)!=1 or calls[0]['function']['name']!=s.role('buy'):return
            if not s.is_refuse(s.role('refuse'),s.brief.get(mod.NO_ARGS)or{}):return
            if arm=='blind' and s.msg_used==s.msg_limit:
                s.decline_now(s.role('refuse'))
            if (arm=='bounded'and s.held_call==mod.NO_CONSENT==getattr(s,'checkout_blocked',None)
                and s.msg_used==s.msg_limit and len(s.process)==len(s.order_approval_steps())==1
                and not (s.pending_write or s.env.kept or s.checkout_pending or s.checkout_quote_pending or s.process[0].get('conditional'))):
                s.decline_now(s.role('refuse'))
"""
    env=dict(A)
    exec(runner.replace(a,change+a),env)
    results={};stats={}
    for title in ['episodes','challenge']:
        d=E['raw'](out/(title+'-Codex.json.xz'))
        b=d['rows']['compiled_local_explicit_pause']
        for arm in ['blind','bounded']:
            pair=A['api']['FIX']['load'](str(q/'arms/selected.py'))
            total=Counter()
            for k,c in d['inputs'].items():
                a=b[k]
                t=json.loads(E['pack'](env['run'](pair,c,arm)))
                total.update(n=1,correct=int(not t['errors']),lost=int(not a['errors']and bool(t['errors'])),
                             new=int(bool(set(t['errors'])-set(a['errors']))),steps=len(t['actions']),contacts=len(t['messages']),
                             earlier=len(a['prompts']),trial=len(t['prompts']),seller=int(a['actions']!=t['actions']),
                             fewer=int(len(t['prompts'])<len(a['prompts'])),more=int(len(t['prompts'])>len(a['prompts'])))
                if a!=t:results.setdefault(title+'/'+arm,{})[k]=t
            print(title,arm,total,flush=True)
            stats[title+'/'+arm]=total
    E['save'](out,'retries',results,dict(by=stats))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
