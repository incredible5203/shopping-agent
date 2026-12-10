"""Offline cases for the run-cost rules (AGENTS.md "Run cost and key refusals"): the per-episode spend cap is derived
from 80% of each run cap less the validator's share, a model call is skipped when its expected cost (the model's
observed cost per request character, or a size-based prior before it has been seen) no longer fits under the cap, and key refusals are read as the validator reads them (only 403 "key limit
exceeded" and 402 "insufficient credits" or "requires more credits" without "can only afford" stop inference; "can
only afford" retries once with a smaller max_tokens; any other 402 is transient).
Usage: python3 -I checks/costs.py AGENT_PATH
"""
import json
import sys
from types import SimpleNamespace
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

BIG = [{'role': 'user', 'content': 'x' * 4000}]
g = gateway([ok()], spent=0.02)
if hasattr(a, 'CACHE_READ'):
    g.paid = {STRONG: {'cost': 0.0206, 'chars': 4000.0, 'input': 0.0, 'split': 0.0, 'output': 0.0}}
elif hasattr(g, 'paid'):
    g.paid = {STRONG: [0.0206, 4000.0]}
else:
    g.dearest = {STRONG: 0.0206}
said = g.chat([STRONG, FAST], BIG, 1600)
results.append(('a strong call expected at its observed rate no longer fits: the fast model runs instead', said is not None and [s['model'] for s in g.clients['llm'].sent] == [FAST], [s['model'] for s in g.clients['llm'].sent]))

g = gateway([ok()], spent=0.03)
said = g.chat([STRONG, FAST], [{'role': 'user', 'content': 'x' * 5000}], 1600)
results.append(('a first strong call is expected from its size: near the cap it is not sent, the fast model runs', said is not None and [s['model'] for s in g.clients['llm'].sent] == [FAST], [s['model'] for s in g.clients['llm'].sent]))

g = gateway([ok(0.0123)])
g.chat([STRONG], BIG, 1600)
paid = getattr(g, 'paid', {}).get(STRONG)
paid = [paid['cost'], paid['chars']] if isinstance(paid, dict) else paid
results.append(('a call records its reported cost and request size for the model', abs(g.spent - 0.0123) < 1e-9 and bool(paid) and abs(paid[0] - 0.0123) < 1e-9 and paid[1] > 4000, (g.spent, paid)))



class Priced:
    """A provider at claude-haiku-5.5's prices: input $0.10/M tokens, cache reads 0.1x, output $0.50/M; about four
    characters a token. The marked prefix of the previous call is read from cache unless the prefix changed (a trim)
    or the provider misses it."""
    def __init__(self, misses=(), details=True):
        self.previous, self.calls, self.misses, self.details = 0, 0, set(misses), details

    def post_verbose(self, path, body):
        self.calls += 1
        tokens = len(json.dumps(body['messages'])) // 4
        marked = isinstance(body['messages'][-1].get('content'), list)
        cached = (min(self.previous, tokens) if tokens >= self.previous and self.calls not in self.misses else min(2000, tokens)) if marked else 0
        self.previous = tokens if marked else 0
        prompt_cost, output_cost = 1e-7 * (tokens - cached) + 1e-8 * cached, 5e-7 * 300
        usage = {'cost': prompt_cost + output_cost, 'prompt_tokens': tokens, 'prompt_tokens_details': {'cached_tokens': cached}}
        if self.details:
            usage['cost_details'] = {'upstream_inference_prompt_cost': prompt_cost, 'upstream_inference_completions_cost': output_cost}
        return SimpleNamespace(data={'choices': [{'message': {'content': 'ok'}}], 'usage': usage}, error=None)




for details, label in ((True, 'with input and output costs reported'), (False, 'with only the total cost reported')):
    g = a.Gateway({}, 128)
    g.clients['llm'] = Priced(details=details)
    g.chat([a.FAST_MODEL], [{'role': 'user', 'content': 'w' * 2000}], 100)
    chat = [{'role': 'system', 'content': 'g' * 8000}, {'role': 'user', 'content': 'r' * 12000}]
    for turn in range(24):
        chat.append({'role': 'tool', 'tool_call_id': f'c{turn}', 'content': 'x' * 6000})
        g.chat([a.FAST_MODEL], chat, 100)
    size = len(a.compact(chat))
    uncached = 1e-7 * (size // 4) + 5e-7 * 300
    results.append((f'after cached loop calls ({label}), a call whose prefix is not cached is projected at no less than its cost',
                    g.expected(a.FAST_MODEL, size) >= uncached, (round(g.expected(a.FAST_MODEL, size), 5), round(uncached, 5))))

for name, good, detail in results:
    print('ok ' if good else 'BAD', name, '|', str(detail)[:160])
print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))
