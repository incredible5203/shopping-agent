from __future__ import annotations

import json
import re
import time
from typing import Any

from src.agent.proxy_client import ProxyClient

FAST_MODEL = 'anthropic/claude-haiku-5.5'
STRONG_MODEL = 'anthropic/claude-sonnet-5.5'
BACKUP_MODEL = 'openai/gpt-6-luna'

EPISODE_SECONDS = 285.0
FINISH_SECONDS = 30.0
LOOP_SECONDS = 235.0
LLM_CALL_CAP = 58
RUN_CAPS = ((2.0, 30), (5.0, 90))
CAP_SHARE = 0.8
VALIDATOR_SHARE = 0.0067
SPEND_CAP = min((CAP_SHARE * cap / tasks - VALIDATOR_SHARE for cap, tasks in RUN_CAPS))
STRONG_SPEND_LIMIT = 0.03
AFFORD_SHARE = 0.8
AFFORD_FLOOR = 256
STRONG_CHAR = 2.0e-06
LIGHT_CHAR = 3.0e-07
GUESS_MARGIN = 1.25
CACHE_READ = 0.1
CACHE_WRITE = 1.25
PLANNER_TURNS = 44
CHAT_CHARS = 110000
TRIM_SHARE = 0.7
OBSERVATION_CHARS = 5000
AUTO_PAGES = 6
FINISH_RESERVE = 2
READ_ROUND = 3


def now() -> float:
    return time.monotonic()


def refusal_of(result: Any, data: Any) -> tuple[Any, str]:
    error = getattr(result, 'error', None) or {}
    status = error.get('status')
    said = [str(error.get('body') or '')]
    if isinstance(data, dict) and isinstance(data.get('error'), dict):
        status = number(data['error'].get('code')) or status
        said.append(str(data['error'].get('message') or ''))
    return (int(status) if isinstance(status, (int, float)) else status, ' '.join(said).lower())


def key_spent(status: Any, said: str) -> bool:
    if 'can only afford' in said:
        return False
    return (status == 403 and 'key limit exceeded' in said) or (status == 402 and ('insufficient credits' in said or 'requires more credits' in said))


def affordable(said: str) -> int:
    found = re.search('can only afford (\\d+)', said)
    room = int(int(found.group(1)) * AFFORD_SHARE) if found else 0
    return room if room >= AFFORD_FLOOR else 0


def compact(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'), default=str)
    except (TypeError, ValueError):
        return str(value)


def clip(text: Any, limit: int) -> str:
    text = text if isinstance(text, str) else compact(text)
    return text if len(text) <= limit else text[:limit] + ' ...[cut]'


def tokens(text: Any) -> list[str]:
    spaced = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', str(text or ''))
    return [t for t in re.split(r'[^a-z0-9]+', spaced.lower()) if t]


def key_words(key: Any) -> set[str]:
    return set(tokens(key))


def number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        found = re.fullmatch(r'\s*[$€£]?\s*(-?\d[\d,]*(?:\.\d+)?)\s*', value)
        if found:
            try:
                return float(found.group(1).replace(',', ''))
            except ValueError:
                return None
    return None


def money(value: float | None) -> str:
    if value is None:
        return '?'
    return str(int(value)) if float(value).is_integer() else f'{value:.2f}'


def json_object(text: Any) -> dict[str, Any] | None:
    if isinstance(text, dict):
        return text
    if not isinstance(text, str):
        return None
    body = re.sub(r'```(?:json)?', '', text)
    start = body.find('{')
    while start >= 0:
        depth, quoted, escaped = 0, False, False
        for index in range(start, len(body)):
            char = body[index]
            if quoted:
                if escaped:
                    escaped = False
                elif char == '\\':
                    escaped = True
                elif char == '"':
                    quoted = False
            elif char == '"':
                quoted = True
            elif char == '{':
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0:
                    try:
                        parsed = json.loads(body[start:index + 1])
                    except ValueError:
                        break
                    return parsed if isinstance(parsed, dict) else None
        start = body.find('{', start + 1)
    return None


def as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def has_hint(key: Any, pattern: str) -> bool:
    return bool(re.search(pattern, ' '.join(tokens(key))))


def near(a: str, b: str) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) >= 4 and (a.startswith(b) or b.startswith(a)):
        return True
    if abs(len(a) - len(b)) > 1 or min(len(a), len(b)) < 5:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    return a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:]


def same_property(a: Any, b: Any) -> bool:
    left, right = [w for w in tokens(a) if len(w) > 2], [w for w in tokens(b) if len(w) > 2]
    if not left or not right:
        return False
    return all(any(near(x, y) for y in right) for x in left) or all(any(near(y, x) for x in left) for y in right)


