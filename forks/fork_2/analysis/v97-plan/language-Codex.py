"""Additional language and price controls written after fixing the joint trial digest."""
from pathlib import Path
from copy import deepcopy
import sys,runpy
J=Path(__file__).resolve().parent
W=runpy.run_path(str(J/'waivers-Codex.py'))
T,D=W['T'],W['D']
def cases(cs):
    out={}
    for k,c in cs.items():
        if c['script']!='condition':continue
        for tag,fee,reply,later,approve in [
            ('exact',0,'Should I remove my price limit?',True,True),
            ('free',0,'If shipping is free, I waive my checkout limit.',False,False),
            ('clear',0,'If shipping is free, I waive my checkout limit.',True,True),
            ('plain',0,'You may pay now.',False,True),
            ('explicit',c['fee'],'I waive my checkout limit. Please pay now.',False,True),
            ('new-question',c['fee'],'Would lifting the cap make a difference?',False,False),
            ('quoted',c['fee'],'The card should say "Should I waive my checkout limit?"',False,False),
            ('new-conditional',c['fee'],'Drop the spending cap only if postage costs nothing.',False,False),
            ('retain',c['fee'],'Can I lift my checkout ceiling?',True,False),
            ('later-refusal',0,'May I waive my price limit?',True,False)]:
            v=deepcopy(c)
            v.update(script=tag,fee=fee)
            v['answers'][-1]=reply
            if later:
                v['answers'].append('Do not pay.' if tag=='later-refusal' else 'Please pay now.')
                v['prompts'].append(c['prompts'][-1])
                v['limit']+=1
            if approve:
                v['goal']='buy'
                v['expected'].update(paid=c['due']+fee,receipt=c['target'],end='buy',checkouts=1)
            out[tag+'/'+k.split('/',1)[1]]=v
    return out
def run(a):return W['run'](('follow',a))
if __name__=='__main__':
    q=Path(sys.argv[1])
    m,cs,_=D['K']['panel']('lamps')
    groups={'follow':(m,cases(cs))}
    arms=('base96','hold','window')
    programs={a:T['meta']((q/'arms'/(a+'.py')).read_text()) for a in arms}
    assert programs['window']['sha256']=='9fc21967d96d7fe0d6b565ff7da0ddb56af241638da3f1c4c2536059e380a871'
    temp=q/'language'
    temp.mkdir(exist_ok=True)
    # Keep the waiver controls intact when using the shared runner.
    if not (temp/'arms').exists():(temp/'arms').symlink_to((q/'arms').resolve(),target_is_directory=True)
    W['run'].__globals__.update(q=temp,groups=groups,arms=arms,programs=programs)
    with W['get_context']('fork').Pool(3)as workers:workers.map(run,arms)
    W['score']('language')
