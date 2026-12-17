"""Non-selected diagnostic branch. Keep extra sales permissions separate from an order decision."""
from hashlib import sha256
from pathlib import Path
import sys


def patch(source, options=True, pending=False, repriced=True):
    start = '        role = self.ending(name,args)\n        original = role and _dump(args)'
    assert source.count(start)==1
    if options:
        source = source.replace(start,r"""        role = self.ending(name,args)
        if role=='refuse':
            def decline_options(data,schema):
                result = dict(data)
                for k,v in data.items():
                    field = (schema.get('properties') or {}).get(k) or {}
                    if isinstance(v,dict):
                        result[k] = decline_options(v,field)
                    elif v is True and field.get('type')=='boolean':
                        doc = _words(field.get('description') or '')
                        if re.fullmatch(r'(?:subscribe to (?:promotional|marketing) (?:mail|emails?)|accept (?:the )?gift wrapping(?: option)?)',doc):
                            consent = r'(?i)\b(?:please )?(?:subscribe me to (?:promotional|marketing) (?:mail|emails?)|opt me in to (?:promotional|marketing) (?:mail|emails?))\b'
                            if 'gift wrapping' in doc or not re.search(consent,self.request) or re.search(r"(?i)\b(?:not|never|unless|if|don.t)\b",self.request):
                                result[k] = False
                return result
            args = decline_options(args,self.schemas.get(name,{}))
            if self.ending(name,args)!=role:
                return
        original = role and _dump(args)""")
    start = "        if refuse and REVIEW_BUY and go and (not self.finished):"
    assert source.count(start)==1
    trial = r"""        if holding and self.approval_due() and not self.veto() and not self.gate_due('end') and self.msg_used>=self.msg_limit and self.__dict__.get('turn') and not self.__dict__.get('approved_sig'):
            answer = self.turn[2]
            restricted = re.search(r'(?i)\b(?:if|provided|unless|below|at most|only|as long as)\b',answer)
            moved = self.receipt() and self.receipt()['at']>self.turn[0]
            if (restricted or moved) and not re.search(r'(?i)\b(?:otherwise|if not|if i refuse)[^.?!]*\b(?:decline|end|cancel)\b',self.request):
                return 'The current purchase has no matching approval.'
"""
    if pending:
        trial = trial.replace("if holding and","if not self.incidents and holding and")
    if not repriced:
        trial = trial.replace("            moved = self.receipt() and self.receipt()['at']>self.turn[0]\n","").replace("if (restricted or moved) and not re.search","if restricted and not re.search")
    return source.replace(start,trial+start)


if __name__=='__main__':
    source,dest = map(Path,sys.argv[1:])
    assert __debug__ and sha256(source.read_bytes()).hexdigest()=='1156203b55087ef6495995e627eb9286bef8bfe87a25eb7ad37a5c2cbf00052a'
    data = patch(source.read_text()).encode()
    compile(data,'agent.py','exec')
    print(len(data),sha256(data).hexdigest())
    assert len(data)<900000 and not dest.resolve().is_relative_to(Path(__file__).resolve().parents[2])
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb') as f:
        f.write(data)