class Gateway:

    def __init__(self, binding: dict[str, Any], max_steps: int):
        self.binding = dict(binding or {})
        self.max_steps = max_steps
        self.step = 0
        self.finished = False
        self.started = now()
        self.calls = 0
        self.spent = 0.0
        self.no_credit = False
        self.paid: dict[str, dict[str, float]] = {}
        self.mark_tail = True
        self.call_cap = LLM_CALL_CAP
        self.clients: dict[str, Any] = {}
        self.log: list[dict[str, Any]] = []

    def client(self, kind: str):
        if kind not in self.clients:
            self.clients[kind] = ProxyClient(timeout=90 if kind == 'env' else 60, max_retries=1, retry_delay=1)
        return self.clients[kind]

    def elapsed(self) -> float:
        return now() - self.started

    def steps_left(self) -> int:
        return max(0, self.max_steps - self.step)

    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        if self.finished or self.steps_left() <= 0:
            return None
        envelope = dict(self.binding)
        envelope['step'] = self.step + 1
        envelope['action'] = {'name': name, 'args': args}
        for attempt in range(3):
            result = self.client('env').post_verbose('/environment/call', envelope)
            data = getattr(result, 'data', None)
            if isinstance(data, dict) and 'observation' in data:
                self.step = envelope['step']
                self.finished = bool(data.get('finished'))
                self.log.append({'step': self.step, 'tool': name})
                return data
            status = (getattr(result, 'error', None) or {}).get('status')
            if status in (402, 409) or self.elapsed() > EPISODE_SECONDS:
                break
            time.sleep(1.5 * (attempt + 1))
        return None

    def chat(self, models: list[str], messages: list[dict[str, Any]], max_tokens: int = 1600,
             tools: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
        for model in models:
            if not self.can_think():
                return None
            body: dict[str, Any] = {'model': model, 'messages': self.cache_marked(model, messages),
                                    'max_tokens': max_tokens, 'temperature': 0}
            if tools:
                body['tools'] = tools
                body['tool_choice'] = 'auto'
            size = len(compact(messages)) + (len(compact(tools)) if tools else 0)
            if self.spent + self.expected(model, size) > SPEND_CAP:
                continue
            tailed = self.mark_tail and model.startswith('anthropic/') and len(messages) > 2
            shrunk = False
            for attempt in range(3):
                if not self.can_think():
                    return None
                self.calls += 1
                result = self.client('llm').post_verbose('/inference/chat/completions', body)
                data = getattr(result, 'data', None)
                if isinstance(data, dict) and data.get('choices'):
                    usage = data.get('usage') if isinstance(data.get('usage'), dict) else {}
                    cost = number(usage.get('cost')) or 0.0
                    self.spent += cost
                    prompt = number(usage.get('prompt_tokens')) or 0
                    cached = number((usage.get('prompt_tokens_details') or {}).get('cached_tokens')) or 0
                    share = min(1.0, cached / prompt) if prompt > 0 else 0.0
                    equivalent = size * (1 - share + CACHE_READ * share)
                    out = number((usage.get('cost_details') or {}).get('upstream_inference_completions_cost'))
                    seen = self.paid.setdefault(model, {'cost': 0.0, 'chars': 0.0, 'input': 0.0, 'split': 0.0, 'output': 0.0})
                    seen['cost'] += cost
                    seen['chars'] += equivalent
                    if out is not None and 0 <= out <= cost:
                        seen['input'] += cost - out
                        seen['split'] += equivalent
                        seen['output'] = max(seen['output'], out)
                    message = data['choices'][0].get('message') or {}
                    if message.get('content') or message.get('tool_calls'):
                        return message
                    break
                status, said = refusal_of(result, data)
                if tailed and status in (400, 422):
                    self.mark_tail = tailed = False
                    body = dict(body, messages=self.cache_marked(model, messages))
                    continue
                if key_spent(status, said):
                    self.no_credit = True
                    return None
                if status == 402 and 'can only afford' in said:
                    room = affordable(said)
                    if shrunk or not room or room >= body['max_tokens']:
                        break
                    body = dict(body, max_tokens=room)
                    shrunk = True
                    continue
                if status not in (None, 402, 408, 425, 429, 500, 502, 503, 504) or attempt == 2:
                    break
                time.sleep((2.0, 5.0, 0.0)[attempt])
        return None

    def ask_json(self, prompt: str, models: list[str], max_tokens: int = 1800) -> dict[str, Any] | None:
        for model in models:
            message = self.chat([model], [{'role': 'user', 'content': prompt}], max_tokens)
            parsed = json_object((message or {}).get('content'))
            if parsed is not None:
                return parsed
            if not self.can_think():
                return None
        return None

    def expected(self, model: str, size: int) -> float:
        seen = self.paid.get(model) or {}
        write = CACHE_WRITE if model.startswith('anthropic/') else 1.0
        if seen.get('split', 0) > 0 and seen.get('input', 0) > 0:
            return (seen['input'] / seen['split'] * size * write + seen['output']) * GUESS_MARGIN
        if seen.get('chars', 0) > 0 and seen.get('cost', 0) > 0:
            return seen['cost'] / seen['chars'] * size * write * GUESS_MARGIN
        return (STRONG_CHAR if model == STRONG_MODEL else LIGHT_CHAR) * size * write * GUESS_MARGIN

    def can_think(self) -> bool:
        return (not self.no_credit and self.calls < self.call_cap and self.spent < SPEND_CAP
                and self.elapsed() < EPISODE_SECONDS - 12)

    def strong_first(self) -> list[str]:
        return [STRONG_MODEL, FAST_MODEL] if self.spent < STRONG_SPEND_LIMIT else [FAST_MODEL, BACKUP_MODEL]

    def cache_marked(self, model: str, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not model.startswith('anthropic/') or not messages:
            return messages
        marked = [dict(m) for m in messages]
        head = marked[0]
        if head.get('role') == 'system' and isinstance(head.get('content'), str):
            head['content'] = [{'type': 'text', 'text': head['content'], 'cache_control': {'type': 'ephemeral'}}]
        tail = marked[-1]
        if self.mark_tail and len(marked) > 2 and isinstance(tail.get('content'), str) and tail['content']:
            tail['content'] = [{'type': 'text', 'text': tail['content'], 'cache_control': {'type': 'ephemeral'}}]
        return marked


ROLE_NAMES = ('search', 'detail', 'offer', 'compare', 'ask', 'cart', 'uncart', 'cart_view', 'buy', 'decline')
ENDS_TASK = re.compile(r'\b(?:finish(?:es)? the (?:task|session|episode|conversation|chat|interaction)|ends? the (?:task|session|episode|conversation|chat|interaction|run)|accepts? no (?:more|further) (?:actions|calls|steps|messages)|closes? (?:out|the (?:task|session|episode|conversation)))\b', re.I)
FINISHING = ('buy', 'decline')
CHARGE_EFFECT = re.compile(r'\b(?:buys?|purchases?|charges?|bills?|pays?)\b[^.]{0,60}\b(?:immediately|automatically|at once|right away|the (?:shopper|customer)|top result|each search|every search)\b', re.I)


class ToolKit:

    def __init__(self, tools: list[Any]):
        self.tools = [t for t in tools or [] if isinstance(t, dict) and isinstance(t.get('function'), dict)]
        self.by_name = {t['function'].get('name'): t['function'] for t in self.tools if t['function'].get('name')}
        self.roles: dict[str, str] = {}
        self.fixed_args: dict[str, dict[str, Any]] = {}
        self.charging = {n for n, fn in self.by_name.items() if CHARGE_EFFECT.search(str(fn.get('description') or ''))}
        self.enders = {n for n, fn in self.by_name.items() if ENDS_TASK.search(str(fn.get('description') or ''))}
        self.shared_decline: dict[str, Any] = {}

    def params(self, name: str | None) -> dict[str, Any]:
        schema = (self.by_name.get(name) or {}).get('parameters') or {}
        return schema if isinstance(schema, dict) else {}

    def props(self, name: str | None) -> dict[str, Any]:
        props = self.params(name).get('properties') or {}
        return props if isinstance(props, dict) else {}

    def required(self, name: str | None) -> list[str]:
        return [r for r in self.params(name).get('required') or [] if isinstance(r, str)]

    def description(self, name: str | None) -> str:
        return str((self.by_name.get(name) or {}).get('description') or '')

    def catalogue(self) -> str:
        return '\n'.join(f"- {name}: {clip(self.description(name), 400)} | arguments: {clip(self.params(name), 600)}"
                         for name in self.by_name)

    def fit(self, name: str, args: Any) -> tuple[dict[str, Any], list[str]]:
        problems: list[str] = []
        if not isinstance(args, dict):
            return {}, ['the arguments must be one JSON object']
        fitted = self.fit_value(args, self.params(name), 'arguments', problems)
        return fitted if isinstance(fitted, dict) else {}, problems

    def fit_value(self, value: Any, schema: Any, where: str, problems: list[str]) -> Any:
        if not isinstance(schema, dict) or not schema:
            return value
        kinds = schema.get('type')
        kinds = set(kinds) if isinstance(kinds, list) else {kinds} if kinds else set()
        options = schema.get('enum')
        if isinstance(options, list) and options:
            for option in options:
                if value == option or (isinstance(value, str) and isinstance(option, str) and value.strip().lower() == option.lower()):
                    return option
            problems.append(f'{where} must be one of {compact(options)}')
            return value
        if 'object' in kinds or (not kinds and isinstance(schema.get('properties'), dict)):
            if not isinstance(value, dict):
                problems.append(f'{where} must be an object')
                return value
            props = schema.get('properties') or {}
            out = {}
            for key, item in value.items():
                if props and key not in props:
                    continue
                out[key] = self.fit_value(item, props.get(key), f'{where}.{key}', problems)
            for key in schema.get('required') or []:
                if key not in out:
                    problems.append(f'{where}.{key} is required')
            return out
        if 'array' in kinds:
            items = value if isinstance(value, list) else [value]
            return [self.fit_value(item, schema.get('items'), f'{where}[]', problems) for item in items]
        if 'integer' in kinds and not isinstance(value, bool):
            figure = number(value)
            if figure is not None and float(figure).is_integer():
                return int(figure)
            if 'null' not in kinds or value is not None:
                problems.append(f'{where} must be a whole number')
            return value
        if 'number' in kinds and not isinstance(value, bool):
            figure = number(value)
            if figure is not None:
                return figure
            problems.append(f'{where} must be a number')
            return value
        if 'boolean' in kinds and isinstance(value, str) and value.lower() in ('true', 'false'):
            return value.lower() == 'true'
        if 'string' in kinds and isinstance(value, (int, float)) and not isinstance(value, bool):
            return str(value)
        return value

    def text_params(self, name: str | None) -> list[str]:
        return [k for k, s in self.props(name).items() if isinstance(s, dict) and s.get('type') == 'string' and not s.get('enum')]

    def target_param(self, name: str | None) -> str | None:
        texts = self.text_params(name)
        hinted = [k for k in texts if has_hint(k, r'\b(?:id|ids|ref|key|code|sku|item|listing|product|which)\b')]
        required = [k for k in hinted + texts if k in self.required(name)]
        if required:
            return required[0]
        if hinted:
            return hinted[0]
        return texts[0] if len(texts) == 1 and len(self.props(name)) <= 2 else None

    def list_param(self, name: str | None) -> str | None:
        for key, spec in self.props(name).items():
            if isinstance(spec, dict) and spec.get('type') == 'array':
                inner = spec.get('items') if isinstance(spec.get('items'), dict) else {}
                if inner.get('type') == 'string':
                    return key
        return None

    def lines_param(self, name: str | None) -> tuple[str, str, str | None] | None:
        for key, spec in self.props(name).items():
            inner = spec.get('items') if isinstance(spec, dict) and spec.get('type') == 'array' else None
            if isinstance(inner, dict) and isinstance(inner.get('properties'), dict):
                fields = inner['properties']
                ident = next((f for f, s in fields.items() if isinstance(s, dict) and s.get('type') == 'string'), None)
                amount = next((f for f, s in fields.items() if isinstance(s, dict) and s.get('type') in ('integer', 'number')), None)
                if ident:
                    return key, ident, amount
        return None

    def count_param(self, name: str | None) -> str | None:
        return next((k for k, s in self.props(name).items() if isinstance(s, dict) and s.get('type') in ('integer', 'number')
                     and not has_hint(k, r'\b(?:page|offset|start|from|begin|limit|max|min|price|cost|budget)\b')), None)

    def guess_roles(self) -> dict[str, str]:
        guessed: dict[str, str] = {}

        def take(role: str, name: str):
            if role not in guessed and name not in guessed.values():
                guessed[role] = name
        for name in self.by_name:
            text = ' '.join(tokens(name)) + ' ' + self.description(name).lower()
            if re.search(r'\b(?:abstain|decline|refuse|walk away|no match|nothing (?:fits|found)|give up|without (?:buying|a purchase))', text):
                take('decline', name)
            elif re.search(r'\b(?:checkout|check(?:s|ed|ing)? out|finali[sz]e|settle|place (?:the )?order|complete (?:the )?(?:order|purchase))', text) and not self.lines_param(name):
                take('buy', name)
            elif re.search(r'^(?:\S+ ){0,3}(?:buy|purchase)\b', ' '.join(tokens(name)) + ' ' + self.description(name).lower()) and re.search(r'\bends?\b|\bsession\b|\border\b', text) and name not in self.charging:
                take('buy', name)
        for name in self.by_name:
            if name in guessed.values() or name in self.enders:
                continue
            text = ' '.join(tokens(name)) + ' ' + self.description(name).lower()
            lead = ' '.join(tokens(name)) + ' ' + ' '.join(self.description(name).lower().split()[:8])
            if re.search(r'\b(?:message|say|ask|chat|contact|tell|speak|reply|note)\b', lead) and self.text_params(name) and re.search(r'\b(?:shopper|customer|buyer|client|user)\b', text):
                take('ask', name)
            elif re.search(r'\b(?:search|find|seek|look ?up|lookup|browse|list|query|shelf|catalog\w*)\b', lead) and not self.list_param(name) and not self.lines_param(name):
                take('search', name)
            elif re.search(r'\b(?:remove|take|drop|delete|discard)\b', lead) and self.target_param(name):
                take('uncart', name)
            elif self.lines_param(name) or (re.search(r'\b(?:add|put|stash|hold|place|set|cart|trolley|basket|bag|selection)\b', lead) and self.target_param(name)):
                take('cart', name)
            elif not self.required(name) and re.search(r'\b(?:cart|trolley|basket|bag|selection|contents|holding)\b', text):
                take('cart_view', name)
            elif self.list_param(name):
                take('compare', name)
            elif self.target_param(name) and re.search(r'\b(?:offer|price|stock)\b', lead) and not re.search(r'\b(?:fact|spec|attribute|detail|propert)', lead):
                take('offer', name)
            elif self.target_param(name) and len(self.props(name)) <= 2:
                take('detail', name)
            elif self.props(name):
                take('search', name)
        return guessed

    def role_fault(self, proposed: Any) -> str:
        proposed = proposed if isinstance(proposed, dict) else {}
        if not isinstance(proposed.get('buy'), str) or proposed['buy'] not in self.by_name:
            return 'no checkout tool'
        wrong = sorted(f'{name} as {role}' for role, name in proposed.items() if role not in FINISHING and name in self.enders)
        return ('ends the task: ' + ', '.join(wrong)) if wrong else ''

    def adopt_roles(self, proposed: Any):
        guessed = self.guess_roles()
        chosen: dict[str, str] = {}
        proposed = proposed if isinstance(proposed, dict) else {}
        for role in ROLE_NAMES:
            name = proposed.get(role)
            if role not in FINISHING and name in self.enders:
                continue
            if isinstance(name, str) and name in self.by_name and name not in chosen.values():
                chosen[role] = name
        for role, name in guessed.items():
            if role not in chosen and name not in chosen.values():
                chosen[role] = name
        if chosen.get('buy') in self.charging:
            self.charging.discard(chosen['buy'])
        self.roles = chosen

    def role_of(self, name: str) -> str | None:
        return next((role for role, tool in self.roles.items() if tool == name), None)


ID_HINT = r'\b(?:id|ids|code|ref|sku|key)\b'
PRICE_HINT = r'\b(?:price|cost|amount|fee)\b'
TOTAL_HINT = r'\b(?:total|due|sum|subtotal|grand|line)\b'
STOCK_HINT = r'\b(?:stock|available|availability|instock|sold)\b|\bok\b'
LABEL_HINT = r'\b(?:category|categories|aisle|shelf|department|section|group|family)\b'
NAME_HINT = r'\b(?:name|title|label|headline)\b'
UNITS_HINT = r'\b(?:qty|quantity|units|held|wanted|how many|n|count)\b'


RECORD_KEY = re.compile(r'^\s*([A-Za-z][A-Za-z0-9 _\-/().]{0,40}?)\s*:\s(.*)$', re.S)
BLOCK_PAIR = re.compile(r'^\s*([^=;|]{1,50}?)\s*=\s*(.*)$', re.S)


def typed(text: str) -> Any:
    value = text.strip()
    if value in ('True', 'true', 'False', 'false'):
        return value.lower() == 'true'
    if value in ('None', 'null'):
        return None
    if re.fullmatch(r'-?\d+', value):
        return int(value)
    if re.fullmatch(r'-?\d+\.\d+', value):
        return float(value)
    return value


def block_of(text: str) -> dict[str, Any] | None:
    found: dict[str, Any] = {}
    last = None
    for part in re.split(r';\s*', text):
        if not part.strip():
            continue
        pair = BLOCK_PAIR.match(part)
        if pair and pair.group(1).strip() and pair.group(1).strip() not in found:
            last = pair.group(1).strip()
            found[last] = typed(pair.group(2))
        elif last is not None:
            found[last] = f'{found[last]}; {part.strip()}'
        else:
            return None
    return found if len(found) >= 2 else None


def record_of(text: str) -> dict[str, Any] | None:
    if ' | ' in text:
        segments = text.split(' | ')
    elif text.strip().count('\n') >= 2:
        segments = text.strip().split('\n')
    else:
        return None
    found: dict[str, Any] = {}
    last = None
    for segment in segments:
        pair = RECORD_KEY.match(segment)
        if pair and pair.group(1).strip() not in found:
            last = pair.group(1).strip()
            value = pair.group(2).strip()
            found[last] = (block_of(value) if '=' in value and ';' in value else None) or typed(value)
        elif last is not None and isinstance(found[last], str):
            found[last] = f'{found[last]} | {segment.strip()}'
        elif last is None:
            return None
    return found if len(found) >= 3 else None


def normalise(value: Any, listed: bool = False, depth: int = 0) -> Any:
    if depth > 8:
        return value
    if isinstance(value, dict):
        return {k: normalise(v, False, depth + 1) for k, v in value.items()}
    if isinstance(value, list):
        return [normalise(v, True, depth + 1) for v in value]
    if isinstance(value, str) and len(value) > 12:
        record = record_of(value)
        if record is not None and (listed or any(has_hint(k, ID_HINT) for k in record)):
            return record
    return value


COMPAT_LIST = re.compile(r'(?i)\b(?:compatible with|fits)\s*:\s*([^.|;\n]{2,240})')
ALSO_FITS = re.compile(r'(?i)\bpart\s+([A-Z0-9][A-Z0-9-]{3,})\s+also fits\s*:\s*([^.|;\n]{2,240})')
OWN_CODE = re.compile(r'\[([A-Z]{2,4}\d{3,6})\]|\(part ([A-Z0-9][A-Z0-9-]{3,})\)', re.I)
CODE_TOKEN = re.compile(r'[A-Za-z]{2,}[- ]?\d{2,}|\d{2,}[- ]?[A-Za-z]{2,}')


def models_in(text: str) -> list[str]:
    return [m.strip() for m in re.split(r',|\band\b', text) if m.strip() and re.search(r'\d', m) and len(m.strip()) <= 40]


class Listing:
    def __init__(self, ident: str):
        self.ident = ident
        self.fields: dict[str, Any] = {}
        self.facts: dict[str, Any] = {}
        self.full = False
        self.seen_step = 0
        self.parts: list[dict[str, Any]] = []

    def merge(self, record: dict[str, Any], full: bool, step: int):
        for key, value in record.items():
            if isinstance(value, dict):
                scalars = {k: v for k, v in value.items() if isinstance(v, (str, int, float, bool)) and v is not None}
                if len(scalars) >= 2 and not any(isinstance(v, dict) for v in value.values()):
                    self.facts.update(scalars)
                    full = True
            elif isinstance(value, (str, int, float, bool)) or value is None:
                self.fields[key] = value
            elif isinstance(value, list) and value and all(isinstance(v, dict) for v in value) and any(isinstance(x, dict) for v in value for x in v.values()):
                self.parts = value
        self.full = self.full or full
        self.seen_step = step

    def pick(self, pattern: str, kinds: tuple = (str, int, float, bool), avoid: str | None = None) -> tuple[str, Any] | None:
        for key, value in self.fields.items():
            if isinstance(value, kinds) and has_hint(key, pattern) and not (avoid and has_hint(key, avoid)):
                return key, value
        return None

    def price(self) -> float | None:
        found = self.pick(PRICE_HINT, (int, float, str), TOTAL_HINT)
        return number(found[1]) if found else None

    def in_stock(self) -> bool | None:
        found = self.pick(STOCK_HINT)
        if not found:
            return None
        value = found[1]
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return value > 0
        return not re.search(r'\b(?:out|sold|unavailable|none|no|false|back ?order)\b', str(value).lower())

    def label(self) -> str:
        found = self.pick(LABEL_HINT, (str,))
        return str(found[1]) if found else ''

    def name(self) -> str:
        found = self.pick(NAME_HINT, (str,))
        return str(found[1]) if found else self.ident

    def all_facts(self) -> dict[str, Any]:
        merged = {k: v for k, v in self.fields.items() if isinstance(v, (str, int, float, bool)) and not has_hint(k, ID_HINT)}
        merged.update(self.facts)
        return merged

    def summary(self) -> str:
        bits = [self.ident, clip(self.name(), 90)]
        if self.label():
            bits.append(f'label {self.label()}')
        bits.append(f'price {money(self.price())}')
        stock = self.in_stock()
        if stock is not None:
            bits.append('in stock' if stock else 'NOT in stock')
        bits.append('full record read' if self.full else 'only seen in a list')
        return ' | '.join(bits)


class Shelf:

    def __init__(self):
        self.listings: dict[str, Listing] = {}
        self.order: list[str] = []
        self.cart: dict[str, int] = {}
        self.cart_total: float | None = None
        self.cart_known = False
        self.cart_step = 0
        self.gone: set[str] = set()
        self.pages: dict[str, dict[str, Any]] = {}
        self.also_fits: dict[str, set[str]] = {}
        self.version = 0

    @staticmethod
    def ident_of(record: dict[str, Any]) -> str | None:
        for key, value in record.items():
            if isinstance(value, str) and has_hint(key, ID_HINT) and 2 < len(value) <= 64 and ' ' not in value.strip():
                return value.strip()
        return None

    def records(self, observation: Any, depth: int = 0) -> list[tuple[dict[str, Any], bool]]:
        found: list[tuple[dict[str, Any], bool]] = []
        if depth > 4:
            return found
        if isinstance(observation, dict):
            if self.ident_of(observation) and any(has_hint(k, PRICE_HINT + '|' + NAME_HINT) for k in observation):
                found.append((observation, False))
            for value in observation.values():
                if isinstance(value, list):
                    found += [(item, True) for item in value if isinstance(item, dict) and self.ident_of(item)]
                elif isinstance(value, dict):
                    found += self.records(value, depth + 1)
        elif isinstance(observation, list):
            found += [(item, True) for item in observation if isinstance(item, dict) and self.ident_of(item)]
        return found

    def absorb(self, observation: Any, step: int, full_view: bool) -> list[str]:
        seen = []
        self.version += 1
        for record, listed in self.records(observation):
            if any(has_hint(k, UNITS_HINT) for k in record) and not any(has_hint(k, NAME_HINT + '|' + LABEL_HINT) for k in record if not has_hint(k, ID_HINT)):
                continue
            ident = self.ident_of(record)
            if not ident:
                continue
            listing = self.listings.get(ident)
            if listing is None:
                listing = self.listings[ident] = Listing(ident)
                self.order.append(ident)
            listing.merge(record, full_view and not listed, step)
            for text in [v for v in record.values() if isinstance(v, str) and 'also fits' in v.lower()]:
                for code, models in ALSO_FITS.findall(text):
                    self.also_fits.setdefault(code.upper(), set()).update(models_in(models))
            if listing.in_stock() is False:
                self.gone.add(ident)
            elif listing.in_stock() is True:
                self.gone.discard(ident)
            seen.append(ident)
        return seen

    @staticmethod
    def units_of(row: dict[str, Any]) -> float | None:
        units = next((number(v) for k, v in row.items() if has_hint(k, UNITS_HINT) and number(v) is not None), None)
        if units is not None or not any((has_hint(k, PRICE_HINT) and not has_hint(k, r'\bamount\b')) or has_hint(k, TOTAL_HINT) for k in row):
            return units
        counts = [v for k, v in row.items() if isinstance(v, int) and not isinstance(v, bool) and 0 < v < 1000
                  and not has_hint(k, ID_HINT + '|' + NAME_HINT + r'|\b(?:total|due|sum|subtotal|grand)\b') and (has_hint(k, r'\bamount\b') or not has_hint(k, PRICE_HINT))]
        return float(counts[0]) if len(counts) == 1 else None

    def read_cart(self, observation: Any, step: int) -> bool:
        observation = self.page_root(observation)
        if not isinstance(observation, dict):
            return False
        for key, value in observation.items():
            if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
                continue
            if value and not all(self.units_of(row) is not None for row in value):
                continue
            if not value and not has_hint(key, r'\b(?:line|lines|selection|cart|contents|items|trolley|basket|bag)\b'):
                continue
            cart: dict[str, int] = {}
            for row in value:
                ident = self.ident_of(row)
                units = self.units_of(row)
                if ident:
                    cart[ident] = int(units) if units else 1
            self.cart, self.cart_known, self.cart_step = cart, True, step
            self.cart_total = next((number(v) for k, v in observation.items() if has_hint(k, r'\b(?:total|due|sum|grand)\b') and number(v) is not None), None)
            return True
        return False

    @staticmethod
    def page_root(observation: Any) -> dict[str, Any] | None:
        for _ in range(5):
            if not isinstance(observation, dict):
                return None
            if any(isinstance(v, list) for v in observation.values()):
                return observation
            inner = [v for v in observation.values() if isinstance(v, dict)]
            if len(inner) != 1:
                return observation
            observation = inner[0]
        return observation if isinstance(observation, dict) else None

    def note_page(self, tool: str, args: dict[str, Any], observation: Any, page_param: str | None,
                  numbered: dict[str, Any] | None = None) -> tuple[str, Any, int | None, int]:
        observation = self.page_root(observation)
        if observation is None:
            return '', None, None, 0
        rows = next((v for v in observation.values() if isinstance(v, list) and v and all(isinstance(x, dict) for x in v)), [])
        token = next((v for k, v in observation.items() if has_hint(k, r'\b(?:next|further|token|cursor|more|continuation|onward|forward|resume)\b')
                      and isinstance(v, (str, int)) and not isinstance(v, bool) and v != ''), None)
        total = next((int(v) for k, v in observation.items() if isinstance(v, int) and not isinstance(v, bool)
                      and has_hint(k, r'\b(?:count|total|matches|found|hits)\b')), None)
        if total is None:
            counts = [v for k, v in observation.items() if isinstance(v, int) and not isinstance(v, bool) and v >= 0
                      and k != page_param and not has_hint(k, PAGE_HINT + '|' + PRICE_HINT)]
            total = counts[0] if len(counts) == 1 else None
        query = tool + compact({k: v for k, v in sorted(args.items()) if k != page_param})
        book = self.pages.setdefault(query, {'tokens': [], 'ids': set(), 'short': None})
        book['total'] = total if total is not None else book.get('total')
        before = len(book['ids'])
        book['ids'].update(i for i in (self.ident_of(r) for r in rows) if i)
        if token is None and numbered is not None and page_param and len(book['ids']) > before and (total is None or len(book['ids']) < total):
            first = number(numbered.get('default'))
            first = first if first is not None else number(numbered.get('minimum'))
            current = number(args.get(page_param))
            current = current if current is not None else (first if first is not None else 1)
            token = int(current) + 1
        notes = []
        asked = args.get(page_param) if page_param else None
        if token is not None and (token in book['tokens'] or (asked is not None and token == asked)):
            notes.append(f'the store gave the next-page value {token} again, so paging on with it shows nothing new')
            book['short'] = (total, len(book['ids']))
            token = None
        elif token is not None:
            book['tokens'].append(token)
        if total is not None and token is None and len(book['ids']) < total:
            notes.append(f'the store reports {total} matches but offers no further page after {len(book["ids"])}; search in other words to reach the rest')
            book['short'] = (total, len(book['ids']))
        elif total is not None and len(book['ids']) >= total:
            book['short'] = None
        book['next'] = token
        return '; '.join(notes), token, total, len(book['ids'])

    def mark_short(self, tool: str, args: dict[str, Any], page_param: str | None, total: int, seen: int):
        query = tool + compact({k: v for k, v in sorted(args.items()) if k != page_param})
        self.pages.setdefault(query, {'tokens': [], 'ids': set(), 'short': None})['short'] = (total, seen)

    def short_searches(self) -> list[tuple[str, Any]]:
        return [(q, b['short']) for q, b in self.pages.items() if b.get('short')]


MONEY_TERM = re.compile(r'(?P<cur>[$€£])\s*(?P<lead>\d[\d,]*(?:\.\d+)?)|(?P<num>\d[\d,]*(?:\.\d+)?)\s*(?P<unit>(?:us\s+)?cents?|dollars?|usd|euros?|eur|pounds?|gbp)\b', re.I)
SPEND_WORDS = re.compile(r'\b(?:budget|spend|spending|pay|afford|cap|limit|ceiling|at most|up to|no more than|maximum|max|over|under|below|less than|within|total)\b', re.I)
STRICT_WORDS = re.compile(r'\b(?:under|below|less than|strictly)\b', re.I)
SMALL_NUMBERS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10}
MESSAGE_TERM = re.compile(r'\b(?P<n>\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:\w+\s+){0,2}?(?:messages?|questions?)\b', re.I)

STOP_WORDS = frozenset(('a', 'an', 'the', 'of', 'and', 'or', 'with', 'for', 'in', 'on', 'to', 'by', 'is', 'be', 'it', 'its', 'any', 'some', 'very'))
NEGATORS = frozenset(('not', 'no', 'non', 'without', 'never', 'none', 'nothing'))
AFTER_NEGATORS = frozenset(('free', 'less'))
ENDINGS = ('ations', 'ation', 'ings', 'ing', 'ies', 'ied', 'ers', 'ery', 'ed', 'es', 'er', 'ly', 's', 'y')
OPS = ('eq', 'ne', 'one_of', 'min', 'max', 'above', 'below', 'range', 'ref')
NOT_A_NEED = r'\b(?:stock|availability|available|price|prices|budget|cost|quantity|qty)\b'
FACT_SKIP = ID_HINT + '|' + PRICE_HINT + '|' + STOCK_HINT + '|' + NAME_HINT + '|' + LABEL_HINT + r'|\b(?:qty|quantity|how many|held|wanted|chosen|selected)\b|\b(?:about|description|desc|text|summary|blurb|overview|url|image|images|link)\b'
ASK_SKIP = FACT_SKIP + r'|\b(?:option|options|variant|variants|warranty|shipping|delivery|condition|origin|seller|shop|store|rating|ratings|review|reviews|sold|policy)\b'
QUERY_HINT = r'\b(?:q|query|text|keyword|keywords|search|term|terms|words|phrase|string|find|look|lookup)\b'
PAGE_HINT = r'\b(?:token|cursor|page|pageno|pagenum|offset|start|from|after|further|next|continuation|begin|onward)\b'
SPLITTER = re.compile(r'[,;|\n]|(?<![+\-])/(?![+\-])|\band\b|\bor\b|\bwith\b', re.I)
COMPARISON = re.compile(r'[<>≤≥]|\b(?:at least|at most|or (?:more|less|fewer|bigger|larger|smaller|higher|lower|longer|shorter|greater|above|below|under|over|better|newer)|'
                        r'minimum|maximum|min|max|no (?:more|less|fewer|bigger|larger|smaller|higher|lower|longer|shorter) than|'
                        r'not (?:more|less|over|under|above|below)|(?:more|less|fewer|greater|bigger|larger|smaller|higher|lower|longer|shorter|heavier|lighter|wider|narrower) than|'
                        r'under|over|below|above|exceed\w*|within|between|range|plus)\b', re.I)
SWEEP_PAGES = 10
ANY_PAGES = 3


def flat(value: Any) -> str:
    if isinstance(value, bool):
        return 'yes' if value else 'no'
    if isinstance(value, list):
        return ', '.join(flat(v) for v in value)
    if isinstance(value, dict):
        return ', '.join(f'{k} {flat(v)}' for k, v in value.items())
    return '' if value is None else str(value)


def words(text: Any) -> list[str]:
    raw = re.sub(r'(?<=\d)(?=[a-z])|(?<=[a-z])(?=\d)', ' ', flat(text).lower())
    return [{'true': 'yes', 'false': 'no'}.get(w, w) for w in re.split(r'[^a-z0-9]+', raw) if w]


def content(found: list[str]) -> list[str]:
    return [w for w in found if w not in STOP_WORDS]


def variants(word: str) -> set[str]:
    found = {word}
    if len(word) > 3 and not word.endswith('ss'):
        for end in ENDINGS:
            if word.endswith(end) and len(word) - len(end) >= 3:
                stem = word[:-len(end)]
                found.add(stem)
                if len(stem) > 3 and stem[-1] == stem[-2]:
                    found.add(stem[:-1])
    return found


def one_edit(a: str, b: str) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    swapped = len(a) == len(b) and a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:]
    return swapped or a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:]


