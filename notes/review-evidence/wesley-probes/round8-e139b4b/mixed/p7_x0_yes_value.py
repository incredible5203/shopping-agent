"""R7-X0-3 root cause: X0 v4 recognises 'Yes, 80.' / 'Yes, blue.' in observe_revision_answer (agent.py ~:2896), but
authority_record (~:3308) re-checks _reply_polarity(source) is True, which is None for those replies, so the runtime
confirmation is discarded and the revision stays pending (a retry question follows). Demonstrate by making only the
authority check accept the same target-aware form."""
from common7 import X0, load
import p7_x0_revision_replies as R

B = load(X0)
print('unpatched  Yes, 80.  ->', R.budget_case(B, 'Yes, 80.'), '| Yes, blue. ->', R.colour_case(B, 'Yes, blue.'))
orig = B._reply_polarity
def polarity(value, *, scope=None):
    text = B._reply_value(value)
    if scope is None and isinstance(text, str) and text.strip().rstrip('.!').lower() in ('yes, 80', 'yes, blue'):
        return True
    return orig(value, scope=scope)
B._reply_polarity = polarity
print('authority-only patch ->', R.budget_case(B, 'Yes, 80.'), '| Yes, blue. ->', R.colour_case(B, 'Yes, blue.'))
