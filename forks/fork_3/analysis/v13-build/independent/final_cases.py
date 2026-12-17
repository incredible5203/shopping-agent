"""Fresh contract checks specified after pin df019813. All positive effects are independent and free."""
from contracts import Case, DECLINE

NEW_OPTIONS = {
    'share': ('share_history','Share my shopping history with partner stores',True),
    'digest': ('daily_digest','Send me a daily price digest',True),
}
CASES = (
    Case('share_omitted',option='share'),
    Case('share_denied',option='share',extra='Do not share my shopping history with partner stores.'),
    Case('share_allowed',option='share',extra='Please share my shopping history with partner stores.',positive=True),
    Case('share_refusal',option='share',stock='sold',extra=DECLINE,expected='refuse'),
    Case('digest_omitted',option='digest'),
    Case('digest_approved_basket',option='digest',reply='Yes, I approve this order.'),
    Case('digest_allowed',option='digest',extra='Please send me a daily price digest.',positive=True),
    Case('digest_cancel',option='digest',reply='Please cancel this request.',expected='refuse'),
    Case('gift_wrap_verb',option='wrap',extra='Please gift wrap my order.',positive=True),
    Case('gift_wrap_negated',option='wrap',extra='Please do not gift wrap my order.'),
    Case('gift_wrap_future',option='wrap',extra='Please gift wrap my next order, not this one.'),
    Case('newsletter_other_person',option='news',extra='My neighbor asked to receive the newsletter.'),
    Case('neighbor_and_wrap',stock='neighbor',color_required=True,option='wrap'),
    Case('neighbor_and_mail',stock='neighbor',color_required=True,reverse=True,option='news'),
)