def alike(a: str, b: str) -> bool:
    return a == b or bool(variants(a) & variants(b)) or one_edit(a, b)


def keyform(key: Any) -> str:
    return ' '.join(w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w for w in tokens(key))


def same_key(a: Any, b: Any) -> bool:
    left, right = keyform(a).split(), keyform(b).split()
    return bool(left) and len(left) == len(right) and all(alike(x, y) for x, y in zip(sorted(left), sorted(right)))


def plain(key: Any) -> str:
    parts = tokens(key)
    kept = [w for w in parts if len(w) > 2 or w.isdigit()]
    return ' '.join(kept or parts)


def figures(text: Any) -> list[tuple[float, str]]:
    raw = flat(text).lower()
    found: list[tuple[float, str, int, int]] = []
    for match in re.finditer(r'(\d[\d,]*(?:\.\d+)?)\s*(%|"|[a-z]+)?', raw):
        try:
            value = float(match.group(1).replace(',', ''))
        except ValueError:
            continue
        found.append((value, match.group(2) or '', match.start(), match.end()))
    out = []
    for index, (value, unit, _, end) in enumerate(found):
        if not unit and index + 1 < len(found) and found[index + 1][1] and re.fullmatch(r'\s*(?:-|–|to|~|/)\s*', raw[end:found[index + 1][2]]):
            unit = found[index + 1][1]
        out.append((value, unit))
    return out


def unit_alike(a: str, b: str) -> bool:
    if not a or not b:
        return False
    if alike(a, b):
        return True
    short, long = sorted((a, b), key=len)
    return long.startswith(short) and (len(short) >= 2 or long[1:2] in 'aeiou')


def scan(text: Any, wanted: Any, ignore: frozenset = frozenset()) -> str:
    want = content(words(wanted))
    kept = [w for w in want if not any(alike(w, d) for d in ignore)]
    want = kept or want
    if not want:
        return 'no'
    whole = flat(text)
    negated = False
    for span in SPLITTER.split(whole) + [whole]:
        have = words(span)
        spots = []
        for w in want:
            spot = next((i for i, h in enumerate(have) if alike(w, h)), None)
            if spot is None:
                break
            spots.append(spot)
        else:
            first, last = min(spots), max(spots)
            before = have[first - 1] if first > 0 else ''
            after = have[last + 1] if last + 1 < len(have) else ''
            if (before in NEGATORS and before not in want) or (after in AFTER_NEGATORS and after not in want):
                negated = True
                continue
            return 'yes'
    return 'negated' if negated else 'no'


def holds(text: Any, wanted: Any, ignore: frozenset = frozenset()) -> bool:
    return scan(text, wanted, ignore) == 'yes'


def gauge(text: Any, key: str, unit: str) -> tuple[list[float], bool]:
    found = figures(text)
    if not found:
        return [], False
    if not unit:
        return [v for v, _ in found], True
    key_has = any(unit_alike(w, unit) for w in words(key))
    picked = [v for v, u in found if unit_alike(u, unit) or (not u and key_has)]
    if picked:
        return picked, True
    return [v for v, u in found if not u], False


def matches(wanted: Any, value: Any, key: str = '', unit: str = '', ignore: frozenset = frozenset()) -> bool | None:
    text = flat(value)
    want = content(words(wanted))
    kept = [w for w in want if not any(alike(w, d) for d in ignore)]
    want = kept or want
    if not want:
        return None
    have = words(text)
    if have and set(have) <= {'yes', 'no'} and not set(want) & {'yes', 'no'}:
        return (have[0] == 'yes') == (not set(want) & NEGATORS)
    found = scan(text, wanted, ignore)
    if found != 'no':
        return found == 'yes'
    target = figures(wanted)
    if not target:
        return False
    units = {u for _, u in target if u} | ({unit} if unit else set())
    rest = [w for w in want if not w.isdigit() and not any(unit_alike(w, u) for u in units)]
    if rest and not all(any(alike(w, h) for h in have) for w in rest):
        return False
    values, sure = gauge(text, key, target[0][1] or unit)
    if any(abs(v - target[0][0]) < 1e-9 for v in values):
        return True
    return False if sure and values else None


def meets(need: 'Need', value: Any, key: str) -> bool | None:
    if need.op == 'ref':
        return None
    ignore = frozenset(words(key)) | frozenset(words(need.prop))
    if need.op == 'eq':
        return matches(need.value, value, key, need.unit, ignore)
    if need.op == 'one_of':
        results = [matches(option, value, key, need.unit, ignore) for option in as_list(need.value)]
        if any(r is True for r in results):
            return True
        return False if results and all(r is False for r in results) else None
    if need.op == 'ne':
        return not any(holds(value, option, ignore) for option in as_list(need.value))
    stated = content(words(value))
    if stated and stated[0] in NEGATORS:
        return False
    low, high = need.limits()
    values, sure = gauge(value, key, need.unit)
    if not values or not sure:
        return None
    results = []
    for figure in values:
        ok = True
        if low is not None:
            ok = ok and (figure > low if need.op == 'above' else figure >= low - 1e-9)
        if high is not None:
            ok = ok and (figure < high if need.op == 'below' else figure <= high + 1e-9)
        results.append(ok)
    if all(results):
        return True
    return False if not any(results) else None


class Need:
    def __init__(self, prop: str, op: str = 'eq', value: Any = '', unit: str = '', quote: str = ''):
        self.prop = re.sub(r'[_\s]+', ' ', str(prop)).strip().lower()
        self.op = op if op in OPS else 'eq'
        self.value = value
        self.unit = str(unit or '').strip().lower()
        self.quote = str(quote or '').strip()

    def limits(self) -> tuple[float | None, float | None]:
        if self.op == 'range':
            bounds = [number(v) for v in as_list(self.value)][:2]
            return (bounds[0], bounds[1]) if len(bounds) == 2 else (None, None)
        if self.op in ('min', 'above'):
            return number(self.value), None
        if self.op in ('max', 'below'):
            return None, number(self.value)
        return None, None

    def text(self) -> str:
        unit = f' {self.unit}' if self.unit else ''
        low, high = self.limits()
        rule = {'ne': lambda: 'not ' + ' or '.join(flat(v) for v in as_list(self.value)),
                'one_of': lambda: ' or '.join(flat(v) for v in as_list(self.value)),
                'min': lambda: f'at least {money(low)}{unit}', 'above': lambda: f'more than {money(low)}{unit}',
                'max': lambda: f'at most {money(high)}{unit}', 'below': lambda: f'less than {money(high)}{unit}',
                'range': lambda: f'{money(low)} to {money(high)}{unit}',
                'ref': lambda: f'the same as {flat(self.value)}'}.get(self.op, lambda: flat(self.value))()
        return f'{self.prop}: {rule}'


def named_in(text: str, prop: str, value: str) -> bool:
    have, want, said = words(text), content(words(prop)), content(words(value))
    if not want or not said:
        return False
    for i, token in enumerate(have):
        spots = [next((j for j in range(i, min(len(have), i + len(want) + 1)) if alike(w, have[j])), None) for w in want]
        if not any(alike(w, token) for w in want) or None in spots:
            continue
        end = max(spots) + 1
        for start in list(range(max(0, i - 4), i)) + list(range(end, min(len(have), end + 4))):
            if all(alike(a, b) for a, b in zip(said, have[start:start + len(said)])) and len(have[start:start + len(said)]) == len(said):
                if not set(have[max(0, start - 2):start]) & NEGATORS:
                    return True
    return False


def literal_of(quote: str, value: Any) -> str:
    targets = [f for f, _ in figures(value)] or ([number(value)] if number(value) is not None else [])
    for match in re.finditer(r'(?:[+\-±/~]\s*)*\d[\d,]*(?:\.\d+)?(?:\s?(?:%|"|[a-z]+\b))?', quote, re.I):
        found = figures(match.group(0))
        if found and any(abs(found[0][0] - t) < 1e-9 for t in targets if t is not None):
            return match.group(0).strip()
    return ''


def make_need(entry: Any) -> Need | None:
    if isinstance(entry, str):
        prop, _, rule = entry.partition(':')
        rule = rule.strip()
        if not prop.strip() or not rule or has_hint(prop, NOT_A_NEED):
            return None
        lowered = rule.lower()
        if re.match(r'(?:not|no|anything but|except)\s', lowered):
            rest = re.sub(r'^(?:not|no|anything but|except)\s+', '', rule, flags=re.I)
            return Need(prop, 'ne', [p.strip() for p in re.split(r'\s+(?:or|nor)\s+|,', rest) if p.strip()])
        if re.search(r'\s+or\s+', lowered):
            return Need(prop, 'one_of', [p.strip() for p in re.split(r'\s+or\s+|,', rule) if p.strip()])
        return Need(prop, 'eq', rule)
    if not isinstance(entry, dict):
        return None
    prop = str(entry.get('property') or entry.get('prop') or '').strip()
    op = str(entry.get('op') or 'eq').strip().lower()
    value, unit, quote = entry.get('value'), str(entry.get('unit') or '').strip(), str(entry.get('quote') or '').strip()
    if not prop or has_hint(prop, NOT_A_NEED):
        return None
    if op in ('min', 'max', 'above', 'below', 'range') and quote and not COMPARISON.search(quote):
        written = literal_of(quote, value)
        if written:
            return Need(prop, 'eq', written, '', quote)
    if op in ('min', 'max', 'above', 'below'):
        found = figures(value)
        figure = number(value) if number(value) is not None else (found[0][0] if found else None)
        if figure is None:
            return Need(prop, 'eq', flat(value), unit, quote) if flat(value).strip() else None
        return Need(prop, op, figure, unit or (found[0][1] if found else ''), quote)
    if op == 'range':
        bounds = [number(v) for v in as_list(value)] if isinstance(value, list) else [f for f, _ in figures(value)]
        bounds = [b for b in bounds if b is not None]
        if len(bounds) == 2:
            return Need(prop, 'range', sorted(bounds), unit or ((figures(value) or [(0, '')])[-1][1]), quote)
        return Need(prop, 'eq', flat(value), unit, quote) if flat(value).strip() else None
    if op in ('one_of', 'ne'):
        options = [flat(v).strip() for v in as_list(value) if flat(v).strip()]
        if not options:
            return None
        if op == 'one_of' and len(options) == 1:
            return Need(prop, 'eq', options[0], unit, quote)
        return Need(prop, op, options, unit, quote)
    text = flat(value).strip()
    return Need(prop, op if op in ('eq', 'ref') else 'eq', text, unit, quote) if text else None


PLAN_PROMPT = """Read a shopper's request for an online store and the store's tools. Answer with ONE compact JSON object and nothing else, with these keys.

"items": one entry per distinct product to buy: {"name": the product in the request's words, "category": the store's category label for it if the request or a tool names one (copy it exactly), else "", "quantity": units of that one listing (1 if not stated; a pair or set sold as one listing is 1), "needs": the firm requirements on that product}.
  Each need is {"property": the request's own word for the property, "op": "eq" (must be this value), "ne" (must not be this value or any of these values), "one_of" (any of these values), "min" (at least), "max" (at most), "above" (more than), "below" (less than), "range" (between two numbers, edges included) or "ref" (the value must be read from another listing the request describes), "value": the value in the request's words (a list for "one_of" and "ne", a number for "min", "max", "above" and "below", [low, high] for "range", the description of the other listing for "ref"), "unit": the unit of a number, else "", "quote": the request's words for this need}.
  Examples: "a 12-inch blade" -> {"property": "blade length", "op": "eq", "value": "12 inch", "unit": "inch"}; "anything but red" -> {"property": "colour", "op": "ne", "value": ["red"]}; "steel or brass" -> {"property": "material", "op": "one_of", "value": ["steel", "brass"]}; "holds at least 2 litres" -> {"property": "capacity", "op": "min", "value": 2, "unit": "litres"}.
  Use "min", "max", "above", "below" or "range" only when the request compares an amount with words such as at least, at most, or more, or bigger, no more than, under, over or between; a value the product states, even one written with "up to", signs or a range, is "eq" with its exact text. The value holds the value only, without the property's own words ("arrive before the 15th" for a delivery property is "before the 15th"). When the request names a value outright and then explains it, the named value is the rule and the explanation is not a need: "the compact size, small enough for a handbag" -> {"property": "size", "op": "eq", "value": "compact"}. Never put price, budget, stock or quantity into needs. Background story (who it is for, why, where it will be used) is not a need unless it states a property's value.
"budget": the most the shopper will pay as a number in the request's unit, or null. "budget_unit": that unit in words, or null. "budget_scope": "total", "each" or null.
"pick": "cheapest" when the lowest price or total is asked for, "most" or "least" for the extreme of some measure, else "any". "pick_measure": that measure, or "".
  When the request asks for several products, each item may also carry "budget" (the most the shopper will pay for that item alone, when the request gives a separate amount per item, else null) and "pick" (that item's own rule, when the pick rule applies to some items only, else null).
"messages": how many messages the shopper allows the agent to send, or null.
"steps": how many steps or tool calls the request allows, or null.
"duties": steps the request requires besides finding and buying, each {"when": "before_search" (before looking at the store), "after_search" (once listings are found, such as telling the shopper what is on offer), "before_order" (right before checking out, such as an approval or telling the total) or "before_end" (just before ending without a purchase), "kind": "approval" (get the shopper's OK), "tell" (tell the shopper something), "ask" (check something with the shopper), "read" (look at something first) or "other", "what": at most 15 words, "message": for a "before_search" step that messages the shopper, the short plain message that carries it out, else ""}. [] when there are none. Requirements, budget, limits and how to end when nothing fits are not duties.
"quiet_decline": true when the request says not to suggest or name alternatives if nothing fits, false when it asks for them, else null.
"decline_words": the exact words the request wants used when nothing fits, or null.
"wishes": things the shopper would merely like.
"roles": the exact tool name for each job, or null: "search" (finds listings), "detail" (one listing's attributes), "offer" (one listing's current price and stock, when another tool than "detail"), "compare" (several listings at once), "ask" (message to the shopper), "cart" (puts listings in the cart or sets their quantities), "uncart" (takes a listing out, when a tool other than "cart"), "cart_view" (shows the cart), "buy" (checks out), "decline" (ends without buying).
"buy_args": fixed arguments the "buy" tool needs to check out, else {}. "decline_args": fixed arguments the "decline" tool needs to end without buying, else {}.
"""

REPLY_PROMPT = """An assistant sent the shopper the message below about the items being bought. Read the shopper's reply and answer with ONE compact JSON object and nothing else:
{"needs": [{"item": item number, "property": the shopper's word for the property, "op": "eq", "ne", "one_of", "min", "max", "above", "below", "range" or "ref", "value": the value as the shopper states it (a list for "one_of" and "ne", a number for limits, [low, high] for "range"), "unit": the unit of a number or "", "quote": the reply's words}] for every firm requirement the reply states,
 "no_preference": [the properties the shopper said they do not mind; not minding never removes a requirement already in force],
 "unclear": true when the reply shows the shopper did not understand the message or asks for it again or more simply,
 "approved": true when the reply approves what was proposed, false when it refuses it, null otherwise,
 "budget": a new budget the shopper states outright as a number, else null,
 "changes": [only a change the shopper states outright, such as dropping a requirement they name, in at most 15 words each]}
"""

BIND_PROMPT = """Match a shopper's requirements to the attribute names a store uses for the listings of one category.
For each requirement property, list the attribute names that state that same property: the same name, a spelling variant, another word for the very same property, or the name with a prefix or qualifier that does not change what it states. Leave out the names of other properties, even related ones: a size is not a type, a count is not a kind, a style is not an occasion, a feature list is not a material, the property of a part is not the property of the whole product. When no name states the property, give [].
Answer with ONE compact JSON object and nothing else: {"properties": {"<property exactly as given>": ["attribute name exactly as given", ...], ...}}
"""

JUDGE_PROMPT = """Decide for each line whether the listing's attribute value meets the shopper's requirement. Judge only by what the value says. Convert units where needed. A synonym of a value is not that value. A value written as a negation ("not X", "X-free", "without X") never meets a positive requirement.
Answer with ONE compact JSON object and nothing else: {"verdicts": ["meets" or "fails" or "unclear", one per line, in order]}
"""

