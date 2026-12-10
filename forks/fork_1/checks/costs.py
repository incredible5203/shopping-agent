"""Offline cases for the run-cost rules (AGENTS.md "Run cost and key refusals"): the per-episode spend cap is derived
from 80% of each run cap less the validator's share, a model call is skipped when the episode's dearest call of that
model no longer fits under the cap, and key refusals are read as the validator reads them (only 403 "key limit
exceeded" and 402 "insufficient credits" or "requires more credits" without "can only afford" stop inference; "can
only afford" retries once with a smaller max_tokens; any other 402 is transient).
Usage: python3 -I checks/costs.py AGENT_PATH
"""
import sys
sys.path.insert(0, __import__('os').path.dirname(__file__)); from _load import load

a = load(sys.argv[1])
a.time.sleep = lambda seconds: None
STRONG, FAST = a.STRONG_MODEL, a.FAST_MODEL


class Reply:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error


def ok(cost=0.001):
    return Reply({'choices': [{'message': {'content': 'fine'}}], 'usage': {'cost': cost}})


def refused(status, body):
    return Reply(None, {'kind': 'upstream', 'status': status, 'body': body})


class Client:
    def __init__(self, replies):
        self.replies, self.sent = list(replies), []

    def post_verbose(self, route, body):
        self.sent.append(dict(body))
        return self.replies.pop(0) if self.replies else ok()


def gateway(replies, spent=0.0, dearest=None):
    g = a.Gateway({}, 30)
    g.clients['llm'] = Client(replies)
    g.spent = spent
    if dearest is not None:
        g.dearest = dict(dearest)
    return g


results = []
cap = min(0.8 * 2.0 / 30 - 0.0067, 0.8 * 5.0 / 90 - 0.0067)
results.append(('the spend cap is 80% of each run cap less the validator share, per task, the smaller one', abs(a.SPEND_CAP - cap) < 1e-9, a.SPEND_CAP))

g = gateway([refused(402, '{"error": "This request requires more credits, or fewer max_tokens. You requested up to 1600 tokens, but can only afford 900."}'), ok()])
said = g.chat([FAST], [{'role': 'user', 'content': 'x'}], 1600)
c = g.clients['llm']
results.append(('"can only afford 900": one retry with a smaller max_tokens, the key is not spent', said is not None and not g.no_credit and len(c.sent) == 2 and c.sent[1]['max_tokens'] == 720, [s['max_tokens'] for s in c.sent]))

g = gateway([refused(402, 'requires more credits ... can only afford 100'), ok()])
said = g.chat([STRONG, FAST], [{'role': 'user', 'content': 'x'}], 1600)
c = g.clients['llm']
results.append(('"can only afford 100" (too small): this model is skipped, the next one runs, the key is not spent', said is not None and not g.no_credit and [s['model'] for s in c.sent] == [STRONG, FAST], [s['model'] for s in c.sent]))

g = gateway([refused(402, 'Payment required: a reservation for another request is still in flight'), ok()])
said = g.chat([FAST], [{'role': 'user', 'content': 'x'}], 1600)
results.append(('another 402 is transient: retried, the key is not spent', said is not None and not g.no_credit and len(g.clients['llm'].sent) == 2, len(g.clients['llm'].sent)))

g = gateway([refused(402, 'Insufficient credits. Add more using https://openrouter.ai/settings/credits'), ok()])
said = g.chat([FAST, STRONG], [{'role': 'user', 'content': 'x'}], 1600)
results.append(('402 "insufficient credits": inference stops', said is None and g.no_credit and len(g.clients['llm'].sent) == 1, len(g.clients['llm'].sent)))

g = gateway([refused(403, '{"error": {"message": "Key limit exceeded"}}'), ok()])
said = g.chat([FAST], [{'role': 'user', 'content': 'x'}], 1600)
results.append(('403 "key limit exceeded": inference stops', said is None and g.no_credit, g.no_credit))

g = gateway([Reply({'error': {'code': 402, 'message': 'Insufficient credits'}}), ok()])
said = g.chat([FAST], [{'role': 'user', 'content': 'x'}], 1600)
results.append(('the same refusal inside the response body also stops inference', said is None and g.no_credit, g.no_credit))

g = gateway([ok()], spent=0.02, dearest={STRONG: 0.0206, FAST: 0.001})
said = g.chat([STRONG, FAST], [{'role': 'user', 'content': 'x'}], 1600)
results.append(('the dearest strong call no longer fits under the cap: the fast model runs instead', said is not None and [s['model'] for s in g.clients['llm'].sent] == [FAST], [s['model'] for s in g.clients['llm'].sent]))

g = gateway([ok(0.0123)])
g.chat([STRONG], [{'role': 'user', 'content': 'x'}], 1600)
results.append(('a call records its reported cost as the model\'s dearest call', abs(g.spent - 0.0123) < 1e-9 and abs(getattr(g, 'dearest', {}).get(STRONG, 0) - 0.0123) < 1e-9, (g.spent, getattr(g, 'dearest', None))))

for name, good, detail in results:
    print('ok ' if good else 'BAD', name, '|', str(detail)[:160])
print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))
