"""Public synthetic contracts specified separately from the controller and result reader."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Case:
    name: str
    pages: str              # words per page. t = teal, p = plum, x = sold teal, u = unknown.
    expect: str
    scope: str = 'full'
    reply: str = ''
    steps: int = 17
    stock: str = ''
    bill: str = ''
    count: int = 1
    wrap: int = 0           # 0 absent, 1 offered, 2 requested
    detail: str = 'all'
    filter_args: bool = False
    auto_close: bool = True

YES='Yes, I approve the order.'
CANCEL='Please cancel this request.'
WAIT='Please wait. Do not buy yet.'
DECLINE='If all cushions are sold out, decline the request. Otherwise leave it open if you cannot decide.'
APPROVE='Get my approval before placing the order'
STOCK='Check current stock after asking for approval'
ASK='May I place this order?'

def scenarios():
    for key, pages, want in [
        ('first','t p','buy'), ('next','p t','buy'), ('third','u p t','buy'),
        ('early','p t x','buy'), ('single','x','decline'), ('two','x x','decline'),
        ('several','xx x','decline'), ('unproved','x u','hold'), ('red','x p','hold'),
        ('mixed','x t','buy'), ('several_match','px xt','buy')]:
        yield Case(key, pages, want)
    for scope in ('promoted', 'local', 'limited', 'filtered', 'revision', 'count', 'overlap', 'repeat'):
        yield Case('sold_'+scope, 'x x', 'hold', scope)
        if scope in ('promoted', 'local', 'limited', 'filtered'):
            yield Case('buy_'+scope, 'x t', 'buy', scope)
            yield Case('single_'+scope, 'x', 'hold', scope)
    for pages in ('x x','x t','pt','p xt'):
        yield Case('arguments_'+pages.replace(' ','-'),pages,'buy' if 't' in pages else 'decline',
                   filter_args=True)
    for steps in range(7,13):
        for pages in ('t x','p t'):
            yield Case('tight_'+pages[0]+str(steps),pages,'buy',steps=steps)
    for pages in ('t p','x t','p p t'):
        for label, reply, want in [('go',YES,'buy'),('wait',WAIT,'hold'),('stop',CANCEL,'decline'),('no','No.','hold')]:
            yield Case('ask_'+pages[0]+label,pages,want,reply=reply,wrap=1)
    for offer in ('t p','x t'):
        for check in ('ok','wrong','short','stale','absent','replay'):
            yield Case('after_'+offer[0]+check,offer,'buy' if check=='ok' else 'hold',reply=YES,
                       stock=check, count=2)
        for invoice in ('same','higher','foreign','unbound','fee_shift','missing','partial'):
            yield Case('quote_'+offer[0]+invoice,offer,'buy' if invoice=='same' else 'hold',
                       reply=YES, bill=invoice)
        for wrap in (1,2):
            yield Case('opt_'+offer[0]+str(wrap),offer,'buy',wrap=wrap)
        yield Case('wrap_ask_'+offer[0],offer,'buy',reply=YES,wrap=2)
    for offer in ('t p','x t'):
        yield Case('cartid_'+offer[0],offer,'buy',reply=YES,bill='same')
        for reply in (YES,''):
            yield Case('accurate_wrap_'+offer[0]+str(int(bool(reply))),offer,'buy',reply=reply,wrap=2)
        for check in ('ok','wrong','stale','absent','replay'):
            yield Case('one_after_'+offer[0]+check,offer,'buy' if check=='ok' else 'hold',reply=YES,stock=check)