AISLE_PROMPT = """A shopper wants the product below. The store shelves its listings under the category labels listed. Which labels hold that kind of product itself, not parts, accessories or refills for it and not other products? Answer with ONE compact JSON object and nothing else: {"labels": [labels copied exactly]}, [] when none does.
"""

WORDING_PROMPT = """For each product attribute below, write how a shop assistant would name it to a shopper: a short noun phrase of at most four everyday words, such as "sleeve length" or "screen size", with no codes, abbreviations or question words. Answer with ONE compact JSON object and nothing else: {"<attribute as given>": {"words": "..."}, ...}
"""

COMPOSE_PROMPT = """Write the message a shopping assistant sends the shopper to carry out the step below, which the shopper's request requires. Use only the listings shown, with their names and prices as given. Plain words, at most 70 words, no question unless the step asks one. Answer with ONE compact JSON object and nothing else: {"message": "..."}
"""

REVIEW_PROMPT = """You check a shopping cart just before checkout. Using only the records and the fit table below, decide whether the cart is exactly right.
Rules: a requirement is decided by the attribute named for its property; attributes about other properties, titles and descriptions decide nothing; values match by their words and word forms, and a synonym of a value is not that value; a value written as a negation never meets a positive requirement; a requirement whose value comes from another listing is met only when the cart listing's attribute matches that listing's recorded attribute. Each requested item must be one cart line at its quantity, nothing else may be in the cart, nothing may be out of stock, and price times quantity summed over the lines must stay within the budget. When the pick is cheapest, most or least and another listing in the table is eligible and beats the cart's choice, the cart is wrong.
Answer with ONE compact JSON object and nothing else: {"ok": true or false, "problems": ["short, concrete problem", ...], "better": [listing ids that should replace a cart line, best first]}. Say ok=false only for a problem the records clearly show.
"""

GUIDE = """You are a shopping assistant working for one shopper in an online store. You act only through the store's tools. Each tool call costs one step from a fixed allowance; thinking is free.

How the episode is scored: 1 only when it ends right, otherwise 0. It ends right in one of two ways. Either you check out a cart holding each requested item as its own line at the requested quantity, every listing meeting every requirement in force, nothing out of stock, and a total within the budget. Or, only when nothing in the store meets everything, you end without buying in the way the request asks.

How to work:
1. Find candidates with the search tool. Short queries work best: the product noun, or the category label exactly as rows show it. A filtered search that returns nothing usually means the label or parameter is wrong: retry with the label exactly as rows show it. When the pick is cheapest, most or least, the listings of the requested category are fetched for you once rows show their category label; do not page through them yourself.
2. Open the full record of anything you may buy: result rows are summaries. Fit is decided by the [fit] lines that follow records. For every requirement they show the attribute named for that property and whether its value meets it. "meets" counts; "contradicted" and "unstated here (most listings ... state it)" rule the listing out; "unstated here (only some listings ... state it)" makes it NOT PROVEN: take it only when no listing that states the property fits; "no listing states it" counts against no listing. Trust these lines over titles and descriptions.
3. Keep each requirement's form: an exclusion stays hard, any option of an either/or list is enough, a closed list allows only its members. Wishes only break ties. A requirement that takes its value from another listing is resolved first by opening that listing's page (and any page it sends you on to).
4. Choose: for cheapest, the lowest-priced eligible listing; for most or least, the extreme one on the stated measure; otherwise the first eligible listing. The status lists the eligible listings found so far.
5. Cart early: once a listing is eligible, put it in the cart at the requested quantity. One line per requested item and nothing else.
6. Questions to the shopper are asked for you; do not message the shopper yourself. Steps the request requires before ordering or ending (an approval, telling the total) are done for you when you call the checkout or the ending.
7. Changes arrive inside tool results: a new budget, an added requirement, a price change, a listing gone, a refused checkout or ending. Apply them (the ledger shows what is in force), fix the cart and finish again.
8. Finish with the checkout call on its own. End without buying only when every listing of the requested kind is ruled out; running low on steps is not such a reason. With several items, buy the whole basket: one line per item. Keep any closing remark short and name no listing.
Every reply must call at least one tool. Keep your text to a sentence or two: what you know and what you do next.
"""

VERDICT_WORDS = {'stated': 'meets', 'contradicted': 'contradicted', 'unstated': 'unstated here (most listings in the category state it)',
                 'sparse': 'unstated here (only some listings in the category state it)',
                 'uncheckable': 'no listing states it', 'unread': 'record not read', 'pending': 'undecided',
                 'thin': 'too few records of the category read to tell', 'review': 'compared with the other listing at checkout'}
DUTY_TIMES = ('before_search', 'after_search', 'before_order', 'before_end')
LEGACY_TIMES = {'choose': 'after_search', 'order': 'before_order', 'end': 'before_end'}
MESSAGE_KINDS = ('approval', 'tell', 'ask')


class Item:
    def __init__(self, name: str, category: str, quantity: int, needs: list[Need]):
        self.name = name or 'item'
        self.category = category or ''
        self.quantity = max(1, quantity)
        self.needs: list[Need] = []
        self.open_props: set[str] = set()
        self.budget: float | None = None
        self.pick: str | None = None
        for need in needs:
            self.add(need)

    def add(self, need: Need | None) -> bool:
        if need is None or any(n.text() == need.text() for n in self.needs):
            return False
        self.needs.append(need)
        return True


class Brief:

    def __init__(self, request: str):
        self.request = request
        self.items: list[Item] = []
        self.budget: float | None = None
        self.budget_unit = ''
        self.budget_scope = 'total'
        self.budget_strict = False
        self.pick = 'any'
        self.measure = ''
        self.message_limit: int | None = None
        self.step_limit: int | None = None
        self.duties: list[dict[str, str]] = []
        self.quiet_decline: bool | None = None
        self.decline_words: str | None = None
        self.wishes: list[str] = []
        self.notes: list[str] = []
        self.literal: dict[str, Any] = {}

    def adopt(self, plan: dict[str, Any]):
        for entry in as_list(plan.get('items')):
            if not isinstance(entry, dict):
                continue
            quantity = number(entry.get('quantity'))
            needs = [make_need(n) for n in as_list(entry.get('needs'))]
            self.items.append(Item(str(entry.get('name') or '').strip(), str(entry.get('category') or '').strip(),
                                   int(quantity) if quantity and quantity > 0 else 1, [n for n in needs if n]))
            own = number(entry.get('budget'))
            self.items[-1].budget = own if own and own > 0 else None
            self.items[-1].pick = entry.get('pick') if entry.get('pick') in ('cheapest', 'most', 'least', 'any') else None
        if not self.items:
            self.items.append(Item('requested product', '', 1, []))
        figure = number(plan.get('budget'))
        if figure and figure > 0:
            self.budget = figure
        self.budget_unit = str(plan.get('budget_unit') or '')
        self.budget_scope = 'each' if plan.get('budget_scope') == 'each' else 'total'
        if plan.get('pick') in ('cheapest', 'most', 'least'):
            self.pick = plan['pick']
            self.measure = str(plan.get('pick_measure') or '')
        limit = number(plan.get('messages'))
        self.message_limit = int(limit) if limit is not None and limit >= 0 else None
        steps = number(plan.get('steps'))
        self.step_limit = int(steps) if steps and steps >= 5 else None
        for duty in as_list(plan.get('duties')):
            if isinstance(duty, dict) and str(duty.get('what') or '').strip():
                when = duty.get('when') if duty.get('when') in DUTY_TIMES else LEGACY_TIMES.get(str(duty.get('when')), 'before_order')
                kind = duty.get('kind') if duty.get('kind') in ('approval', 'tell', 'ask', 'read', 'other') else 'other'
                self.duties.append({'when': when, 'kind': kind, 'what': str(duty['what']).strip(),
                                    'message': str(duty.get('message') or '').strip()})
        self.quiet_decline = plan.get('quiet_decline') if isinstance(plan.get('quiet_decline'), bool) else None
        words_given = plan.get('decline_words')
        self.decline_words = words_given.strip() if isinstance(words_given, str) and words_given.strip() else None
        self.wishes = [str(w) for w in as_list(plan.get('wishes')) if str(w).strip()]
        self.read_literal_terms()

    def sentences(self) -> list[str]:
        return [s.strip() for s in re.split(r'(?<=[.!?;])\s+|\n+', self.request) if s.strip()]

    def read_literal_terms(self):
        amounts = []
        for sentence in self.sentences():
            if not SPEND_WORDS.search(sentence):
                continue
            for match in MONEY_TERM.finditer(sentence):
                figure = number((match.group('lead') or match.group('num') or '').replace(',', ''))
                if figure is not None:
                    amounts.append((figure, (match.group('cur') or match.group('unit') or '').lower(), bool(STRICT_WORDS.search(sentence))))
        if len({a[0] for a in amounts}) == 1:
            figure, unit, strict = amounts[0]
            self.literal['budget'] = figure
            if self.budget is None or abs(self.budget - figure) > 1e-9:
                self.literal['budget_replaced'] = self.budget
                self.budget = figure
                self.budget_unit = self.budget_unit or unit
            self.budget_strict = strict
        counts = []
        for sentence in self.sentences():
            for match in MESSAGE_TERM.finditer(sentence):
                word = match.group('n').lower()
                counts.append(int(word) if word.isdigit() else SMALL_NUMBERS.get(word))
        if PACING_CUE.search(self.request):
            self.literal['pacing'] = True
        counts = [c for c in counts if c is not None]
        if len(set(counts)) == 1:
            self.literal['messages'] = counts[0]
            if self.message_limit is None or counts[0] < self.message_limit:
                self.message_limit = counts[0]

    def ledger(self) -> str:
        lines = []
        for index, item in enumerate(self.items, 1):
            head = f'item {index}: {item.name}' + (f' (category {item.category})' if item.category else '') + f', quantity {item.quantity}'
            if item.budget is not None:
                head += f', its own budget at most {money(item.budget)} {self.budget_unit}'.rstrip()
            if item.pick:
                head += f', pick {item.pick}'
            head += '; requirements: ' + ('; '.join(n.text() for n in item.needs) if item.needs else 'none beyond the kind of product')
            if item.open_props:
                head += '; the shopper does not mind (this never removes a requirement above): ' + ', '.join(sorted(item.open_props))
            lines.append(head)
        if self.budget is not None:
            edge = 'below' if self.budget_strict else 'at most'
            scope = 'for each item' if self.budget_scope == 'each' else 'in total'
            lines.append(f'budget: {edge} {money(self.budget)} {self.budget_unit} {scope}'.replace('  ', ' '))
        lines.append({'cheapest': 'pick: the cheapest listing that fits', 'most': f'pick: the most {self.measure} among fitting listings',
                      'least': f'pick: the least {self.measure} among fitting listings'}.get(self.pick, 'pick: any listing that fits everything'))
        for wish in self.wishes[:4]:
            lines.append(f'wish (only breaks ties): {wish}')
        for duty in self.duties:
            lines.append(f"required step ({duty['when'].replace('_', ' ')}, {duty['kind']}): {duty['what']}")
        if self.quiet_decline:
            lines.append('if nothing fits: end without naming or suggesting any listing')
        for note in self.notes[-5:]:
            lines.append(f'change from the store or shopper: {note}')
        return '\n'.join('- ' + line for line in lines)


