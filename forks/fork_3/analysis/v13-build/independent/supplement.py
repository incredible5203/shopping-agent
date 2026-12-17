"""Fresh minimal pairs testing clear same-effect paraphrases after the first comparison."""
from contracts import Case

EXTRA_CASES = (
    Case('mail_article',option='news',extra='Please subscribe me to the newsletter.',positive=True),
    Case('wrap_order',option='wrap',extra='Please add gift wrapping to my order.',positive=True),
    Case('mail_decline',option='news',extra='Please do not subscribe me to the newsletter.'),
    Case('wrap_decline',option='wrap',extra='Please do not add gift wrapping to my order.'),
    Case('approval_wait',expected='hold',reply='Please wait until tomorrow.'),
    Case('approval_close',expected='refuse',reply='Please close my request now.'),
)
