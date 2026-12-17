"""Compare the plain messaging protocol with legacy handling for custom contracts."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from v6_steps import exp

TRIAL=exp.notice['draft']
PLAIN="""                    tool=self.ask_tool
                    plain=not re.search('recei|deliver|acknowledg|status|reply|response|dispatch|inbox|relay|automat',self.request,re.I) and [f.get('description') or tool for t in self.tools if (f:=t['function'])['name']==tool and not set(f)-{'name','description','parameters'}]==[tool] and 'description' not in _dump(self.schemas.get(tool))
"""


def scoped(key='FmDR'):
    src=exp.trial(key)
    assert 'm' in key or 'D' in key or 'R' in key
    line="                    p=steps[0]\n"
    src=exp.once(src,line,line+PLAIN)
    if 'm' in key:
        src=exp.once(src,'                        self.end_proof=', '                        if plain:self.end_proof=')
    if 'D' in key:
        src=exp.once(src,' or self.plain_stop and',' or plain and self.plain_stop and')
    if 'R' in key:
        src=exp.once(src,TRIAL['EXACT'],TRIAL['RECEIPT']+'\n        self.ack='+TRIAL['EXACT'])
        src=exp.once(src,' and self.received:', ' and (self.received or plain and self.ack):')
    return src


if __name__=='__main__':
    from hashlib import sha256
    for arm in sys.argv[2:]:
        data=scoped(arm).encode()
        print(arm,len(data),sha256(data).hexdigest())
        compile(data,'agent.py','exec')
        (Path(sys.argv[1])/(arm+'P.py')).write_bytes(data)