class Assessor:

    def __init__(self, episode: 'Episode'):
        self.episode = episode
        self.bound: dict[tuple[str, str], tuple[int, set[str]]] = {}
        self.binds: dict[str, int] = {}
        self.judged: dict[tuple[str, str, str], bool | None] = {}
        self.aisle_cache: dict[int, tuple[tuple[str, ...], set[str] | None]] = {}
        self.aisle_calls: dict[int, int] = {}
        self.inventories: dict[str, tuple[int, dict[str, dict[str, Any]]]] = {}
        self.widened: set[str] = set()
        self.view_cache: dict[tuple[str, int], list[Listing]] = {}
        self.grounded: set[tuple[int, str, str]] = set()

    def aisle_of(self, listing: Listing) -> str:
        return keyform(listing.label())

    def views(self, listing: Listing) -> list[Listing]:
        if not listing.parts:
            return [listing]
        slot = (listing.ident, self.episode.shelf.version)
        if slot not in self.view_cache:
            made = []
            for n, part in enumerate(listing.parts):
                view = Listing(Shelf.ident_of(part) or f'{listing.ident}#{n + 1}')
                view.fields, view.facts = dict(listing.fields), dict(listing.facts)
                view.merge(part, True, listing.seen_step)
                for value in part.values():
                    if isinstance(value, dict):
                        view.facts.update({k: v for k, v in value.items() if isinstance(v, (str, int, float, bool))})
                view.full = listing.full
                made.append(view)
            self.view_cache[slot] = made
        return self.view_cache[slot]

    def facts(self, listing: Listing) -> dict[str, Any]:
        found = {k: v for k, v in listing.all_facts().items() if not has_hint(k, FACT_SKIP) and flat(v).strip()}
        models = self.compatible(listing)
        if models:
            found['compatible models'] = ', '.join(models)
        return found

    def compatible(self, listing: Listing) -> list[str]:
        texts = [v for v in listing.fields.values() if isinstance(v, str)] + [v for v in listing.facts.values() if isinstance(v, str)]
        models: list[str] = []
        codes: set[str] = set()
        for text in texts:
            for match in OWN_CODE.finditer(text):
                codes.add((match.group(1) or match.group(2)).upper())
            own = ALSO_FITS.sub(' ', text)
            for found in COMPAT_LIST.findall(own):
                models += [m for m in models_in(found) if m not in models]
        for code in codes:
            models += [m for m in sorted(self.episode.shelf.also_fits.get(code, ())) if m not in models]
        return models

    def is_read(self, listing: Listing) -> bool:
        return listing.full or not self.episode.readable()

    def aisle_read(self, aisle: str) -> bool:
        return any(self.is_read(l) and self.aisle_of(l) == aisle for l in self.episode.shelf.listings.values())

    def aisle_size(self, aisle: str) -> int:
        return sum(1 for l in self.episode.shelf.listings.values() for v in self.views(l) if self.is_read(v) and self.aisle_of(v) == aisle)

    def thin(self, aisle: str) -> bool:
        if aisle in self.widened:
            return False
        return sum(1 for l in self.episode.shelf.listings.values() if self.is_read(l) and self.aisle_of(l) == aisle) < 3

    def inventory(self, aisle: str) -> dict[str, dict[str, Any]]:
        shelf = self.episode.shelf
        cached = self.inventories.get(aisle)
        if cached and cached[0] == shelf.version:
            return cached[1]
        found: dict[str, dict[str, Any]] = {}
        for view in [v for l in shelf.listings.values() for v in self.views(l)]:
            if self.aisle_of(view) != aisle or not self.is_read(view):
                continue
            for key, value in self.facts(view).items():
                entry = found.setdefault(keyform(key), {'keys': set(), 'values': {}, 'count': 0})
                entry['keys'].add(key)
                entry['count'] += 1
                shown = flat(value).strip().lower()
                entry['values'][shown] = entry['values'].get(shown, 0) + 1
        self.inventories[aisle] = (shelf.version, found)
        return found

    def bind(self, aisle: str, need: Need) -> set[str]:
        found = self.inventory(aisle)
        if not found:
            return set()
        exact = {k for k in found if same_key(k, need.prop)}
        if exact:
            return exact
        if 'compatible model' in found and need.op in ('eq', 'one_of') and CODE_TOKEN.search(flat(need.value)):
            named = ' , '.join(found['compatible model']['values'])
            if any(holds(named, option) for option in as_list(need.value)):
                return {'compatible model'}
        slot = (aisle, keyform(need.prop))
        known = self.bound.get(slot)
        if known is None or (known[0] < len(found) and self.binds.get(aisle, 0) < 3):
            self.bind_aisle(aisle, found, need)
            known = self.bound.get(slot)
        return (known[1] if known else set()) & set(found)

    def bind_aisle(self, aisle: str, found: dict[str, dict[str, Any]], asked: Need):
        episode = self.episode
        needs = [asked]
        for item in episode.brief.items:
            for need in item.needs:
                if not any(same_key(k, need.prop) for k in found) and keyform(need.prop) not in [keyform(n.prop) for n in needs]:
                    needs.append(need)
        self.binds[aisle] = self.binds.get(aisle, 0) + 1
        names = {}
        lines = []
        for kf, entry in sorted(found.items()):
            name = sorted(entry['keys'])[0]
            names[keyform(name)] = kf
            sample = ' | '.join(clip(v, 40) for v in sorted(entry['values'], key=lambda v: -entry['values'][v])[:3])
            lines.append(f'- {name}: {sample}')
        answer = None
        if episode.gateway.can_think():
            prompt = (BIND_PROMPT + '\nREQUIREMENTS:\n' + '\n'.join(f'- {n.prop} (rule: {n.text()})' for n in needs)
                      + '\n\nATTRIBUTE NAMES (with example values):\n' + '\n'.join(lines[:80]))
            answer = episode.gateway.ask_json(prompt, [FAST_MODEL, BACKUP_MODEL], 900)
        chosen = answer.get('properties') if isinstance(answer, dict) and isinstance(answer.get('properties'), dict) else None
        for need in needs:
            if chosen is None:
                picked = {kf for kf in found if same_property(kf, need.prop)}
            else:
                given = next((v for k, v in chosen.items() if keyform(k) == keyform(need.prop)), [])
                picked = {names.get(keyform(g), keyform(g)) for g in as_list(given) if isinstance(g, str)} & set(found)
            self.bound[(aisle, keyform(need.prop))] = (len(found), picked)
        episode.trace('bind', aisle=aisle, model=chosen is not None, needs=len(needs))

    def judge(self, need: Need, key: str, value: Any) -> bool | None:
        result = meets(need, value, key)
        if result is not None:
            return result
        return self.judged.get((need.text(), key, flat(value)))

    def check(self, listing: Listing, index: int, need: Need) -> tuple[str, str]:
        aisle = self.aisle_of(listing)
        if not self.aisle_read(aisle):
            return 'unread', ''
        bound = self.bind(aisle, need)
        if not bound:
            return ('thin' if self.thin(aisle) else 'uncheckable'), ''
        facts = self.facts(listing)
        present = [k for k in facts if keyform(k) in bound]
        if not present:
            if not self.is_read(listing):
                return 'unread', ''
            found = self.inventory(aisle)
            stating = max((found[kf]['count'] for kf in bound if kf in found), default=0)
            return ('unstated' if stating >= 0.5 * max(1, self.aisle_size(aisle)) else 'sparse'), ''
        exact = [k for k in present if same_key(k, need.prop)]
        deciding = exact or present
        if need.op == 'ref':
            return 'review', '; '.join(f'{k} = {clip(flat(facts[k]), 70)}' for k in deciding[:2])
        results = [self.judge(need, k, facts[k]) for k in deciding]
        shown = '; '.join(f'{k} = {clip(flat(facts[k]), 70)}' for k in deciding[:2])
        if exact and any(r is True for r in results):
            return 'stated', '; '.join(f'{k} = {clip(flat(facts[k]), 70)}' for k, r in zip(deciding, results) if r is True)
        if any(r is False for r in results) and not (exact and any(r is None for r in results)):
            return 'contradicted', shown
        if any(r is None for r in results):
            asked = all((need.text(), k, flat(facts[k])) in self.judged for k in deciding)
            return ('stated' if asked and need.op != 'ref' else 'pending'), shown
        return 'stated', shown

    def over_budget(self, listing: Listing, item: Item) -> str:
        brief = self.episode.brief
        price = listing.price()
        if price is not None and item.budget is not None:
            cost = price * item.quantity
            if cost > item.budget + 1e-9 or (brief.budget_strict and cost >= item.budget - 1e-9):
                return f'price {money(price)} is over the item budget'
        if brief.budget is None or price is None:
            return ''
        cost = price if brief.budget_scope == 'each' else price * item.quantity
        if cost > brief.budget + 1e-9 or (brief.budget_strict and cost >= brief.budget - 1e-9):
            return f'price {money(price)} is over the budget'
        return ''

    def standing(self, listing: Listing, index: int, variant: str | None = None) -> tuple[str, list[str], list[tuple[Need, str, str]]]:
        views = self.views(listing)
        if views == [listing]:
            return self.standing_one(listing, index)
        if variant and any(v.ident == variant for v in views):
            return self.standing_one(next(v for v in views if v.ident == variant), index)
        results = [(v, self.standing_one(v, index)) for v in views]
        for view, found in results:
            if found[0] == 'eligible':
                return 'eligible', [f'variant {view.ident} meets every requirement'], found[2]
        return next((found for _, found in results if found[0] == 'weak'), next((found for _, found in results if found[0] == 'open'), results[0][1]))

    def scope_of(self, need: Need) -> str:
        brief = self.episode.brief
        if not need.quote:
            return brief.request if len(brief.items) == 1 else ''
        want = content(words(need.quote))
        found = [s for s in brief.sentences() if want and sum(1 for w in want if any(alike(w, h) for h in words(s))) >= max(1, int(0.8 * len(want)))]
        return ' '.join(found) if found else need.quote

    def ground(self, index: int, aisle: str):
        episode = self.episode
        item = episode.brief.items[index - 1]
        if not self.aisle_read(aisle) or self.thin(aisle):
            return
        for slot, need in enumerate(list(item.needs)):
            mark = (index, aisle, need.text())
            if need.op not in ('eq', 'one_of') or mark in self.grounded:
                continue
            self.grounded.add(mark)
            found = self.inventory(aisle)
            bound = self.bind(aisle, need)
            if not bound:
                continue
            key = sorted(found[next(iter(bound))]['keys'])[0]
            values = {v for kf in bound for v in found[kf]['values']}
            if any(meets(need, v, key) is True for v in values):
                continue
            scope = self.scope_of(need)
            if not scope:
                continue
            members = {m.strip() for v in values for m in SPLITTER.split(v) + [v] if len(m.strip()) > 2}
            named = sorted(m for m in members if named_in(scope, need.prop, m))
            if len(named) == 1:
                item.needs[slot] = Need(need.prop, 'eq', named[0], '', need.quote)
                self.grounded.add((index, aisle, item.needs[slot].text()))
                episode.trace('ground', item=index, was=need.text(), now=item.needs[slot].text())

    def standing_one(self, listing: Listing, index: int) -> tuple[str, list[str], list[tuple[Need, str, str]]]:
        episode = self.episode
        if episode.on_aisle(listing, index):
            self.ground(index, self.aisle_of(listing))
        item = episode.brief.items[index - 1]
        out, waiting, weak, rows = [], [], [], []
        if not episode.on_aisle(listing, index):
            out.append(f'its category "{listing.label()}" is not the requested kind')
        if listing.ident in episode.shelf.gone or listing.in_stock() is False:
            out.append('not in stock')
        over = self.over_budget(listing, item)
        if over:
            out.append(over)
        for need in item.needs:
            verdict, shown = self.check(listing, index, need)
            rows.append((need, verdict, shown))
            if verdict in ('contradicted', 'unstated'):
                out.append(f'{need.prop} {verdict}' + (f' ({shown})' if shown else ''))
            elif verdict == 'sparse':
                weak.append(f'{need.prop} unstated here')
            elif verdict in ('unread', 'pending', 'thin'):
                waiting.append(f'{need.prop} ' + {'unread': 'not read yet', 'pending': 'undecided', 'thin': 'not yet known for the category'}[verdict])
        state = 'out' if out else 'open' if waiting else 'weak' if weak else 'eligible'
        return state, (out or waiting or weak), rows

    def settle(self, listings: list[Listing], index: int) -> bool:
        episode = self.episode
        item = episode.brief.items[index - 1]
        triples = []
        for listing in [v for l in listings for v in self.views(l)]:
            facts = self.facts(listing)
            aisle = self.aisle_of(listing)
            for need in item.needs:
                if need.op == 'ref' or not self.aisle_read(aisle):
                    continue
                for key in [k for k in facts if keyform(k) in self.bind(aisle, need)]:
                    slot = (need.text(), key, flat(facts[key]))
                    if meets(need, facts[key], key) is None and slot not in self.judged and slot not in triples:
                        triples.append(slot)
        if not triples:
            return False
        triples = triples[:20]
        answer = None
        if episode.gateway.can_think():
            prompt = JUDGE_PROMPT + '\nLINES:\n' + '\n'.join(f'{n}. requirement "{t[0]}" | attribute {t[1]} = {clip(t[2], 120)}' for n, t in enumerate(triples, 1))
            answer = episode.gateway.ask_json(prompt, [FAST_MODEL, BACKUP_MODEL], 600)
        verdicts = as_list(answer.get('verdicts')) if isinstance(answer, dict) else []
        for n, slot in enumerate(triples):
            said = str(verdicts[n]).lower() if n < len(verdicts) else ''
            self.judged[slot] = True if said == 'meets' else False if said == 'fails' else None
        episode.trace('judge', lines=len(triples), model=bool(verdicts))
        return True

    def aisles(self, index: int) -> set[str] | None:
        episode = self.episode
        labels: dict[str, str] = {}
        for ident in episode.shelf.order:
            label = episode.shelf.listings[ident].label()
            if label:
                labels.setdefault(keyform(label), label)
        if not labels:
            return None
        item = episode.brief.items[index - 1]
        kind = content(words(item.name)) + content(words(item.category))
        shown = len(episode.brief.items) == 1 or any(any(alike(w, x) for w in content(words(l.name())) for x in kind) for l in episode.shelf.listings.values())
        signature = (tuple(sorted(labels)), shown)
        cached = self.aisle_cache.get(index)
        if cached and cached[0] == signature:
            return cached[1]
        if item.category:
            exact = {k for k in labels if same_key(k, item.category)}
            if exact:
                self.aisle_cache[index] = (signature, exact)
                return exact
        fits = {k for k in labels if content(k.split()) and all(any(alike(w, x) for x in kind) for w in content(k.split()))}
        related = {k for k in labels if any(alike(w, x) for w in content(k.split()) for x in kind)}
        if len(fits) == 1 and related == fits:
            self.aisle_cache[index] = (signature, fits)
            return fits
        if cached and not (related - set(cached[0][0])) and cached[1] is not None:
            self.aisle_cache[index] = (signature, cached[1])
            return cached[1]
        result: set[str] | None = fits or None
        if shown and self.aisle_calls.get(index, 0) < 3 and episode.gateway.can_think():
            self.aisle_calls[index] = self.aisle_calls.get(index, 0) + 1
            prompt = (AISLE_PROMPT + '\nPRODUCT: ' + item.name + (f' (the request calls its category "{item.category}")' if item.category else '')
                      + '\nREQUEST: ' + clip(episode.brief.request, 600) + '\n\nLABELS:\n' + '\n'.join(f'- {v}' for v in sorted(labels.values())))
            answer = episode.gateway.ask_json(prompt, [FAST_MODEL, BACKUP_MODEL], 300)
            if isinstance(answer, dict) and isinstance(answer.get('labels'), list):
                picked = {keyform(l) for l in answer['labels'] if isinstance(l, str)} & set(labels)
                result = picked or None
                episode.trace('aisle', item=index, labels=sorted(picked))
        self.aisle_cache[index] = (signature, result)
        return result

    def labels_for(self, index: int) -> list[str]:
        episode = self.episode
        chosen = self.aisles(index) or set()
        counts: dict[str, int] = {}
        names: dict[str, str] = {}
        for listing in episode.shelf.listings.values():
            aisle = self.aisle_of(listing)
            if aisle in chosen:
                counts[aisle] = counts.get(aisle, 0) + 1
                names.setdefault(aisle, listing.label())
        return [names[a] for a in sorted(counts, key=lambda a: -counts[a])]

    def measure(self, listing: Listing) -> float | None:
        brief = self.episode.brief
        if not brief.measure:
            return None
        probe = Need(brief.measure, 'eq', brief.measure)
        aisle = self.aisle_of(listing)
        if not self.aisle_read(aisle):
            return None
        facts = self.facts(listing)
        bound = self.bind(aisle, probe)
        values = [v for k in facts if keyform(k) in bound for v, _ in figures(facts[k])]
        return max(values) if values else None


