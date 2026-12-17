"""Generate disposable v6 notice and receipt variants. Never edits the agent."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
OLD=runpy.run_path(str(HERE.parents[1]/'v5-plan/notice.py'))['PATTERN']
# Require an explicit closing message and prospective decline or absence of an order.
NEW=(r"(please )?((tell|inform|message|notify) (me|the shopper)|let me know|send (me )?a message) "
     r"(before (you decline|declining)( (the|my|this) order)?|"
     r"(before|if) you (end|leave|finish) without (an order|a purchase|buying anything)|"
     r"(that )?(no order will be placed|you (won't|will not) place an order))[.!]?")
CANCEL="            self.cancel_at=getattr(self,'cancel_at',self.msg_used if self.gate_stage!='end' else -1)"
CLEAR=r"""            self.plain_stop=len(obs)==2 and re.fullmatch(r"yes[.!]?|(yes,? )?(please )?place (my|the|this) order[.!]?",reply)"""
RECEIPT="obs==dict(reply=words) and reply.strip(' .!') in ('ok','okay','thanks','thank you','got it','understood','received')"
EXACT="obs==dict(status='delivered') or obs in (dict(reply=words),dict(answer=words),dict(response=words)) and reply.strip(' .!') in ('ok','okay','thanks','thank you','got it','understood','received','acknowledged','i understand')"


def replace(src,old,new):
    assert src.count(old)==1,old
    return src.replace(old,new)


def notice(src,mode='bounded'):
    old=f're.fullmatch(r"{OLD}",p[\'step\'],re.I)'
    extra=f're.fullmatch(r"{NEW}",p[\'step\'],re.I)'
    if mode=='bounded':
        src=replace(src,CANCEL,CANCEL+'\n'+CLEAR)
        extra='self.plain_stop and not self.forbidden and '+extra
    elif mode=='broad':
        extra=r"re.search(r'\b(tell|inform|message|notify|declin\w*)\b',p['step'],re.I)"
    else:
        assert mode=='unguarded'
    return replace(src,old,'('+old+' or '+extra+')')


def receipt(src,mode='exact'):
    if mode=='loose':
        return replace(src,RECEIPT,"isinstance(obs,dict) and (obs.get('status')=='delivered' or "+RECEIPT.split(' and ',1)[1]+')')
    assert mode=='exact'
    return replace(src,RECEIPT,EXACT)


def change(src):
    return receipt(notice(src))
