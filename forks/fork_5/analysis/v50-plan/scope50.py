"""Holder, carrier, prior state, domain and label controls for one answer only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shop50 import *
def controls():
    phrases=patterns('fabric','wool','silk')+[
        'Not silk. My fabric must be wool if available.', 'Not silk. My fabric must be wool or cotton.',
        'Not silk. My fabric must be wool. Ask before paying.', 'Not silk. My fabric must be wool for the hat.',
        'Not silk. My fabric must be wool?', 'Not silk. My color must be wool.', 'Not silk. Your fabric must be wool.',
        'Not silk. My fabric must be silk.', 'Not linen. My fabric must be wool.', 'Not silk. My fabric must be WOOL.',
        'Not silk. My fabric must be silver.', 'He said “Not silk. My fabric must be wool.”',
        'Not silk. My fabric must not be wool.', 'Not silk. My fabric must be wool. Cancel my order.',
        'Not silk. My fabric must be wool. I take that back.', 'Not silk. My fabric must be wool unless it costs more.',
        'silk? Actually, use wool instead of cotton.', 'Actually, use wool instead if available.',
        'I need wool for the fabric. No rush. No more questions.', 'Not silk. My fabric must be wool and linen.']
    for k,t in enumerate(phrases):
        for carrier,mode in itertools.product(('value','answer','reply','raw','error','mixed','missing','pending','list','nested'),
                ('blank','fact','free','drop','other','budget','crowded','contradiction')):
            yield k,t,'fabric',carrier,mode,'ordinary','regular','retry'
    for k,mode,phase,state,view in itertools.product((0,1,3,4),('blank','fact'),('retry','initial'),
            ('ordinary','one contact','more contacts','must','receipt','grant','already known','two owners','free','dropped',
             'cancelled','process','silent','field','paused','ban','pending','other delivery','apart','second duty','retraction','quoted','repeat'),
            ('regular','missing','one','twins','many')):
        yield k,phrases[k],'fabric','value',mode,state,view,phase
    for field,k,mode in itertools.product(('price','order','delivery','card','approval','quantity','seller','shipping','status','color'),
                                         (0,1,2),('blank','fact')):
        yield k,patterns(field,'wool','silk')[k],field,'value',mode,'ordinary','regular','retry'
def extra(m):
    d=answers.d
    data=[]
    for k,text,f,carrier,mode,state,view,phase in controls():
        values={'regular':['silk','wool'],'missing':['silk','linen'],'one':['wool'],'twins':['silk','wool','Wool'],'many':['silk','wool','linen']}[view]
        try:
            r=d.exchange(m,[f,'tone'],f,text,d.entries(f,values),phase=phase,envelope=carrier,mode=mode,state=state,name='scarf')
        except AssertionError as err:
            # A second contact cannot be delivered under a one-contact limit.
            assert phase=='retry' and state=='one contact'
            frame=err.__traceback__.tb_next
            assert frame.tb_frame.f_code==d.exchange.__code__ and frame.tb_lineno==68
            assert frame.tb_frame.f_locals['o'].msg_used==1 and not frame.tb_frame.f_locals['batch']
            r=dict(active=[],blocked=True)
        else:
            assert not (phase=='retry' and state=='one contact')
        data.append(dict(form=k,text=text,field=f,delivery=carrier,reading=mode,state=state,view=view,phase=phase,**r))
    return data
def run(a):
    m=rel.ex.load(trial(a))
    raw=extra(m)
    print(a,len(raw),Counter(x['state'] for x in raw if x['active']==['fabric: wool']),flush=True)
    return raw
if __name__=='__main__':
    with patch.object(auth,'trial',trial),patch.object(answers,'trial',trial):
        write('duties.json.xz',auth.verify(FINAL))
        write('answers.json.xz',answers.extract(FINAL))
    with ProcessPoolExecutor(3) as pool:
        arms=('B',FINAL,'EFUT')
        write('scope.json.xz',dict(zip(arms,pool.map(run,arms))))