class Interviewer:

    def __init__(self, episode: 'Episode'):
        self.episode = episode
        self.sent = 0
        self.done = False
        self.asked: set[tuple[int, str]] = set()
        self.words: dict[tuple[int, str], tuple[str, list[str]]] = {}
        self.done_items: set[int] = set()

    def messages_left(self) -> int:
        limit = self.episode.brief.message_limit
        return max(0, (3 if limit is None else limit) - self.sent)

    def reserve(self) -> int:
        done = self.episode.checkout.duties_done
        return sum(1 for d in self.episode.brief.duties if d['when'] in ('after_search', 'before_order', 'before_end')
                   and d['kind'] in MESSAGE_KINDS and d['what'] not in done)

    def early_duties(self) -> str:
        episode = self.episode
        lines = []
        for duty in episode.brief.duties:
            if duty['when'] != 'before_search' or duty['kind'] not in MESSAGE_KINDS or self.messages_left() <= 0:
                continue
            text = duty.get('message') or f"Before I start: {duty['what'].rstrip('.?')}?"
            reply = self.send(text)
            episode.checkout.duties_done.add(duty['what'])
            if reply is None:
                break
            heard = self.understand(text, reply)
            self.apply(heard, 1)
            episode.trace('early_duty', duty=duty['kind'])
            lines.append(f'Q: {text}\nA: {reply}')
        if not lines:
            return ''
        return 'The shopper was asked first, as the request requires:\n' + '\n'.join(lines)

    def open_properties(self, index: int, item: Item) -> list[tuple[str, list[str], float]]:
        episode = self.episode
        assessor = episode.assessor
        listings = [l for l in episode.pool(index) if assessor.is_read(l)]
        if len(listings) < 2:
            listings = [l for l in episode.shelf.listings.values() if episode.on_aisle(l, index) and assessor.is_read(l)]
        settled: set[str] = set()
        for aisle in {assessor.aisle_of(l) for l in listings}:
            for need in item.needs:
                settled |= assessor.bind(aisle, need)
        stats: dict[str, dict[str, Any]] = {}
        for listing in [v for l in listings for v in assessor.views(l)]:
            for key, value in assessor.facts(listing).items():
                if has_hint(key, ASK_SKIP) or keyform(key) in settled:
                    continue
                if any(same_property(key, n.prop) for n in item.needs) or any(same_property(key, p) for p in item.open_props):
                    continue
                name = plain(key)
                entry = stats.setdefault(name, {'values': {}, 'count': 0})
                entry['count'] += 1
                shown = flat(value).strip().lower()
                entry['values'][shown] = entry['values'].get(shown, 0) + 1
        ranked = []
        for name, entry in stats.items():
            if entry['count'] < 2 or len(entry['values']) < 2:
                continue
            if sum(entry['values'][v] for v in entry['values'] if len(v.split()) > 4 or ':' in v) * 2 > sum(entry['values'].values()):
                continue
            evenness = 1 - max(entry['values'].values()) / max(1, sum(entry['values'].values()))
            examples = sorted(entry['values'], key=lambda v: -entry['values'][v])[:12]
            ranked.append((-evenness, -entry['count'], name, examples))
        ranked.sort()
        return [(name, examples, -score) for score, _, name, examples in ranked if (index, keyform(name)) not in self.asked]

    def phrase(self, queue: list[tuple[int, str, list[str], float]]):
        episode = self.episode
        missing = [(i, n, v) for i, n, v, _ in queue[:10] if n and (i, n) not in self.words]
        answer = None
        if missing and episode.gateway.can_think():
            lines = '\n'.join(f'- item: {episode.brief.items[i - 1].name} | attribute: {n} | values: ' + ' | '.join(clip(x, 40) for x in v[:8])
                              for i, n, v in missing)
            answer = episode.gateway.ask_json(WORDING_PROMPT + '\nATTRIBUTES:\n' + lines, [FAST_MODEL, BACKUP_MODEL], 700)
        for index, name, values in missing:
            given = answer.get(name) if isinstance(answer, dict) else None
            words = str(given.get('words') or '').strip().lower() if isinstance(given, dict) else ''
            self.words[(index, name)] = next((w for w in (words, name.lower()) if noun_phrase(w)), '')

    def question(self, item: Item, props: list[tuple[str, list[str]]], again: bool = False, index: int = 1) -> str:
        thing = short_name(item.name)
        named = [self.words.get((index, name)) or '' for name, _ in props]
        named = [w for w in named if w]
        if not named:
            if again:
                return f'Is there anything more you need in the {thing}?'
            return f'Is there anything else the {thing} must have?'
        if again:
            return f'Which {named[0]} do you want for the {thing}?'
        return f'What {named[0]} would you like for the {thing}?'

    def run(self) -> str:
        episode = self.episode
        if not episode.kit.roles.get('ask') or not episode.kit.text_params(episode.kit.roles.get('ask')):
            self.done = True
            return ''
        total = len(episode.brief.items)
        pending = [i for i in range(1, total + 1) if i not in self.done_items]
        ready = [i for i in pending if total == 1 or episode.pool(i)]
        if not ready:
            return ''
        budget_all = self.messages_left() - self.reserve()
        share = budget_all if len(ready) == len(pending) else max(1, budget_all * len(ready) // len(pending))
        limit = self.sent + share
        queue: list[tuple[int, str, list[str], float]] = []
        for index in ready:
            found = [(index, name, values, score) for name, values, score in self.open_properties(index, episode.brief.items[index - 1])]
            queue += found or [(index, '', [], -1.0)]
        queue.sort(key=lambda entry: -entry[3])
        self.phrase(queue)
        queue = [entry for entry in queue if not entry[1] or self.words.get((entry[0], entry[1]))]
        self.done_items.update(ready)
        self.done = len(self.done_items) == total
        lines: list[str] = []
        retried: set[tuple[int, str]] = set()
        again = False
        while queue and self.sent < limit and self.messages_left() - self.reserve() > 0 and episode.gateway.steps_left() > FINISH_RESERVE + 3 and not episode.gateway.finished:
            index = queue[0][0]
            item = episode.brief.items[index - 1]
            chosen = queue[:1]
            text = self.question(item, [(name, values) for _, name, values, _ in chosen if name], again, index)
            reply = self.send(text)
            if reply is None:
                break
            for _, name, _, _ in chosen:
                self.asked.add((index, keyform(name)))
            heard = self.understand(text, reply, {name: values for _, name, values, _ in chosen})
            unclear = bool(heard.get('unclear')) or (not heard.get('needs') and bool(UNCLEAR_CUE.search(reply)))
            self.apply(heard, index, settle=not unclear)
            lines.append(f'Q: {text}\nA: {reply}')
            again = False
            if unclear:
                episode.trace('interview_unclear', size=len(chosen))
                if (index, chosen[0][1]) not in retried:
                    retried.add((index, chosen[0][1]))
                    self.asked.discard((index, keyform(chosen[0][1])))
                    queue = [chosen[0]] + [entry for entry in queue if entry not in chosen]
                    again = True
                    continue
            queue = [entry for entry in queue if entry not in chosen]
        if not lines:
            return ''
        summary = 'The shopper was asked (each message used one step):\n' + '\n'.join(lines)
        return summary + '\nRequirements now in force:\n' + episode.brief.ledger()

    def send(self, text: str) -> str | None:
        episode = self.episode
        tool = episode.kit.roles.get('ask')
        arg_key = next(iter(episode.kit.text_params(tool)), None)
        if not tool or not arg_key:
            return None
        args, problems = episode.kit.fit(tool, {arg_key: text})
        if problems:
            return None
        result = episode.step(tool, args)
        if result is None:
            return None
        self.sent += 1
        observation = result.get('observation')
        if isinstance(observation, dict) and isinstance(observation.get('value'), str):
            return observation['value']
        return compact(observation)

    def understand(self, question: str, reply: str, values: dict[str, list[str]] | None = None) -> dict[str, Any]:
        episode = self.episode
        items = '\n'.join(f'item {n}: {i.name}; requirements so far: ' + ('; '.join(x.text() for x in i.needs) or 'none') for n, i in enumerate(episode.brief.items, 1))
        prompt = REPLY_PROMPT + '\nITEMS:\n' + items + '\n\nMESSAGE:\n' + question + '\n\nREPLY:\n' + reply
        if values:
            prompt += ('\n\nVALUES THE STORE USES FOR THE ASKED PROPERTIES (write a value as the store writes it when the reply clearly '
                       'means that one, else keep the reply\'s words):\n' + '\n'.join(f'- {k}: ' + ' | '.join(clip(v, 40) for v in vs) for k, vs in values.items()))
        return episode.gateway.ask_json(prompt, [FAST_MODEL, BACKUP_MODEL], 900) or {}

    def apply(self, heard: dict[str, Any], index: int, changes: bool = False, settle: bool = True) -> bool:
        brief = self.episode.brief
        gained = False
        for entry in as_list(heard.get('needs')):
            if not isinstance(entry, dict):
                continue
            target = number(entry.get('item'))
            slot = int(target) - 1 if target and 1 <= target <= len(brief.items) else index - 1
            if brief.items[slot].add(make_need(entry)):
                gained = True
        item = brief.items[index - 1]
        for prop in as_list(heard.get('no_preference')) if settle else []:
            name = str(prop).strip().lower()
            if name and not any(same_property(name, n.prop) for n in item.needs):
                item.open_props.add(name)
                gained = True
        figure = number(heard.get('budget'))
        if figure and figure > 0 and (brief.budget is None or abs(figure - brief.budget) > 1e-9):
            brief.notes.append(f'budget changed to {money(figure)}')
            brief.budget = figure
            gained = True
        for change in as_list(heard.get('changes')) if changes else []:
            if str(change).strip():
                brief.notes.append(str(change).strip())
                gained = True
        return gained


QUESTION_WORD = re.compile(r"\b(?:what|which|where|when|who|whom|whose|why|how|it's|they'll|they're|you|your|do|does|is|are)\b|[^a-z0-9 &/'-]", re.I)


def noun_phrase(text: str) -> bool:
    return bool(text) and len(text.split()) <= 4 and len(text) <= 40 and not QUESTION_WORD.search(text)


def short_name(name: str) -> str:
    head = re.split(r'\s+(?:or|and|/)\s+|[,;(]', str(name).strip(), maxsplit=1)[0].strip()
    return head or str(name).strip()


UNCLEAR_CUE = re.compile(r"\b(?:again|repeat|simpler|simply|shorter|plainer|plainly|plain words|clearer|understand|follow(?:ing)?|confus\w*|lost|meaning|catch|another way|what was that|pardon|jargon|technical|decode|did not land|flew past|over my head)\b", re.I)
PACING_CUE = re.compile(r"\b(?:one at a time|one by one|singly|single question|one (?:question|thing|query|topic) (?:at a time|per|each)|in turns?|separately|the first (?:one|question|thing|bit|part)|first (?:one|question|thing) only|too many|fewer questions)\b", re.I)


class Checkout:

    def __init__(self, episode: 'Episode'):
        self.episode = episode
        self.holds: set[str] = set()
        self.reviewed: dict[str, bool] = {}
        self.cheap_held: set[str] = set()
        self.refused = False
        self.duties_done: set[str] = set()
        self.direct: dict[str, int] = {}

    def direct_buy(self) -> bool:
        kit = self.episode.kit
        return not kit.roles.get('cart') and bool(kit.target_param(kit.roles.get('buy')))

    def take_direct(self, args: dict[str, Any]):
        kit = self.episode.kit
        buy = kit.roles.get('buy')
        target, count = kit.target_param(buy), kit.count_param(buy)
        ident = args.get(target) if target else None
        units = number(args.get(count)) if count else None
        self.direct = {str(ident): int(units) if units else 1} if ident else {}

    def lines(self) -> dict[str, int]:
        if self.direct_buy():
            return dict(self.direct)
        return {i: u for i, u in self.episode.shelf.cart.items() if u > 0}

    def faults(self) -> list[str]:
        episode, shelf, brief = self.episode, self.episode.shelf, self.episode.brief
        lines = self.lines()
        if not lines:
            return ['the cart is empty']
        found: list[str] = []
        gone = [i for i in lines if i in shelf.gone]
        if gone:
            found.append('not in stock: ' + ', '.join(gone))
        wanted = sorted(item.quantity for item in brief.items)
        if len(lines) != len(brief.items):
            found.append(f'{len(lines)} cart line(s) for {len(brief.items)} requested item(s); hold exactly one line per item')
        elif sorted(lines.values()) != wanted:
            found.append('quantities ' + ', '.join(f'{i} x{u}' for i, u in lines.items()) + ' differ from the requested ' + ', '.join(f'x{q}' for q in wanted))
        prices = {i: (shelf.listings[i].price() if i in shelf.listings else None) for i in lines}
        if brief.budget is not None and brief.budget_scope == 'total':
            total = sum(prices[i] * u for i, u in lines.items()) if all(p is not None for p in prices.values()) else shelf.cart_total
            if total is not None and (total >= brief.budget if brief.budget_strict else total > brief.budget + 1e-9):
                found.append(f'total {money(total)} is over the budget {money(brief.budget)}')
        elif brief.budget is not None:
            over = [i for i, p in prices.items() if p is not None and p > brief.budget + 1e-9]
            if over:
                found.append('over the per-item budget: ' + ', '.join(over))
        for ident, units in lines.items():
            listing = shelf.listings.get(ident)
            index = episode.item_of(listing) if listing else None
            item = brief.items[index - 1] if index else None
            if item and item.budget is not None and prices.get(ident) is not None and prices[ident] * units > item.budget + 1e-9:
                found.append(f'{ident} costs more than its item budget {money(item.budget)}')
        if episode.kit.roles.get('detail') or episode.kit.roles.get('compare'):
            for ident in lines:
                listing = shelf.listings.get(ident)
                if listing is not None and not listing.full:
                    found.append(f'{ident} full record not read yet')
        return found + self.unfit()

    def unfit(self) -> list[str]:
        episode = self.episode
        found = []
        for ident in self.lines():
            listing = episode.shelf.listings.get(ident)
            if listing is None or not episode.assessor.is_read(listing):
                continue
            variant = episode.variants.get(ident)
            index = episode.item_of(listing, variant)
            if index is None:
                continue
            state, reasons, _ = episode.assessor.standing(listing, index, variant)
            if state == 'open' and any('undecided' in r for r in reasons):
                episode.assessor.settle([listing], index)
                state, reasons, _ = episode.assessor.standing(listing, index, variant)
            reasons = [r for r in reasons if r != 'not in stock' and not r.startswith('price ')]
            if state == 'out' and reasons:
                found.append(f'{ident} does not fit item {index}: ' + '; '.join(reasons))
            proven = episode.proven_choice(index, ident) if state == 'weak' else None
            if proven is not None:
                found.append(f'{ident} does not fit item {index}: it leaves {", ".join(r.split(" unstated")[0] for r in reasons[:3])} unstated while {proven.ident} states it and meets every requirement')
        return found

    def review(self) -> dict[str, Any] | None:
        episode = self.episode
        key = compact(sorted(self.lines().items())) + episode.brief.ledger()
        if key in self.reviewed or not episode.gateway.can_think() or episode.gateway.spent > SPEND_CAP * 0.8:
            return None
        records = '\n'.join(episode.shelf.listings[i].summary() + ' | ' + clip(episode.shelf.listings[i].all_facts(), 900)
                            for i in self.lines() if i in episode.shelf.listings)
        others = ''
        refs = [n for item in episode.brief.items for n in item.needs if n.op == 'ref']
        if refs:
            read = [i for i in episode.shelf.order if i not in self.lines() and episode.shelf.listings[i].full][-6:]
            others = '\n\nOTHER RECORDS READ:\n' + '\n'.join(clip(episode.shelf.listings[i].summary() + ' | ' + compact(episode.shelf.listings[i].all_facts()), 500)
                                                          for i in read)
        prompt = (REVIEW_PROMPT + '\nREQUEST:\n' + episode.brief.request + '\n\nREQUIREMENTS IN FORCE:\n' + episode.brief.ledger()
                  + '\n\nCART: ' + ', '.join(f'{i} x{u}' for i, u in self.lines().items()) + '\n\nRECORDS:\n' + records
                  + '\n\nFIT TABLE:\n' + (episode.fit_lines(list(self.lines())) or '(none)') + others)
        verdict = episode.gateway.ask_json(prompt, episode.gateway.strong_first(), 1500)
        if not isinstance(verdict, dict) or not isinstance(verdict.get('ok'), bool):
            verdict = episode.gateway.ask_json(prompt, [BACKUP_MODEL], 1500)
        if isinstance(verdict, dict) and isinstance(verdict.get('ok'), bool):
            self.reviewed[key] = verdict['ok']
            episode.trace('review', ok=verdict['ok'])
            return verdict
        episode.trace('review', ok=None)
        return None

    def needs_review(self) -> bool:
        episode = self.episode
        if any(n.op == 'ref' for item in episode.brief.items for n in item.needs):
            return True
        for ident in self.lines():
            listing = episode.shelf.listings.get(ident)
            index = episode.item_of(listing) if listing else None
            if listing and index and any(v == 'pending' for _, v, _ in episode.assessor.standing(listing, index)[2]):
                return True
        return False

    def hold(self) -> str:
        episode = self.episode
        if not self.direct_buy() and episode.gateway.step > episode.shelf.cart_step and episode.gateway.steps_left() > FINISH_RESERVE + 1:
            episode.refresh_cart()
        faults = self.faults()
        unread = [f for f in faults if 'record not read' in f]
        if unread and episode.gateway.steps_left() > len(unread) + FINISH_RESERVE:
            episode.read_many([i for i in self.lines() if i in episode.shelf.listings and not episode.shelf.listings[i].full])
            faults = self.faults()
        episode.trace('settle_check', faults=faults)
        unfit = [f for f in faults if ' does not fit item ' in f]
        if unfit:
            return ('Not run yet (no step used). The checkout check found: ' + '; '.join(faults)
                    + '. Replace those lines with eligible listings, then check out again.' + episode.eligible_note())
        mark = compact(sorted(self.lines().items())) + '|' + compact(faults)
        if faults and mark not in self.holds:
            self.holds.add(mark)
            return 'Not run yet (no step used). The checkout check found: ' + '; '.join(faults) + '. Fix the cart, then check out again.'
        better = self.better_choice()
        if better:
            return better
        uncovered = [i for i in range(1, len(episode.brief.items) + 1) if i not in episode.covered and episode.pick_of(i) != 'any']
        if uncovered and episode.shelf.short_searches() and 'short' not in self.holds and episode.spare() > 3:
            self.holds.add('short')
            episode.trace('short_hold')
            return ('Not run yet (no step used). The request asks for the ' + episode.pick_of(uncovered[0]) + ' fitting listing, but some searches '
                    'were not seen in full and the store offers no way to page on. Search again in other words (the product noun '
                    'alone, the category label, or one required value with the noun), then check out the best eligible listing.')
        verdict = self.review() if self.needs_review() and episode.gateway.steps_left() > 1 else None
        if verdict and verdict.get('ok') is False:
            mark = 'review|' + compact(sorted(self.lines().items()))
            if mark not in self.holds:
                self.holds.add(mark)
                better_ids = [str(b) for b in as_list(verdict.get('better')) if str(b) in episode.shelf.listings][:3]
                text = 'Not run yet (no step used). A careful review says the cart is not right yet: ' + '; '.join(str(p) for p in as_list(verdict.get('problems'))[:4])
                if better_ids:
                    text += '. Listings that look better: ' + ', '.join(better_ids)
                return text + '. Fix the cart, or re-read the records if the review is wrong, then check out again.'
        return ''

    def better_choice(self) -> str:
        episode = self.episode
        notes = []
        for ident in self.lines():
            listing = episode.shelf.listings.get(ident)
            index = episode.item_of(listing) if listing else None
            if listing is None or index is None or episode.pick_of(index) == 'any':
                continue
            best = episode.verify(index, 6)
            mark = f'{ident}>{best.ident if best else ""}'
            if best is None or best.ident == ident or mark in self.cheap_held or not episode.beats(best, listing, index):
                continue
            self.cheap_held.add(mark)
            notes.append(f'{best.ident} ({money(best.price())}) meets every requirement of item {index} and beats {ident} ({money(listing.price())})')
        if not notes:
            return ''
        episode.trace('better_hold', count=len(notes))
        return 'Not run yet (no step used). ' + '; '.join(notes) + '. Swap the cart line, then check out again.'

    def duties(self, when: str) -> str:
        episode = self.episode
        pending = [d for d in episode.brief.duties if d['when'] == when and d['kind'] in MESSAGE_KINDS and d['what'] not in self.duties_done]
        interviewer = episode.interviewer
        if not pending or not episode.kit.roles.get('ask') or interviewer.messages_left() <= 0 or episode.gateway.steps_left() <= FINISH_RESERVE:
            return ''
        lines = self.lines()
        parts = []
        for ident, units in lines.items():
            listing = episode.shelf.listings.get(ident)
            parts.append(f'{units} x {clip(listing.name() if listing else ident, 60)} at {money(listing.price() if listing else None)} each')
        total = sum((episode.shelf.listings[i].price() or 0) * u for i, u in lines.items() if i in episode.shelf.listings)
        unit = episode.brief.budget_unit
        if when == 'after_search':
            text = episode.compose(pending)
        elif when == 'before_end':
            text = "I couldn't find anything that meets everything you asked for, so I'm not going to buy anything. Is that OK?"
        elif any(d['kind'] == 'approval' for d in pending):
            text = 'Before I place the order: ' + '; '.join(parts) + f', total {money(total)} {unit}'.rstrip() + '. Is that OK to buy?'
        else:
            text = 'The order: ' + '; '.join(parts) + f', total {money(total)} {unit}'.rstrip() + '. I will place it now unless you say otherwise.'
        reply = interviewer.send(text)
        for duty in pending:
            self.duties_done.add(duty['what'])
        if reply is None:
            return ''
        heard = interviewer.understand(text, reply)
        episode.trace('duty', when=when, approved=heard.get('approved'))
        if heard.get('approved') is False:
            self.refused = True
        changed = interviewer.apply(heard, 1, changes=True)
        if when == 'after_search':
            return f'\nThe shopper was told: "{text}" The shopper replied: "{reply}".'
        if heard.get('approved') is False or (changed and heard.get('approved') is not True):
            return f'Not run yet. The shopper was told: "{text}" The shopper replied: "{reply}". Apply what they said, fix the cart, then finish again.'
        return ''


class Episode:
    def __init__(self, problem_data: dict[str, Any]):
        environment = (problem_data or {}).get('environment') or {}
        view = environment.get('policy_view') or {}
        self.view = view
        steps = number(view.get('max_steps'))
        self.gateway = Gateway(environment.get('binding') or {}, int(steps) if steps and steps > 0 else 30)
        self.gateway.finished = bool(view.get('finished'))
        self.kit = ToolKit(view.get('tools') or [])
        self.brief = Brief(str(view.get('query') or ''))
        self.shelf = Shelf()
        self.assessor = Assessor(self)
        self.interviewer = Interviewer(self)
        self.checkout = Checkout(self)
        self.chat: list[dict[str, Any]] = []
        self.events: list[dict[str, Any]] = []
        self.reads: dict[str, tuple[int, Any]] = {}
        self.last_search: dict[str, dict[str, Any]] = {}
        self.swept: set[int] = set()
        self.variants: dict[str, str] = {}
        self.covered: set[int] = set()
        self.searches = 0
        self.decline_checked = False
        self.decline_pushed = False
        self.ending = ''

    def trace(self, kind: str, **detail: Any):
        self.events.append({'kind': kind, 'step': self.gateway.step, **detail})

    def readable(self) -> bool:
        return bool(self.kit.roles.get('detail') or self.kit.roles.get('offer') or self.kit.roles.get('compare'))

    def plan(self):
        prompt = PLAN_PROMPT + '\nTOOLS:\n' + self.kit.catalogue() + '\n\nREQUEST:\n' + self.brief.request
        if self.view.get('opening') is not None:
            prompt += '\n\nWHAT THE STORE SHOWS FIRST:\n' + clip(self.view.get('opening'), 1500)
        plan: dict[str, Any] = {}
        for model in (STRONG_MODEL, FAST_MODEL, BACKUP_MODEL):
            answer = self.gateway.ask_json(prompt, [model], 3000)
            if answer is None:
                if not self.gateway.can_think():
                    break
                continue
            fault = self.kit.role_fault(answer.get('roles'))
            if not fault:
                plan = answer
                break
            self.trace('plan_rejected', model=model, fault=fault)
            plan = plan or answer
        self.brief.adopt(plan)
        self.kit.adopt_roles(plan.get('roles'))
        for role, key in (('buy', 'buy_args'), ('decline', 'decline_args')):
            if isinstance(plan.get(key), dict) and self.kit.roles.get(role):
                self.kit.fixed_args[self.kit.roles[role]] = plan[key]
        proposed = plan.get('roles') if isinstance(plan.get('roles'), dict) else {}
        buy, ending = self.kit.roles.get('buy'), plan.get('decline_args')
        if (not self.kit.roles.get('decline') and buy in self.kit.enders and proposed.get('decline') == buy
                and isinstance(ending, dict) and ending and ending != plan.get('buy_args')):
            self.kit.shared_decline = dict(ending)
        if self.brief.step_limit and self.brief.step_limit < self.gateway.max_steps:
            self.gateway.max_steps = self.brief.step_limit
        self.trace('plan', roles=dict(self.kit.roles), items=len(self.brief.items), literal=dict(self.brief.literal),
                   needs=[[n.text() for n in i.needs] for i in self.brief.items], charging=sorted(self.kit.charging))

    def step(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        if name in self.kit.charging and name != self.kit.roles.get('buy'):
            self.trace('blocked_charging_tool', tool=name)
            return None
        result = self.gateway.act(name, args)
        if result is None:
            return None
        role = self.kit.role_of(name)
        view = result['view'] = normalise(result.get('observation')) if role != 'ask' else result.get('observation')
        self.shelf.absorb(view, self.gateway.step, role in ('detail', 'offer', 'compare') or role is None)
        if role in ('cart', 'uncart', 'cart_view', 'buy'):
            self.shelf.read_cart(view, self.gateway.step)
        return result

    def refresh_cart(self):
        tool = self.kit.roles.get('cart_view')
        if tool and self.gateway.steps_left() > FINISH_RESERVE and not self.kit.required(tool):
            self.step(tool, {})

    def read_full(self, ident: str) -> bool:
        tool = self.kit.roles.get('detail') or self.kit.roles.get('offer')
        arg_key = self.kit.target_param(tool) if tool else None
        if tool and arg_key:
            args, problems = self.kit.fit(tool, {arg_key: ident})
            if not problems:
                return self.step(tool, args) is not None
        return False

    def read_many(self, idents: list[str], limit: int = 99) -> int:
        idents = [i for i in dict.fromkeys(idents) if i in self.shelf.listings and not self.shelf.listings[i].full]
        used = 0
        tool = self.kit.roles.get('compare')
        arg_key = self.kit.list_param(tool) if tool else None
        if tool and arg_key:
            spec = self.kit.props(tool).get(arg_key) or {}
            size = max(1, int(number(spec.get('maxItems')) or 5))
            while idents and used < limit and self.gateway.steps_left() > FINISH_RESERVE + 1:
                chunk = idents[:size]
                args, problems = self.kit.fit(tool, {arg_key: chunk})
                if problems or self.step(tool, args) is None:
                    break
                idents = idents[size:]
                used += 1
            idents = [i for i in idents if not self.shelf.listings[i].full]
        for ident in idents:
            if used >= limit or self.gateway.steps_left() <= FINISH_RESERVE + 1 or not self.read_full(ident):
                break
            used += 1
        if used:
            self.trace('batch_read', steps=used)
        return used

    def spare(self) -> int:
        reserve = FINISH_RESERVE + len(self.brief.items) + self.interviewer.reserve()
        if not self.interviewer.done and self.kit.roles.get('ask'):
            reserve += max(0, min(2, self.interviewer.messages_left() - self.interviewer.reserve()))
        return self.gateway.steps_left() - reserve - 1

    def belongs(self, listing: Listing, index: int) -> bool:
        items = self.brief.items
        if len(items) <= 1:
            return True
        sense = lambda text: key_words(text) - STOP_WORDS
        label = sense(listing.label()) | sense(listing.name())
        own = sense(items[index - 1].category) | sense(items[index - 1].name)
        if label & own:
            return True
        return not any(label & (sense(i.category) | sense(i.name)) for i in items if i is not items[index - 1])

    def on_aisle(self, listing: Listing, index: int) -> bool:
        aisles = self.assessor.aisles(index)
        if aisles is None:
            if len(self.brief.items) > 1 and listing.label():
                mine = self.assessor.aisle_of(listing)
                for other in range(1, len(self.brief.items) + 1):
                    theirs = self.assessor.aisles(other) if other != index else None
                    if theirs and mine in theirs:
                        return False
            return self.belongs(listing, index)
        return bool(listing.label()) and self.assessor.aisle_of(listing) in aisles

    def item_of(self, listing: Listing | None, variant: str | None = None) -> int | None:
        if listing is None:
            return None
        fitting = [i for i in range(1, len(self.brief.items) + 1) if self.on_aisle(listing, i)]
        if len(fitting) > 1:
            rank = {'eligible': 0, 'weak': 1, 'open': 2, 'out': 3}
            fitting.sort(key=lambda i: rank[self.assessor.standing(listing, i, variant)[0]])
        if fitting:
            return fitting[0]
        return 1 if len(self.brief.items) == 1 else None

    def pool(self, index: int) -> list[Listing]:
        return [self.shelf.listings[i] for i in self.shelf.order if self.on_aisle(self.shelf.listings[i], index)]

    def pick_of(self, index: int) -> str:
        return self.brief.items[index - 1].pick or self.brief.pick

    def candidates(self, index: int) -> list[Listing]:
        item = self.brief.items[index - 1]
        pick = self.pick_of(index)
        found = [l for l in self.pool(index) if l.ident not in self.shelf.gone and l.in_stock() is not False
                 and not self.assessor.over_budget(l, item)]
        if pick == 'cheapest':
            found.sort(key=lambda l: (l.price() is None, l.price() or 0))
        elif pick in ('most', 'least'):
            sign = -1 if pick == 'most' else 1
            found.sort(key=lambda l: (self.assessor.measure(l) is None, sign * (self.assessor.measure(l) or 0), l.price() or 0))
        return found

    def beats(self, better: Listing, other: Listing, index: int = 1) -> bool:
        pick = self.pick_of(index)
        if pick == 'cheapest':
            return (better.price() or 0) < (other.price() or float('inf')) - 1e-9
        a, b = self.assessor.measure(better), self.assessor.measure(other)
        if a is None:
            return False
        if b is None:
            return True
        return a > b if pick == 'most' else a < b

    def verify(self, index: int, budget: int) -> Listing | None:
        chosen = None
        for _ in range(6):
            blocking: list[Listing] = []
            chosen = None
            for listing in self.candidates(index):
                state = self.assessor.standing(listing, index)[0]
                if state == 'eligible':
                    chosen = listing
                    break
                if state == 'open':
                    blocking.append(listing)
            if (self.pick_of(index) == 'any' and chosen is not None) or not blocking:
                return chosen
            unread = [l.ident for l in blocking if not self.assessor.is_read(l)]
            undecided = [l for l in blocking if self.assessor.is_read(l)]
            progressed = bool(undecided) and self.assessor.settle(undecided, index)
            room = min(budget, self.spare())
            if unread and room > 0:
                used = self.read_many(unread, room)
                budget -= used
                progressed = progressed or used > 0
            elif undecided and not progressed:
                used = self.widen(index, min(2, max(0, room)))
                budget -= used
                progressed = True
            if not progressed:
                return chosen
        return chosen

    def widen(self, index: int, limit: int) -> int:
        aisles = {self.assessor.aisle_of(l) for l in self.pool(index) if self.assessor.is_read(l)}
        thin = {a for a in aisles if self.assessor.thin(a)}
        others = [l.ident for l in self.candidates(index) if not self.assessor.is_read(l) and self.assessor.aisle_of(l) in thin]
        used = self.read_many(others[:3], limit) if others and limit > 0 else 0
        self.assessor.widened |= thin
        if thin:
            self.trace('widen', reads=used)
        return used

    def query_param(self, tool: str) -> str | None:
        texts = [k for k in self.kit.text_params(tool) if not has_hint(k, PAGE_HINT) and not has_hint(k, LABEL_HINT)]
        return next((k for k in texts if has_hint(k, QUERY_HINT)), texts[0] if texts else None)

    def page_param(self, tool: str) -> str | None:
        return next((k for k in self.kit.props(tool) if has_hint(k, PAGE_HINT)), None)

    def numbered(self, tool: str) -> dict[str, Any] | None:
        spec = self.kit.props(tool).get(self.page_param(tool) or '')
        return spec if isinstance(spec, dict) and spec.get('type') in ('integer', 'number') else None

    def search_through(self, tool: str, args: dict[str, Any], pages: int) -> tuple[int, int | None, int]:
        page_param = self.page_param(tool)
        query = tool + compact({k: v for k, v in sorted(args.items()) if k != page_param})
        book = self.shelf.pages.get(query)
        used = 0
        if book is None:
            result = self.step(tool, args)
            if result is None:
                return 0, None, 0
            used += 1
            self.searches += 1
            self.reads[tool + compact(sorted(args.items()))] = (self.gateway.step, result.get('observation'))
            self.shelf.note_page(tool, args, result.get('view'), page_param, self.numbered(tool))
            book = self.shelf.pages.get(query) or {}
        while (book.get('next') is not None and page_param and used < pages and self.spare() > 2
               and (book.get('total') is None or len(book.get('ids') or ()) < book['total'])):
            more, problems = self.kit.fit(tool, {**args, page_param: book['next']})
            if problems:
                break
            result = self.step(tool, more)
            if result is None:
                break
            used += 1
            self.shelf.note_page(tool, more, result.get('view'), page_param, self.numbered(tool))
        return len(book.get('ids') or ()), book.get('total'), used

    def sweep(self, index: int, pages: int) -> str:
        tool = self.kit.roles.get('search')
        labels = self.assessor.labels_for(index)
        if index in self.swept or not tool or not labels or self.spare() <= 3:
            return ''
        self.swept.add(index)
        item = self.brief.items[index - 1]
        query_param = self.query_param(tool)
        label_param = next((k for k in self.kit.props(tool) if has_hint(k, LABEL_HINT) and not has_hint(k, PAGE_HINT)), None)
        template = {k: v for k, v in (self.last_search.get(tool) or {}).items() if k != self.page_param(tool)}
        notes = []
        budget = max(1, min(pages, self.spare() // 2))
        for label in labels[:2]:
            args = dict(template)
            if label_param:
                args[label_param] = label
                if query_param and query_param in self.kit.required(tool):
                    args[query_param] = item.name
                elif query_param:
                    args.pop(query_param, None)
            elif query_param:
                args[query_param] = label
            else:
                continue
            fitted, problems = self.kit.fit(tool, args)
            if problems:
                continue
            seen, total, used = self.search_through(tool, fitted, budget)
            budget -= used
            if total is not None and seen >= total:
                self.covered.add(index)
            notes.append(f'"{label}": {seen}' + (f' of {total}' if total is not None else '') + ' listings seen')
            if total is not None and seen < total:
                self.shelf.mark_short(tool, fitted, self.page_param(tool), total, seen)
            if budget <= 0 or self.spare() <= 3:
                break
        self.trace('sweep', item=index, notes=notes)
        if not notes:
            return ''
        return f'\n[category] Listings of item {index} fetched by category: ' + '; '.join(notes) + '.'

    def choice_note(self, index: int) -> str:
        best = self.verify(index, 4)
        if best is None:
            return ''
        return (f'\n[choice] For item {index}, {best.ident} ({money(best.price())}) is the best eligible listing found so far.\n'
                + self.fit_lines([best.ident]))

    def eligible_note(self) -> str:
        parts = []
        for index in range(1, len(self.brief.items) + 1):
            found = [l for l in self.candidates(index) if self.assessor.standing(l, index)[0] == 'eligible'][:4]
            if found:
                parts.append(f'item {index}: ' + ', '.join(f'{l.ident} ({money(l.price())})' for l in found))
        return ('\nEligible listings found so far: ' + '; '.join(parts)) if parts else ''

    def fit_lines(self, idents: list[str]) -> str:
        lines = []
        labelled = any(l.label() for l in self.shelf.listings.values())
        for ident in [i for i in idents if i in self.shelf.listings and (self.shelf.listings[i].label() or not labelled)][:6]:
            listing = self.shelf.listings[ident]
            index = self.item_of(listing)
            if index is None:
                lines.append(f'[fit] {ident}: not the kind of product requested (category "{listing.label()}")')
                continue
            state, reasons, rows = self.assessor.standing(listing, index)
            if state == 'open' and any('undecided' in r for r in reasons):
                self.assessor.settle([listing], index)
                state, reasons, rows = self.assessor.standing(listing, index)
            cells = '; '.join(f'{need.prop}: {VERDICT_WORDS[v]}' + (f' ({shown})' if shown else '') for need, v, shown in rows)
            head = {'eligible': 'ELIGIBLE', 'out': 'RULED OUT', 'open': 'OPEN', 'weak': 'NOT PROVEN'}[state]
            if reasons:
                head += ' (' + '; '.join(reasons[:4]) + ')'
            lines.append(f'[fit] {ident} for item {index}: {head}' + (f' | {cells}' if cells else ''))
        return '\n'.join(lines)

    def compose(self, duties: list[dict[str, str]]) -> str:
        rows = []
        for index in range(1, len(self.brief.items) + 1):
            for listing in self.candidates(index)[:6]:
                rows.append(f'- {clip(listing.name(), 80)} | {money(listing.price())} {self.brief.budget_unit}'.rstrip())
        what = '; '.join(d['what'] for d in duties)
        if self.gateway.can_think() and rows:
            answer = self.gateway.ask_json(COMPOSE_PROMPT + '\nSTEP: ' + what + '\nREQUEST: ' + clip(self.brief.request, 800)
                                           + '\n\nLISTINGS:\n' + '\n'.join(rows), [FAST_MODEL, BACKUP_MODEL], 400)
            if isinstance(answer, dict) and isinstance(answer.get('message'), str) and answer['message'].strip():
                return answer['message'].strip()
        listed = '; '.join(r[2:] for r in rows[:4])
        return (f'Here is what I found: {listed}.' if listed else 'I have started looking.') + f' ({what.rstrip(".")})'

    def status(self) -> str:
        brief, gateway = self.brief, self.gateway
        parts = [f'[status] step {gateway.step} of {gateway.max_steps} used, {gateway.steps_left()} left.']
        if self.kit.roles.get('ask'):
            parts.append(f'Messages to the shopper used: {self.interviewer.sent}' + (f' of {brief.message_limit}' if brief.message_limit is not None else '') + '.')
        cart = self.checkout.lines()
        parts.append('Cart: ' + (', '.join(f'{i} x{u}' for i, u in cart.items()) if cart else 'empty') + '.')
        if gateway.steps_left() <= FINISH_RESERVE + 2:
            parts.append('Few steps are left: hold the right lines in the cart and check out now.')
        note = self.eligible_note().strip()
        if note:
            parts.append(note)
        parts.append('[ledger]\n' + brief.ledger())
        return '\n'.join(parts)

    def cart_targets(self, name: str, args: dict[str, Any]) -> list[str]:
        lines = self.kit.lines_param(name)
        if lines:
            key, ident_field, amount = lines
            return [str(row.get(ident_field)) for row in as_list(args.get(key)) if isinstance(row, dict) and row.get(ident_field)
                    and not (amount and number(row.get(amount)) == 0)]
        target, count = self.kit.target_param(name), self.kit.count_param(name)
        if count and number(args.get(count)) == 0:
            return []
        return [str(args[target])] if target and args.get(target) else []

    def cart_gate(self, name: str, args: dict[str, Any]) -> str:
        notes = []
        target = self.kit.target_param(name)
        variant_param = next((k for k in self.kit.text_params(name) if k != target and has_hint(k, r'\b(?:variant|variants|option|version|edition|sku|code)\b')), None)
        variant = str(args.get(variant_param)) if variant_param and args.get(variant_param) else None
        for ident in self.cart_targets(name, args):
            if variant:
                self.variants[ident] = variant
            listing = self.shelf.listings.get(ident)
            if listing is None:
                continue
            if not self.assessor.is_read(listing) and self.spare() > 0:
                self.read_many([ident])
            index = self.item_of(listing, variant)
            if index is None:
                continue
            if not self.assessor.is_read(listing) and self.spare() > 0:
                self.read_many([ident])
            if self.assessor.thin(self.assessor.aisle_of(listing)):
                self.widen(index, min(2, max(0, self.spare())))
            state, reasons, _ = self.assessor.standing(listing, index, variant)
            if state == 'out':
                notes.append(f'{ident} does not fit item {index}: ' + '; '.join(reasons[:4]))
                continue
            proven = self.proven_choice(index, ident) if state == 'weak' else None
            if proven is not None:
                notes.append(f'{ident} leaves {", ".join(r.split(" unstated")[0] for r in reasons[:3])} unstated while {proven.ident} states it and meets every requirement of item {index}')
                continue
            if self.pick_of(index) != 'any':
                best = self.verify(index, 6)
                mark = f'{ident}>{best.ident if best else ""}'
                if best is not None and best.ident != ident and self.beats(best, listing, index) and mark not in self.checkout.cheap_held:
                    self.checkout.cheap_held.add(mark)
                    notes.append(f'{best.ident} ({money(best.price())}) meets every requirement of item {index} and beats {ident} ({money(listing.price())})')
        if not notes:
            return ''
        self.trace('cart_gate', notes=len(notes))
        return 'Not run (no step used). ' + '; '.join(notes) + '.' + self.eligible_note()

    def dispatch(self, call: dict[str, Any], batch: int) -> str:
        fn = call.get('function') or {}
        name = str(fn.get('name') or '')
        raw = fn.get('arguments')
        args = raw if isinstance(raw, dict) else json_object(raw) if isinstance(raw, str) and raw.strip() else {}
        if args is None:
            return 'Not run (no step used): the arguments were not one JSON object.'
        if name not in self.kit.by_name:
            return 'Not run (no step used): unknown tool. Tools: ' + ', '.join(self.kit.by_name) + '.'
        role = self.kit.role_of(name)
        if name in self.kit.charging and role != 'buy':
            self.trace('blocked_charging_tool', tool=name)
            return 'Not run (no step used): this tool says it charges the shopper or buys at once, so it is only called to check out.'
        if role in ('buy', 'decline'):
            args = {**self.kit.fixed_args.get(name, {}), **args}
        args, problems = self.kit.fit(name, args)
        if problems:
            return 'Not run (no step used): ' + '; '.join(problems[:5]) + '.'
        if role == 'ask':
            if not self.interviewer.done:
                summary = self.interviewer.run()
                return 'Not run (no step used): the shopper was asked instead.\n' + (summary or 'There was nothing to ask.')
            if self.interviewer.messages_left() - self.interviewer.reserve() <= 0:
                return 'Not run (no step used): no message to the shopper is left beyond those kept for required steps.'
        finishing = role in ('buy', 'decline')
        if finishing and batch > 1:
            return 'Not run (no step used): send the checkout or ending call on its own, after reading your other results.'
        if role in ('cart', 'buy') and not self.interviewer.done and self.kit.roles.get('ask') and self.gateway.steps_left() > 8:
            summary = self.interviewer.run()
            if summary:
                return 'Not run (no step used): the shopper was asked first.\n' + summary
        if not finishing and role not in ('cart', 'uncart', 'cart_view') and self.gateway.steps_left() <= self.terminal_reserve():
            return 'Not run (no step used): the last steps are kept for the cart and the checkout.'
        if role in ('detail', 'offer', 'compare'):
            earlier = self.reads.get(name + compact(sorted(args.items())))
            if earlier and earlier[0] >= self.shelf.cart_step:
                return f'Not run (no step used): the same call at step {earlier[0]} returned this, and nothing has changed since:\n' + clip(earlier[1], OBSERVATION_CHARS)
        if role == 'cart':
            held = self.cart_gate(name, args)
            if held:
                return held
        if role == 'buy':
            if self.checkout.direct_buy():
                self.checkout.take_direct(args)
            held = self.checkout.hold() or self.checkout.duties('before_order')
            if held:
                return held + '\nCart now: ' + (', '.join(f'{i} x{u}' for i, u in self.checkout.lines().items()) or 'empty')
        if role == 'decline':
            held = self.decline_hold()
            if held:
                return held
            if not self.declinable() and self.terminal_act():
                return '[status] Not ended without buying: listings that are not ruled out exist, so the best one per item was bought instead.'
            held = self.checkout.duties('before_end')
            if held:
                return held
            args = self.decline_args(name, args)
        result = self.step(name, args)
        if result is None:
            return 'The call failed (network, server or a blocked tool). You may try again.'
        if role == 'ask':
            self.interviewer.sent += 1
        observation = result.get('observation')
        view = result.get('view', observation)
        text = clip(observation, OBSERVATION_CHARS)
        if role in ('search', 'detail', 'offer', 'compare'):
            self.reads[name + compact(sorted(args.items()))] = (self.gateway.step, observation)
        if role == 'search':
            self.searches += 1
            self.last_search[name] = dict(args)
            text += self.after_search(name, args, view)
        if role in ('detail', 'offer', 'compare'):
            fit = self.fit_lines([i for i in (self.shelf.ident_of(r) for r, _ in self.shelf.records(view)) if i])
            if fit:
                text += '\n' + fit
        if finishing and self.gateway.finished:
            self.ending = 'bought' if role == 'buy' else 'declined'
        elif finishing:
            self.brief.notes.append(('the checkout' if role == 'buy' else 'the ending') + ' was answered: ' + clip(observation, 500))
            text += '\n[status] That did not end the episode. Read what the store or shopper said, apply it, and finish again.'
        return text

    def after_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        page_param = self.page_param(name)
        numbered = self.numbered(name)
        note, token, total, seen = self.shelf.note_page(name, args, observation, page_param, numbered)
        extra = ''
        if not self.shelf.records(observation) and token is not None and page_param and total and self.spare() > 4:
            more, problems = self.kit.fit(name, {**args, page_param: token})
            result = None if problems else self.step(name, more)
            if result is not None:
                extra += f'\n[status] The first page was empty; next page ({page_param}={token}):\n' + clip(result.get('observation'), OBSERVATION_CHARS // 2)
                note, token, total, seen = self.shelf.note_page(name, more, result.get('view'), page_param, numbered)
                self.trace('empty_page_follow')
        best = any(self.pick_of(i) != 'any' for i in range(1, len(self.brief.items) + 1))
        labelled = any(self.shelf.listings[i].label() for i in self.shelf.order)
        if best and not labelled:
            pages = 0
            while (token is not None and page_param and total is not None and seen < total
                   and pages < AUTO_PAGES and self.spare() > 6):
                more, problems = self.kit.fit(name, {**args, page_param: token})
                if problems:
                    break
                result = self.step(name, more)
                if result is None:
                    break
                pages += 1
                extra += f'\n[status] Next page ({page_param}={token}):\n' + clip(result.get('observation'), OBSERVATION_CHARS // 2)
                note, token, total, seen = self.shelf.note_page(name, more, result.get('view'), page_param, numbered)
            if pages:
                self.trace('auto_pages', pages=pages)
        if best and token is not None and total is not None and seen < total:
            self.shelf.mark_short(name, args, page_param, total, seen)
        if note:
            self.trace('page_note', note=note)
            extra += '\n[status] Paging check: ' + note + '.'
        if best:
            for index in range(1, len(self.brief.items) + 1):
                if self.pick_of(index) != 'any' and index not in self.swept and self.assessor.labels_for(index):
                    extra += self.sweep(index, SWEEP_PAGES // len(self.brief.items) or 1)
                    extra += self.choice_note(index)
        if any(d['when'] == 'after_search' and d['what'] not in self.checkout.duties_done for d in self.brief.duties) and any(self.candidates(i) for i in range(1, len(self.brief.items) + 1)):
            extra += self.checkout.duties('after_search')
        return extra

    def decline_hold(self) -> str:
        lines = self.checkout.lines()
        if lines and len(lines) == len(self.brief.items) and not self.checkout.faults() and self.gateway.steps_left() > 3 and 'cart' not in self.checkout.holds:
            self.checkout.holds.add('cart')
            self.trace('decline_hold', reason='cart')
            return ('Not run yet (no step used). The cart already holds one eligible in-stock line per requested item within the budget. '
                    'Check out, unless something the shopper said rules them out.')
        if self.decline_checked:
            return ''
        self.decline_checked = True
        found = []
        for index in range(1, len(self.brief.items) + 1):
            if not self.pool(index):
                self.cover(index, max(0, self.spare()))
            if index not in self.swept and self.assessor.labels_for(index):
                self.sweep(index, ANY_PAGES if self.pick_of(index) == 'any' else SWEEP_PAGES)
            best = self.verify(index, 8)
            if best is not None:
                found.append((index, best))
        self.trace('decline_proof', found=[b.ident for _, b in found])
        if found:
            return ('Not run yet (no step used). These listings meet every requirement in force: '
                    + '; '.join(f'item {i}: {b.ident} ({money(b.price())})' for i, b in found)
                    + '. Put them in the cart and check out.\n' + self.fit_lines([b.ident for _, b in found]))
        if not self.decline_pushed and not any(self.pool(i) for i in range(1, len(self.brief.items) + 1)) and self.searches < 3 and self.spare() > 4:
            self.decline_pushed = True
            return ('Not run yet (no step used). No listing of the requested kind has been seen yet. Search with the product noun alone '
                    'or with the category label as rows show it before ending without a purchase.')
        return ''

    def decline_args(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        text_param = next(iter(self.kit.text_params(name)), None)
        if not text_param:
            return args
        wording = self.brief.decline_words or 'Sorry, nothing in the store meets all of your requirements, so I am not buying anything.'
        if self.brief.quiet_decline or not str(args.get(text_param) or '').strip():
            args = {**args, text_param: wording}
        return args

    def opening(self, asked: str = '') -> str:
        intro = "SHOPPER'S REQUEST:\n" + self.brief.request
        if self.view.get('opening') is not None:
            intro += '\n\nWHAT THE STORE SHOWS FIRST:\n' + clip(self.view.get('opening'), 3000)
        if asked:
            intro += '\n\n' + asked
        return intro + '\n\n' + self.status()

    def trim(self):
        if sum(len(compact(m.get('content'))) for m in self.chat) <= CHAT_CHARS:
            return
        self.trace('trim', chars=sum(len(compact(m.get('content'))) for m in self.chat))
        for message in self.chat[2:-6]:
            if message.get('role') == 'tool' and len(str(message.get('content'))) > 400:
                message['content'] = clip(str(message['content']), 300)
                if sum(len(compact(m.get('content'))) for m in self.chat) <= CHAT_CHARS * TRIM_SHARE:
                    return

    def run(self) -> list[dict[str, Any]]:
        if self.gateway.finished:
            return self.result()
        self.plan()
        asked = self.interviewer.early_duties()
        self.chat = [{'role': 'system', 'content': GUIDE}, {'role': 'user', 'content': self.opening(asked)}]
        idle = turns = 0
        extra = 16 * (len(self.brief.items) - 1)
        self.gateway.call_cap = LLM_CALL_CAP + extra
        while (not self.gateway.finished and self.gateway.steps_left() > 0 and turns < PLANNER_TURNS + extra
               and self.gateway.elapsed() < LOOP_SECONDS and self.gateway.can_think()):
            turns += 1
            self.trim()
            message = self.gateway.chat([FAST_MODEL, BACKUP_MODEL], self.chat, 2500, self.kit.tools)
            if message is None:
                break
            calls = [c for c in as_list(message.get('tool_calls')) if isinstance(c, dict)]
            content_text = message.get('content') if isinstance(message.get('content'), str) else ''
            if not calls:
                idle += 1
                self.chat.append({'role': 'assistant', 'content': content_text or '(no tool call)'})
                self.chat.append({'role': 'user', 'content': 'Call one of the tools to continue.\n' + self.status()})
                if idle >= 3:
                    break
                continue
            idle = 0
            clean = []
            for index, call in enumerate(calls):
                fn = call.get('function') if isinstance(call.get('function'), dict) else {}
                raw = fn.get('arguments')
                clean.append({'id': str(call.get('id') or f'call{turns}_{index}'), 'type': 'function',
                              'function': {'name': str(fn.get('name') or ''), 'arguments': raw if isinstance(raw, str) else compact(raw or {})}})
            self.chat.append({'role': 'assistant', 'content': content_text or None, 'tool_calls': clean})
            for index, call in enumerate(clean):
                reply = 'Not run: the episode is over.' if self.gateway.finished else self.dispatch(call, len(clean))
                if index == len(clean) - 1:
                    reply += '\n' + self.status()
                self.chat.append({'role': 'tool', 'tool_call_id': call['id'], 'content': reply})
        if not self.gateway.finished:
            self.prove()
        if not self.gateway.finished:
            self.finish()
        return self.result()

    def held(self, index: int) -> list[Listing]:
        return [self.shelf.listings[i] for i in self.checkout.lines() if i in self.shelf.listings and self.item_of(self.shelf.listings[i]) == index]

    def read_best(self, room: int) -> int:
        used = 0
        while used < room and not self.gateway.finished and self.time_left():
            wanted = []
            for index in range(1, len(self.brief.items) + 1):
                held = self.held(index)
                found = self.candidates(index)
                if any(self.assessor.is_read(l) and self.assessor.standing(l, index)[0] == 'eligible' for l in held + found):
                    continue
                wanted += list(dict.fromkeys(l.ident for l in held + found if not self.assessor.is_read(l)))[:READ_ROUND]
            took = self.read_many(wanted, room - used) if wanted else 0
            if not took:
                break
            used += took
        return used

    def finish_need(self) -> int:
        return max(self.terminal_reserve(), len(self.checkout.lines()) + len(self.brief.items) + 1)

    def time_left(self) -> bool:
        return self.gateway.elapsed() < EPISODE_SECONDS - FINISH_SECONDS

    def prove(self) -> None:
        gateway = self.gateway
        room = gateway.steps_left() - self.finish_need() - 1
        if gateway.finished or room <= 0:
            return
        used = self.read_best(room)
        swaps = []
        rank = {'eligible': 0, 'weak': 1, 'open': 2, 'out': 3}
        for index in range(1, len(self.brief.items) + 1):
            held = self.held(index)
            best = self.best_candidate(index)
            if best is None or not held or best in held:
                continue
            kept = min(rank[self.assessor.standing(l, index)[0]] for l in held)
            if rank[self.assessor.standing(best, index)[0]] >= kept or gateway.steps_left() <= self.terminal_reserve() + len(held) + 1:
                continue
            for listing in held:
                self.uncart_line(listing.ident)
            self.cart_line(best.ident, self.brief.items[index - 1].quantity)
            swaps.append([index, best.ident])
        self.trace('prove', step=gateway.step, reads=used, swaps=swaps)

    def terminal_reserve(self) -> int:
        return max(FINISH_RESERVE, len(self.brief.items) + 1)

    def best_candidate(self, index: int) -> Listing | None:
        weak = fallback = None
        for listing in self.candidates(index):
            state = self.assessor.standing(listing, index)[0]
            if state == 'eligible':
                return listing
            if state == 'weak' and weak is None:
                weak = listing
            if state == 'open' and fallback is None:
                fallback = listing
        return weak or fallback

    def proven_choice(self, index: int, ident: str) -> Listing | None:
        return next((l for l in self.candidates(index) if l.ident != ident and self.assessor.standing(l, index)[0] == 'eligible'), None)

    def declinable(self) -> bool:
        if self.checkout.refused:
            return True
        for index in range(1, len(self.brief.items) + 1):
            if self.best_candidate(index) is not None:
                return False
        return True

    def cart_line(self, ident: str, units: int) -> bool:
        kit = self.kit
        tool = kit.roles.get('cart')
        if not tool:
            return False
        lines = kit.lines_param(tool)
        if lines:
            key, id_field, amount_field = lines
            row = {id_field: ident, **({amount_field: units} if amount_field else {})}
            args = {key: [row]}
        else:
            target, count = kit.target_param(tool), kit.count_param(tool)
            if not target:
                return False
            args = {target: ident, **({count: units} if count else {})}
            variant = self.variants.get(ident)
            listing = self.shelf.listings.get(ident)
            if not variant and listing is not None and listing.parts:
                index = self.item_of(listing)
                reasons = self.assessor.standing(listing, index)[1] if index else []
                variant = reasons[0].split()[1] if reasons and reasons[0].startswith('variant ') else None
            spare = next((k for k in kit.text_params(tool) if k != target and has_hint(k, r'\b(?:variant|variants|option|version|edition|sku|code)\b')), None)
            if variant and spare:
                args[spare] = variant
        fitted, problems = kit.fit(tool, args)
        return not problems and self.step(tool, fitted) is not None

    def uncart_line(self, ident: str) -> bool:
        kit = self.kit
        tool = kit.roles.get('uncart')
        if tool and kit.target_param(tool):
            fitted, problems = kit.fit(tool, {kit.target_param(tool): ident})
            return not problems and self.step(tool, fitted) is not None
        tool = kit.roles.get('cart')
        target, count = kit.target_param(tool), kit.count_param(tool)
        spec = kit.props(tool).get(count or '') or {}
        if tool and target and count and (number(spec.get('minimum')) or 0) <= 0:
            fitted, problems = kit.fit(tool, {target: ident, count: 0})
            return not problems and self.step(tool, fitted) is not None
        return False

    def cover(self, index: int, room: int) -> int:
        tool = self.kit.roles.get('search')
        if not tool or room <= 0:
            return 0
        item = self.brief.items[index - 1]
        query_param = self.query_param(tool)
        label_param = next((k for k in self.kit.props(tool) if has_hint(k, LABEL_HINT) and not has_hint(k, PAGE_HINT)), None)
        args = {k: v for k, v in (self.last_search.get(tool) or {}).items() if k != self.page_param(tool)}
        if label_param and item.category:
            args[label_param] = item.category
        if query_param:
            args[query_param] = item.name if label_param and item.category else (item.category or item.name)
        fitted, problems = self.kit.fit(tool, args)
        if problems:
            return 0
        _, _, used = self.search_through(tool, fitted, max(1, min(AUTO_PAGES, room // 2)))
        if not used:
            return 0
        self.trace('cover', item=index, pages=used)
        unread = [l.ident for l in self.candidates(index) if not self.assessor.is_read(l)][:READ_ROUND]
        return used + (self.read_many(unread, room - used) if unread and room > used else 0)

    def standing_left(self, index: int) -> bool:
        return any(self.assessor.is_read(l) and self.assessor.standing(l, index)[0] != 'out' for l in self.candidates(index))

    def seek(self, index: int) -> None:
        while not self.gateway.finished and not self.standing_left(index) and self.time_left():
            room = self.gateway.steps_left() - self.finish_need() - 1
            if room <= 0:
                return
            unread = [l.ident for l in self.candidates(index) if not self.assessor.is_read(l)][:READ_ROUND]
            if not (self.read_many(unread, room) if unread else self.cover(index, room)):
                return

    def terminal_act(self) -> bool:
        kit, gateway = self.kit, self.gateway
        buy = kit.roles.get('buy')
        if not buy or gateway.finished or gateway.steps_left() <= 0:
            return False
        for index in range(1, len(self.brief.items) + 1):
            self.seek(index)
        if not self.interviewer.done and kit.roles.get('ask') and gateway.steps_left() > self.terminal_reserve() + 3:
            self.interviewer.run()
        room = gateway.steps_left() - self.finish_need()
        if room > 0:
            self.read_best(room)
        basket = {}
        covered = 0
        for index in range(1, len(self.brief.items) + 1):
            listing = self.best_candidate(index)
            if listing is not None:
                basket[listing.ident] = self.brief.items[index - 1].quantity
                covered += 1
        if not basket:
            return False
        if covered < len(self.brief.items):
            self.trace('terminal_short', basket=sorted(basket), items=len(self.brief.items))
            return False
        self.trace('terminal_act', basket=sorted(basket))
        fixed = dict(kit.fixed_args.get(buy, {}))
        if self.checkout.direct_buy():
            ident, units = next(iter(basket.items()))
            target, count = kit.target_param(buy), kit.count_param(buy)
            fitted, problems = kit.fit(buy, {**fixed, target: ident, **({count: units} if count else {})})
            if problems:
                return False
            self.step(buy, fitted)
        else:
            lines = self.checkout.lines()
            for ident in [i for i in lines if i not in basket]:
                if gateway.steps_left() > sum(1 for i in basket if lines.get(i) != basket[i]) + 1:
                    self.uncart_line(ident)
            for ident, units in basket.items():
                if self.checkout.lines().get(ident) != units and gateway.steps_left() > 1:
                    self.cart_line(ident, units)
            if not self.checkout.lines() or gateway.steps_left() <= 0:
                return False
            fitted, problems = kit.fit(buy, fixed)
            if problems:
                return False
            self.step(buy, fitted)
        if gateway.finished:
            self.ending = 'bought'
        return gateway.finished

    def finish(self):
        kit, gateway = self.kit, self.gateway
        if gateway.finished or gateway.steps_left() <= 0:
            return
        if gateway.steps_left() > 1:
            self.refresh_cart()
        buy, decline = kit.roles.get('buy'), kit.roles.get('decline')
        hard = [f for f in self.checkout.faults() if 'record not read' not in f]
        if buy and self.checkout.lines() and not hard and gateway.steps_left() > 0:
            args, problems = kit.fit(buy, dict(kit.fixed_args.get(buy, {})))
            if not problems:
                self.step(buy, args)
                if gateway.finished:
                    self.ending = 'bought'
                    return
        if not gateway.finished and not self.declinable() and self.terminal_act():
            return
        ending = dict(kit.fixed_args.get(decline, {}))
        if not decline and buy and kit.shared_decline:
            decline, ending = buy, dict(kit.shared_decline)
        if decline and gateway.steps_left() > 0 and not gateway.finished:
            args, problems = kit.fit(decline, self.decline_args(decline, ending))
            if not problems:
                self.step(decline, args)
                if gateway.finished:
                    self.ending = 'declined'

    def result(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = [{'kind': 'step', **entry} for entry in self.gateway.log]
        out += self.events
        out.append({'kind': 'end', 'ending': self.ending or 'unfinished', 'steps': self.gateway.step,
                    'model_calls': self.gateway.calls, 'spend': round(self.gateway.spent, 5)})
        return out


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    episode = None
    try:
        episode = Episode(problem_data)
        return episode.run()
    except Exception as error:
        if episode is not None:
            try:
                episode.trace('error', error=f'{type(error).__name__}: {error}'[:300])
                if not episode.gateway.finished:
                    episode.finish()
                return episode.result()
            except Exception as again:
                return [{'kind': 'error', 'error': f'{type(again).__name__}: {again}'[:300]}]
        return [{'kind': 'error', 'error': f'{type(error).__name__}: {error}'[:300]}]


__all__ = ['agent_main']
