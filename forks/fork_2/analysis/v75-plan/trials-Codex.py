"""Generate disposable v75 experiments from the immutable v74 checkout implementation."""
from pathlib import Path
import sys,json,hashlib
F=Path('forks/fork_2')
pin='b7be3539e1f5576641a3d473a54a98e7fe2a4baf12db9278adafd86464d14aaa'
base=(F/'agent_v74.py').read_text()
H=lambda s:hashlib.sha256(s.encode()).hexdigest()
assert H(base)==pin
def one(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def build(arm):
    if arm=='t':
        return one(build('s'),"self.held_call==self.checkout_blocked=='the current checkout has no required shopper consent'","self.held_call=='the current checkout has no required shopper consent'==getattr(self,'checkout_blocked',None)")
    if arm=='v74':return base
    if arm=='v73':return (F/'agent_v73.py').read_text()
    assert arm and set(arm)<=set('iqsdag')
    s=base
    if 'i' in arm:
        tag='?total first)(?:[.!]|$)",self.request,re.I)'
        s=one(s,tag,'?total first|i (?:must|need to|have to) sign off on the (?:final |exact )?(?:bill|total)|hold off until i (?:have )?(?:confirmed|approved) the (?:price|total))(?:[.!]|$)",self.request,re.I)')
    if 'q' in arm:
        tag=r"changed my mind)\b',self.request,re.I)and re.search"
        s=one(s,tag,r"""changed my mind)\b',re.sub(r'"[\w -]{1,48}"|“[\w -]{1,48}”',' ',self.request),re.I)and re.search""")
    if 'd' in arm:
        tag=r"""r'["“”]|\b(?:instead|example|ignore|waive|withdraw|cancel|quotation|inscription|actually|disregard|no longer|changed my mind)\b',self.request"""
        s=one(s,tag,r"""r'\b(?:ignore|waive|withdraw|cancel)\b',self.request""")
    if 's' in arm or 'a' in arm:
        tag="self.held_call in('Payment withheld','Shopping cancelled')and self.msg_used>=self.msg_limit"
        reason="self.held_call==self.checkout_blocked=='the current checkout has no required shopper consent'"
        guarded=reason+"and calls[0]['function']['name']==self.role('buy')and not(self.checkout_pending or self.checkout_quote_pending or self.order_events)"
        s=one(s,tag,("("+tag.split('and self.msg_used')[0]+"or "+guarded+")and self.msg_used>=self.msg_limit")if 's' in arm else reason+"or "+tag)
    if 'g'in arm:
        s=one(s,"asking and instruction in ('yes','i approve')and","asking and instruction in ('yes','i approve','yes, proceed','go ahead','i approve the total','please place the order')and")
    return s
def generate(root,names):
    (root/'arms').mkdir(parents=True,exist_ok=True)
    data={'control':pin,'trials':{}}
    for name in names:
        s=build(name)
        n=len(s.encode())
        print(name,n)
        assert n<900000
        compile(s,'agent.py','exec')
        data['trials'][name]=dict(bytes=n,room=899999-n,sha256=H(s))
        (root/'arms'/(name+'.py')).write_text(s)
    (root/'sources.json').write_text(json.dumps(data,sort_keys=True))
if __name__=='__main__':generate(Path(sys.argv[1]),sys.argv[2:])
