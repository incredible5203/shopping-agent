"""Shopping agent for ORO Bench worlds (public-winner fork track, build R4).

R4 is a re-implementation written against the official agent contract
(``agent_main``, ``/environment/call``, ``/inference/chat/completions``). It keeps
the behaviours that the public VENUS v10 showed to work: a model-driven tool
loop with code-side guards, questions to the shopper before committing,
store-shape learning with paging, pre-checkout checks and a guaranteed final
act. It adds the team's strengths: the request's literal terms, a checkout
backstop, separate-remover and full-selection cart support, questioning that
changes style when the shopper is confused, and order-time duties.
"""
from __future__ import annotations

import json
import math
import re
import time
from typing import Any

from src.agent.proxy_client import ProxyClient

FAST_MODEL = 'anthropic/claude-haiku-5.5'
STRONG_MODEL = 'anthropic/claude-sonnet-5.5'
BACKUP_MODEL = 'openai/gpt-6-luna'

EPISODE_SECONDS = 285.0
LOOP_SECONDS = 235.0
LLM_CALL_CAP = 58
SPEND_CAP = 0.075
STRONG_SPEND_LIMIT = 0.045
PLANNER_TURNS = 44
CHAT_CHARS = 110000
OBSERVATION_CHARS = 5000
AUTO_PAGES = 6
FINISH_RESERVE = 2


# ---------------------------------------------------------------- text helpers
def now() -> float:
    return time.monotonic()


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
    """The first JSON object in a model reply (fences and prose around it are ignored)."""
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
    """Two words that are spelling variants of each other (one edit apart, or one a long prefix of the other)."""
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


# ---------------------------------------------------------------- the gateway
class Gateway:
    """Environment steps and model calls, with the episode's step, time and spend accounting."""

    def __init__(self, binding: dict[str, Any], max_steps: int):
        self.binding = dict(binding or {})
        self.max_steps = max_steps
        self.step = 0
        self.finished = False
        self.started = now()
        self.calls = 0
        self.spent = 0.0
        self.no_credit = False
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
            for attempt in range(3):
                if not self.can_think():
                    return None
                self.calls += 1
                result = self.client('llm').post_verbose('/inference/chat/completions', body)
                data = getattr(result, 'data', None)
                if isinstance(data, dict) and data.get('choices'):
                    cost = number((data.get('usage') or {}).get('cost'))
                    self.spent += cost or 0.0
                    message = data['choices'][0].get('message') or {}
                    if message.get('content') or message.get('tool_calls'):
                        return message
                    break
                status = (getattr(result, 'error', None) or {}).get('status')
                if isinstance(data, dict) and isinstance(data.get('error'), dict):
                    status = number(data['error'].get('code'))
                if status == 402:
                    self.no_credit = True
                    return None
                if status not in (None, 408, 425, 429, 500, 502, 503, 504) or attempt == 2:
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

    def can_think(self) -> bool:
        return (not self.no_credit and self.calls < LLM_CALL_CAP and self.spent < SPEND_CAP
                and self.elapsed() < EPISODE_SECONDS - 12)

    def strong_first(self) -> list[str]:
        return [STRONG_MODEL, FAST_MODEL] if self.spent < STRONG_SPEND_LIMIT else [FAST_MODEL, BACKUP_MODEL]

    @staticmethod
    def cache_marked(model: str, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not model.startswith('anthropic/') or not messages:
            return messages
        marked = [dict(m) for m in messages]
        head = marked[0]
        if head.get('role') == 'system' and isinstance(head.get('content'), str):
            head['content'] = [{'type': 'text', 'text': head['content'], 'cache_control': {'type': 'ephemeral'}}]
        return marked


# ---------------------------------------------------------------- the tool kit
ROLE_NAMES = ('search', 'detail', 'offer', 'compare', 'ask', 'cart', 'uncart', 'cart_view', 'buy', 'decline')
CHARGE_EFFECT = re.compile(r'\b(?:buys?|purchases?|charges?|bills?|pays?)\b[^.]{0,60}\b(?:immediately|automatically|at once|right away|the (?:shopper|customer)|top result|each search|every search)\b', re.I)


class ToolKit:
    """The world's tool schemas: argument fitting, tool roles and declared effects."""

    def __init__(self, tools: list[Any]):
        self.tools = [t for t in tools or [] if isinstance(t, dict) and isinstance(t.get('function'), dict)]
        self.by_name = {t['function'].get('name'): t['function'] for t in self.tools if t['function'].get('name')}
        self.roles: dict[str, str] = {}
        self.fixed_args: dict[str, dict[str, Any]] = {}
        self.charging = {n for n, fn in self.by_name.items() if CHARGE_EFFECT.search(str(fn.get('description') or ''))}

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

    # -- argument fitting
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

    # -- argument shapes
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
        """(array argument, id field, quantity field) of a tool that takes cart lines as objects."""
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

    # -- roles
    def guess_roles(self) -> dict[str, str]:
        guessed: dict[str, str] = {}

        def take(role: str, name: str):
            if role not in guessed and name not in guessed.values():
                guessed[role] = name
        for name in self.by_name:
            text = ' '.join(tokens(name)) + ' ' + self.description(name).lower()
            if re.search(r'\b(?:abstain|decline|refuse|walk away|no match|nothing (?:fits|found)|give up|without (?:buying|a purchase))', text):
                take('decline', name)
            elif re.search(r'\b(?:checkout|check out|finali[sz]e|settle|place (?:the )?order|complete (?:the )?(?:order|purchase))', text) and not self.lines_param(name):
                take('buy', name)
            elif re.search(r'^(?:\S+ ){0,3}(?:buy|purchase)\b', ' '.join(tokens(name)) + ' ' + self.description(name).lower()) and re.search(r'\bends?\b|\bsession\b|\border\b', text) and name not in self.charging:
                take('buy', name)
        for name in self.by_name:
            if name in guessed.values():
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

    def adopt_roles(self, proposed: Any):
        guessed = self.guess_roles()
        chosen: dict[str, str] = {}
        proposed = proposed if isinstance(proposed, dict) else {}
        for role in ROLE_NAMES:
            name = proposed.get(role)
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


# ---------------------------------------------------------------- the shelf
ID_HINT = r'\b(?:id|ids|code|ref|sku|key)\b'
PRICE_HINT = r'\b(?:price|cost|amount|fee)\b'
TOTAL_HINT = r'\b(?:total|due|sum|subtotal|grand|line)\b'
STOCK_HINT = r'\b(?:stock|available|availability|instock|sold)\b|\bok\b'
LABEL_HINT = r'\b(?:category|categories|aisle|shelf|department|section|group|family)\b'
NAME_HINT = r'\b(?:name|title|label|headline)\b'
UNITS_HINT = r'\b(?:qty|quantity|units|held|wanted|how many|n|count)\b'


class Listing:
    def __init__(self, ident: str):
        self.ident = ident
        self.fields: dict[str, Any] = {}
        self.facts: dict[str, Any] = {}
        self.full = False
        self.seen_step = 0

    def merge(self, record: dict[str, Any], full: bool, step: int):
        for key, value in record.items():
            if isinstance(value, dict):
                scalars = {k: v for k, v in value.items() if isinstance(v, (str, int, float, bool)) and v is not None}
                if len(scalars) >= 2 and not any(isinstance(v, dict) for v in value.values()):
                    self.facts.update(scalars)
                    full = True
            elif isinstance(value, (str, int, float, bool)) or value is None:
                self.fields[key] = value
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
    """What the store has shown: listings, paging values and the cart."""

    def __init__(self):
        self.listings: dict[str, Listing] = {}
        self.order: list[str] = []
        self.cart: dict[str, int] = {}
        self.cart_total: float | None = None
        self.cart_known = False
        self.cart_step = 0
        self.gone: set[str] = set()
        self.pages: dict[str, dict[str, Any]] = {}

    @staticmethod
    def ident_of(record: dict[str, Any]) -> str | None:
        for key, value in record.items():
            if isinstance(value, str) and has_hint(key, ID_HINT) and 2 < len(value) <= 64 and ' ' not in value.strip():
                return value.strip()
        return None

    def records(self, observation: Any, depth: int = 0) -> list[tuple[dict[str, Any], bool]]:
        """Listing-like dictionaries in an observation, with whether each sits in a list."""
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
        for record, listed in self.records(observation):
            if any(has_hint(k, UNITS_HINT) for k in record) and not any(has_hint(k, NAME_HINT + '|' + LABEL_HINT) for k in record if not has_hint(k, ID_HINT)):
                continue  # a cart line, not a listing
            ident = self.ident_of(record)
            if not ident:
                continue
            listing = self.listings.get(ident)
            if listing is None:
                listing = self.listings[ident] = Listing(ident)
                self.order.append(ident)
            listing.merge(record, full_view and not listed, step)
            if listing.in_stock() is False:
                self.gone.add(ident)
            elif listing.in_stock() is True:
                self.gone.discard(ident)
            seen.append(ident)
        return seen

    def read_cart(self, observation: Any, step: int) -> bool:
        """Cart lines from a cart-shaped result; returns whether the result described the cart."""
        if not isinstance(observation, dict):
            return False
        for key, value in observation.items():
            if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
                continue
            if value and not all(any(has_hint(k, UNITS_HINT) for k in row) for row in value):
                continue
            if not value and not has_hint(key, r'\b(?:line|lines|selection|cart|contents|items|trolley|basket|bag)\b'):
                continue
            cart: dict[str, int] = {}
            for row in value:
                ident = self.ident_of(row)
                units = next((number(v) for k, v in row.items() if has_hint(k, UNITS_HINT) and number(v) is not None), None)
                if ident:
                    cart[ident] = int(units) if units else 1
            self.cart, self.cart_known, self.cart_step = cart, True, step
            self.cart_total = next((number(v) for k, v in observation.items() if has_hint(k, r'\b(?:total|due|sum|grand)\b') and number(v) is not None), None)
            return True
        return False

    def note_page(self, tool: str, args: dict[str, Any], observation: Any, page_param: str | None) -> tuple[str, Any, int | None, int]:
        """Paging facts of a search result: (message, next value, reported total, rows seen for this query)."""
        if not isinstance(observation, dict):
            return '', None, None, 0
        rows = next((v for v in observation.values() if isinstance(v, list) and v and all(isinstance(x, dict) for x in v)), [])
        token = next((v for k, v in observation.items() if has_hint(k, r'\b(?:next|further|token|cursor|more|continuation)\b')
                      and isinstance(v, (str, int)) and not isinstance(v, bool) and v != ''), None)
        total = next((int(v) for k, v in observation.items() if isinstance(v, int) and not isinstance(v, bool)
                      and has_hint(k, r'\b(?:count|total|matches|found|hits)\b')), None)
        query = tool + compact({k: v for k, v in sorted(args.items()) if k != page_param})
        book = self.pages.setdefault(query, {'tokens': [], 'ids': set(), 'short': None})
        book['ids'].update(i for i in (self.ident_of(r) for r in rows) if i)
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
        return '; '.join(notes), token, total, len(book['ids'])

    def mark_short(self, tool: str, args: dict[str, Any], page_param: str | None, total: int, seen: int):
        query = tool + compact({k: v for k, v in sorted(args.items()) if k != page_param})
        self.pages.setdefault(query, {'tokens': [], 'ids': set(), 'short': None})['short'] = (total, seen)

    def short_searches(self) -> list[tuple[str, Any]]:
        return [(q, b['short']) for q, b in self.pages.items() if b.get('short')]


# ---------------------------------------------------------------- the brief
MONEY_TERM = re.compile(r'(?P<cur>[$€£])\s*(?P<lead>\d[\d,]*(?:\.\d+)?)|(?P<num>\d[\d,]*(?:\.\d+)?)\s*(?P<unit>(?:us\s+)?cents?|dollars?|usd|euros?|eur|pounds?|gbp)\b', re.I)
SPEND_WORDS = re.compile(r'\b(?:budget|spend|spending|pay|afford|cap|limit|ceiling|at most|up to|no more than|maximum|max|over|under|below|less than|within|total)\b', re.I)
STRICT_WORDS = re.compile(r'\b(?:under|below|less than|strictly)\b', re.I)
SMALL_NUMBERS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10}
MESSAGE_TERM = re.compile(r'\b(?P<n>\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:\w+\s+){0,2}?(?:messages?|questions?)\b', re.I)

PLAN_PROMPT = """Read a shopper's request for an online store and the store's tools. Answer with ONE compact JSON object and nothing else, with these keys.

"items": one entry per distinct product to buy: {"name": the product in the request's words, "category": the store's category label for it if the request or a tool names one (copy it exactly), else "", "quantity": units of that one listing (1 if not stated; a pair or set sold as one listing is 1), "needs": the firm requirements on that product, each written "property: rule"}.
  How to write needs: use the request's own property word and its exact value, limit, exclusion or list ("a 12-inch blade" -> "blade length: 12 inch"; "anything but red" -> "colour: not red"; "steel or brass" -> "material: steel or brass"). When the request names a value outright and then explains it, the named value is the rule and the explanation goes after it in parentheses. A requirement whose value must be read from another listing stays one need that keeps the whole description of that listing. Never put price, budget, stock or quantity into needs. Background story (who it is for, why, where it will be used) is not a need unless it states a property's value.
"budget": the most the shopper will pay as a number in the request's unit, or null. "budget_unit": that unit in words, or null. "budget_scope": "total", "each" or null.
"pick": "cheapest" when the lowest price or total is asked for, "most" or "least" for the extreme of some measure, else "any". "pick_measure": that measure, or "".
"messages": how many messages the shopper allows the agent to send, or null.
"steps": how many steps or tool calls the request allows, or null.
"duties": steps the request requires besides finding and buying, each {"when": "choose" (before choosing), "order" (right before checking out) or "end" (just before ending without a purchase), "kind": "approval" (get the shopper's OK), "tell" (tell the shopper something, such as the total), "ask" (check something with the shopper), "read" (look at something first) or "other", "what": at most 15 words, "message": for an "ask", "tell" or "approval" step done before choosing, the short plain message to the shopper that carries it out, else ""}. [] when there are none. Requirements, budget, limits and how to end when nothing fits are not duties.
"quiet_decline": true when the request says not to suggest or name alternatives if nothing fits, false when it asks for them, else null.
"decline_words": the exact words the request wants used when nothing fits, or null.
"wishes": things the shopper would merely like.
"roles": the exact tool name for each job, or null: "search" (finds listings), "detail" (one listing's attributes), "offer" (one listing's current price and stock, when another tool than "detail"), "compare" (several listings at once), "ask" (message to the shopper), "cart" (puts listings in the cart or sets their quantities), "uncart" (takes a listing out, when a tool other than "cart"), "cart_view" (shows the cart), "buy" (checks out), "decline" (ends without buying).
"buy_args": fixed arguments the "buy" tool needs to check out, else {}. "decline_args": fixed arguments the "decline" tool needs to end without buying, else {}.
"""

REPLY_PROMPT = """An assistant asked a shopper the question below about the items being bought. Read the shopper's reply and answer with ONE compact JSON object and nothing else:
{"needs": [{"item": item number, "need": "property: rule"}] for every firm requirement the reply states (keep its exact value, limit, exclusion or list; a requirement read from another listing stays one need with that listing's description),
 "no_preference": [the properties the shopper said they do not mind, leaving out any property already among the requirements so far; not minding never removes a listed requirement],
 "unclear": true when the reply shows the shopper did not understand the question or asks for it again or more simply,
 "one_at_a_time": true when the reply asks for fewer questions per message,
 "approved": true when the reply approves what was proposed, false when it refuses it, null otherwise,
 "changes": [only a change the shopper states outright, such as a new budget or dropping a requirement they name, in at most 15 words each]}
"""

REVIEW_PROMPT = """You check a shopping cart just before checkout. Using only the records and the evidence table below, decide whether the cart is exactly right.
Rules: the attribute whose key names a requirement's property (by that name, a spelling variant or a plain synonym, such as closure for fastening) decides it, and an attribute that states something else fails it; keys for other properties decide nothing; values match by their words, case, plural, synonyms and converted units, and a narrower value of the same kind meets a broader one; a qualified figure (base, peak, maximum, nominal and the like) meets only a requirement about that qualifier; limits include their edge; with no attribute for the property, the wanted value stated under a related attribute (an occasion, a style list, a features list) or in the title or description counts; judge an exclusion by the words of the attribute alone, so a value that does not name the excluded thing meets it, without outside knowledge of what a value is made of or belongs to; a value written as a negation ("not X") never meets a positive requirement and meets an exclusion only when it negates that same value; a NOT stays a NOT, any option of an OR is enough, a closed list allows only its members. Each requested item must be one cart line at its quantity, nothing else may be in the cart, nothing may be out of stock, and price times quantity summed over the lines must stay within the budget. When the pick rule is cheapest, most or least and another listing shown clearly fits everything and beats the cart's choice, the cart is wrong.
Answer with ONE compact JSON object and nothing else: {"ok": true or false, "problems": ["short, concrete problem", ...], "better": [listing ids that should replace a cart line, best first]}. Say ok=false only for a problem the records clearly show or a requirement no record addresses.
"""

GUIDE = """You are Tally, a shopping assistant working for one shopper in an online store. You act only through the store's tools. Each tool call costs one step from a fixed allowance; thinking is free.

How the episode is scored: 1 only when it ends right, otherwise 0. It ends right in one of two ways. Either you check out a cart holding each requested item as its own line at the requested quantity, every listing meeting every requirement in force, nothing out of stock, and a total within the budget. Or, only when nothing in the store meets everything, you end without buying in the way the request asks.

How to work:
1. Find candidates with the search tool. Short queries work best: the product noun plus one or two required values. When a choice depends on every row (cheapest, most, least), page through the result with exactly the value the store gives for the next page; Tally fetches a few further pages of such results by itself. A filtered search that returns nothing usually means the label or parameter is wrong: retry with the label exactly as rows show it.
2. Check candidates on their full record. A result row is a summary, so open the full record of anything you may buy. The attribute that names a requirement's property decides it: if it says something else, the listing fails, whatever the title says. Attributes about other properties prove nothing. Values match by their words (case, plural, synonyms, converted units); a narrower value of the same kind meets a broader one; a qualified figure (base, peak, maximum, nominal and the like) only meets a requirement about that same qualifier; limits include their edge. With no attribute for the property, the wanted value under a related attribute (an occasion, a style or features list) or in the title or description counts. Judge an exclusion by the attribute's own words: a value that does not name the excluded thing meets it; do not reason about what a value is made of. A value written as a negation ("not X") only says what the listing is not: it never meets a positive requirement, and it meets an exclusion only when it negates that same excluded value. The category label decides the kind of product.
3. Keep each requirement's form: an exclusion stays hard, any option of an either/or list is enough, a closed list allows only its members. Wishes only break ties. A requirement that takes its value from another listing is resolved first by opening that listing's page (and any page it sends you on to).
4. Choose: for cheapest, the lowest-priced listing among all that fit; for most or least, the extreme one on the stated measure (a listing that does not state it cannot win); otherwise the first listing that meets everything. Do not spend steps looking for something better.
5. Cart early: once a listing is verified (and compared, for cheapest, most or least), put it in the cart at the requested quantity. One line per requested item and nothing else.
6. Tally's interviewer handles questions to the shopper; do not message the shopper yourself. Steps the request requires before ordering (an approval, telling the total) are done by Tally when you call the checkout.
7. Changes arrive inside tool results: a new budget, a dropped or added requirement, a price change, a listing gone, a refused checkout or ending. Apply them (the ledger shows what is in force), fix the cart and finish again.
8. Finish with the checkout call on its own. End without buying only after real searching has found nothing that meets everything; running low on steps is not such a reason. Keep any closing remark short and name no listing.
Every reply must call at least one tool. Keep your text to a sentence or two: what you know and what you do next.
"""


class Item:
    def __init__(self, name: str, category: str, quantity: int, needs: list[str]):
        self.name = name or 'item'
        self.category = category or ''
        self.quantity = max(1, quantity)
        self.needs = [n for n in needs if n]
        self.dropped: list[str] = []
        self.open_props: set[str] = set()

    def live_needs(self) -> list[str]:
        return [n for n in self.needs if n not in self.dropped]


class Brief:
    """The request as the agent works with it: items, needs, budget, pick rule, limits and duties."""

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
            needs = [str(n).strip() for n in as_list(entry.get('needs')) if str(n).strip()
                     and not has_hint(str(n).split(':', 1)[0], r'\b(?:stock|availability|available|price|budget|cost|quantity|qty)\b')]
            self.items.append(Item(str(entry.get('name') or '').strip(), str(entry.get('category') or '').strip(),
                                   int(quantity) if quantity and quantity > 0 else 1, needs))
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
                when = duty.get('when') if duty.get('when') in ('choose', 'order', 'end') else 'order'
                kind = duty.get('kind') if duty.get('kind') in ('approval', 'tell', 'ask', 'read', 'other') else 'other'
                self.duties.append({'when': when, 'kind': kind, 'what': str(duty['what']).strip(),
                                    'message': str(duty.get('message') or '').strip()})
        self.quiet_decline = plan.get('quiet_decline') if isinstance(plan.get('quiet_decline'), bool) else None
        words = plan.get('decline_words')
        self.decline_words = words.strip() if isinstance(words, str) and words.strip() else None
        self.wishes = [str(w) for w in as_list(plan.get('wishes')) if str(w).strip()]
        self.read_literal_terms()

    def sentences(self) -> list[str]:
        return [s.strip() for s in re.split(r'(?<=[.!?;])\s+|\n+', self.request) if s.strip()]

    def read_literal_terms(self):
        """The request's own money and message terms, checked against what the plan read."""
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
        counts = [c for c in counts if c is not None]
        if len(set(counts)) == 1:
            self.literal['messages'] = counts[0]
            if self.message_limit is None or counts[0] < self.message_limit:
                self.message_limit = counts[0]

    def ledger(self) -> str:
        lines = []
        for index, item in enumerate(self.items, 1):
            head = f'item {index}: {item.name}' + (f' (category {item.category})' if item.category else '') + f', quantity {item.quantity}'
            needs = item.live_needs()
            head += '; requirements: ' + ('; '.join(needs) if needs else 'none beyond the kind of product')
            if item.dropped:
                head += '; no longer required: ' + '; '.join(item.dropped)
            if item.open_props:
                head += '; left open by the shopper (this never removes a requirement above): ' + ', '.join(sorted(item.open_props))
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
            lines.append(f"required step ({duty['when']}, {duty['kind']}): {duty['what']}")
        if self.quiet_decline:
            lines.append('if nothing fits: end without naming or suggesting any listing')
        for note in self.notes[-5:]:
            lines.append(f'change from the store or shopper: {note}')
        return '\n'.join('- ' + line for line in lines)


# ---------------------------------------------------------------- the interviewer
UNCLEAR_CUE = re.compile(r"\b(?:again|repeat|simpler|simply|shorter|plainer|plain words|understand|follow(?:ing)?|confus\w*|lost|meaning|catch|another way|what was that|pardon)\b", re.I)
PACING_CUE = re.compile(r"\b(?:one at a time|one by one|one (?:question|thing|query) (?:at a time|per|each)|in turns?|separately|the first (?:one|question|thing|bit|part)|first (?:one|question|thing) only|too many|fewer questions)\b", re.I)


class Interviewer:
    """Questions to the shopper: few properties per message, one when the shopper struggles, plain words after confusion."""

    def __init__(self, episode: 'Episode'):
        self.episode = episode
        self.sent = 0
        self.done = False
        self.single = False
        self.plain = False
        self.asked: set[tuple[int, str]] = set()

    def messages_left(self) -> int:
        limit = self.episode.brief.message_limit
        return max(0, (3 if limit is None else limit) - self.sent)

    def reserve(self) -> int:
        return sum(1 for d in self.episode.brief.duties if d['when'] in ('order', 'end') and d['kind'] in ('approval', 'tell', 'ask'))

    def early_duties(self) -> str:
        """Questions the request wants asked before choosing (or before any search), sent before any store action."""
        episode = self.episode
        lines = []
        for duty in episode.brief.duties:
            if duty['when'] != 'choose' or duty['kind'] not in ('ask', 'tell', 'approval') or self.messages_left() <= 0:
                continue
            text = duty.get('message') or f"Before I start: {duty['what'].rstrip('.?')}?"
            reply = self.send(text)
            if reply is None:
                break
            heard = self.understand(text, reply)
            self.apply(heard, 1)
            episode.trace('early_duty', duty=duty['kind'])
            lines.append(f'Q: {text}\nA: {reply}')
        if not lines:
            return ''
        return "Tally asked the shopper first, as the request requires:\n" + '\n'.join(lines)

    def open_properties(self, index: int, item: Item) -> list[str]:
        """Properties the item's listings carry that the request leaves open, most varied first."""
        settled_names = [n.split(':', 1)[0] for n in item.live_needs()] + list(item.open_props)
        values: dict[str, set[str]] = {}
        names: dict[str, str] = {}
        for listing in self.episode.shelf.listings.values():
            if not self.episode.belongs(listing, index):
                continue
            for key, value in listing.facts.items():
                words = ' '.join(sorted(key_words(key)))
                if not words or any(same_property(key, name) for name in settled_names) or has_hint(key, ID_HINT + '|' + PRICE_HINT + '|' + STOCK_HINT + r'|\b(?:option|options|warranty|shipping|condition|origin)\b'):
                    continue
                values.setdefault(words, set()).add(str(value).lower())
                names.setdefault(words, re.sub(r'[_\-]+', ' ', str(key)).strip().lower())
        ranked = sorted(values, key=lambda k: (-len(values[k]), k))
        return [names[k] for k in ranked if (index, k) not in self.asked]

    def question(self, item: Item, props: list[str]) -> str:
        if not props:
            return f'Is there anything else the {item.name} must have that you have not mentioned yet?'
        if self.plain:
            return f'Simple question: which {props[0]} do you want for the {item.name}?'
        if len(props) == 1:
            return f'For the {item.name}, do you need a particular {props[0]}? If so, which?'
        return f"For the {item.name}, do you need a particular {', '.join(props[:-1])} or {props[-1]}? Tell me only the ones that matter."

    def run(self) -> str:
        """Ask before the first commitment; returns a summary for the planner."""
        self.done = True
        episode = self.episode
        if not episode.kit.roles.get('ask') or not episode.kit.text_params(episode.kit.roles.get('ask')):
            return ''
        queue: list[tuple[int, list[str]]] = []
        for index, item in enumerate(episode.brief.items, 1):
            queue.append((index, self.open_properties(index, item)))
        lines: list[str] = []
        retried: set[tuple[int, str]] = set()
        while queue and self.messages_left() - self.reserve() > 0 and episode.gateway.steps_left() > FINISH_RESERVE + 3 and not episode.gateway.finished:
            index, props = queue[0]
            item = episode.brief.items[index - 1]
            budget = self.messages_left() - self.reserve()
            remaining = sum(max(1, len(p)) for _, p in queue)
            size = 1 if self.single or self.plain else max(1, min(3, math.ceil(remaining / max(1, budget))))
            chosen = props[:size]
            text = self.question(item, chosen)
            reply = self.send(text)
            if reply is None:
                break
            for prop in chosen:
                self.asked.add((index, ' '.join(sorted(key_words(prop)))))
            heard = self.understand(text, reply)
            gained = self.apply(heard, index)
            lines.append(f'Q: {text}\nA: {reply}')
            unclear = bool(heard.get('unclear')) or (not gained and bool(UNCLEAR_CUE.search(reply)))
            pacing = bool(heard.get('one_at_a_time')) or bool(PACING_CUE.search(reply))
            rest = [p for p in props if p not in chosen]
            if unclear and chosen:
                self.single, self.plain = True, True
                episode.trace('interview_unclear', size=len(chosen))
                if (index, chosen[0]) not in retried:
                    retried.add((index, chosen[0]))
                    self.asked.discard((index, ' '.join(sorted(key_words(chosen[0])))))
                    queue[0] = (index, [chosen[0]] + rest)
                    continue
            elif pacing and len(chosen) > 1:
                self.single = True
                episode.trace('interview_single', size=len(chosen))
                queue[0] = (index, chosen[1:] + rest)
                continue
            if rest:
                queue[0] = (index, rest)
            else:
                queue.pop(0)
        if not lines:
            return ''
        summary = "Tally's interviewer asked the shopper (each message used one step):\n" + '\n'.join(lines)
        return summary + '\nRequirements now in force:\n' + episode.brief.ledger()

    def send(self, text: str) -> str | None:
        episode = self.episode
        tool = episode.kit.roles.get('ask')
        param = next(iter(episode.kit.text_params(tool)), None)
        if not tool or not param:
            return None
        args, problems = episode.kit.fit(tool, {param: text})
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

    def understand(self, question: str, reply: str) -> dict[str, Any]:
        episode = self.episode
        items = '\n'.join(f'item {n}: {i.name}; requirements so far: ' + ('; '.join(i.live_needs()) or 'none') for n, i in enumerate(episode.brief.items, 1))
        prompt = REPLY_PROMPT + '\nITEMS:\n' + items + '\n\nQUESTION:\n' + question + '\n\nREPLY:\n' + reply
        return episode.gateway.ask_json(prompt, [FAST_MODEL, BACKUP_MODEL], 900) or {}

    def apply(self, heard: dict[str, Any], index: int, changes: bool = False) -> bool:
        """Adds what a reply established. Only a reply to a proposal (changes=True) may change the request."""
        brief = self.episode.brief
        gained = False
        for entry in as_list(heard.get('needs')):
            if not isinstance(entry, dict) or not str(entry.get('need') or '').strip():
                continue
            target = number(entry.get('item'))
            slot = int(target) - 1 if target and 1 <= target <= len(brief.items) else index - 1
            need = str(entry['need']).strip()
            if need not in brief.items[slot].needs:
                brief.items[slot].needs.append(need)
                gained = True
        item = brief.items[index - 1]
        for prop in as_list(heard.get('no_preference')):
            name = str(prop).strip().lower()
            if name and not any(same_property(name, n.split(':', 1)[0]) for n in item.live_needs()):
                item.open_props.add(name)
                gained = True
        for change in as_list(heard.get('changes')) if changes else []:
            if str(change).strip():
                brief.notes.append(str(change).strip())
                gained = True
        return gained


# ---------------------------------------------------------------- checkout
class Checkout:
    """What happens between the planner's checkout call and the store: backstop, review and order-time duties."""

    def __init__(self, episode: 'Episode'):
        self.episode = episode
        self.holds: set[str] = set()
        self.reviewed: dict[str, bool] = {}
        self.cheap_held = False
        self.declined_held = False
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
        if episode.kit.roles.get('detail'):
            for ident in lines:
                listing = shelf.listings.get(ident)
                if listing is not None and not listing.full:
                    found.append(f'{ident} full record not read yet')
        return found

    def evidence(self) -> str:
        episode = self.episode
        rows = []
        for ident in self.lines():
            listing = episode.shelf.listings.get(ident)
            if listing is None:
                continue
            facts = listing.all_facts()
            for index, item in enumerate(episode.brief.items, 1):
                if len(episode.brief.items) > 1 and not episode.belongs(listing, index):
                    continue
                for need in item.live_needs():
                    want = key_words(need.split(':', 1)[0])
                    if not want:
                        continue
                    keys = [k for k in facts if want <= key_words(k) or (key_words(k) and key_words(k) <= want)]
                    shown = '; '.join(f'{k} = {clip(str(facts[k]), 80)}' for k in keys[:3]) if keys else 'no attribute names it'
                    rows.append(f'- {ident} | {need} | {shown}')
        return '\n'.join(rows[:40])

    def review(self) -> dict[str, Any] | None:
        episode = self.episode
        key = compact(sorted(self.lines().items())) + episode.brief.ledger()
        if key in self.reviewed or not episode.gateway.can_think() or episode.gateway.spent > SPEND_CAP * 0.8:
            return None
        records = '\n'.join(episode.shelf.listings[i].summary() + ' | ' + clip(episode.shelf.listings[i].all_facts(), 900)
                            for i in self.lines() if i in episode.shelf.listings)
        others = ''
        if episode.brief.pick in ('cheapest', 'most', 'least'):
            others = '\n\nOTHER LISTINGS SEEN:\n' + '\n'.join(episode.shelf.listings[i].summary() for i in episode.shelf.order[-15:] if i not in self.lines())
        prompt = (REVIEW_PROMPT + '\nREQUEST:\n' + episode.brief.request + '\n\nREQUIREMENTS IN FORCE:\n' + episode.brief.ledger()
                  + '\n\nCART: ' + ', '.join(f'{i} x{u}' for i, u in self.lines().items()) + '\n\nRECORDS:\n' + records
                  + '\n\nEVIDENCE TABLE (cart listing | requirement | attributes that name its property):\n' + (self.evidence() or '(none)') + others)
        verdict = episode.gateway.ask_json(prompt, episode.gateway.strong_first(), 1500)
        if not isinstance(verdict, dict) or not isinstance(verdict.get('ok'), bool):
            verdict = episode.gateway.ask_json(prompt, [BACKUP_MODEL], 1500)
        if isinstance(verdict, dict) and isinstance(verdict.get('ok'), bool):
            self.reviewed[key] = verdict['ok']
            episode.trace('review', ok=verdict['ok'])
            return verdict
        episode.trace('review', ok=None)
        return None

    def hold(self) -> str:
        """A reason to hold the planner's checkout back, or '' to go ahead."""
        episode = self.episode
        if not self.direct_buy() and episode.gateway.step > episode.shelf.cart_step and episode.gateway.steps_left() > FINISH_RESERVE + 1:
            episode.refresh_cart()
        faults = self.faults()
        unread = [f for f in faults if 'record not read' in f]
        if unread and len(unread) == len(faults) and episode.gateway.steps_left() > len(unread) + FINISH_RESERVE:
            for ident in list(self.lines()):
                listing = episode.shelf.listings.get(ident)
                if listing is not None and not listing.full:
                    episode.read_full(ident)
            faults = self.faults()
        episode.trace('settle_check', faults=faults)
        mark = compact(sorted(self.lines().items())) + '|' + compact(faults)
        if faults and mark not in self.holds:
            self.holds.add(mark)
            return 'Not run yet (no step used). The checkout check found: ' + '; '.join(faults) + '. Fix the cart, then check out again.'
        if episode.brief.pick in ('cheapest', 'most', 'least') and episode.shelf.short_searches() and not self.cheap_held and episode.gateway.steps_left() > FINISH_RESERVE + 3:
            self.cheap_held = True
            episode.trace('cheapest_hold')
            return ('Not run yet (no step used). The request asks for the ' + episode.brief.pick + ' fitting listing, but some searches '
                    'were not seen in full. Page on with the value the store gave, or search again in other words (the product noun '
                    'alone, the category label, or one required value with the noun), then check out the best fitting listing.')
        verdict = self.review() if episode.gateway.steps_left() > 1 else None
        if verdict and verdict.get('ok') is False:
            mark = 'review|' + compact(sorted(self.lines().items()))
            if mark not in self.holds:
                self.holds.add(mark)
                better = [str(b) for b in as_list(verdict.get('better')) if str(b) in episode.shelf.listings][:3]
                text = 'Not run yet (no step used). A careful review says the cart is not right yet: ' + '; '.join(str(p) for p in as_list(verdict.get('problems'))[:4])
                if better:
                    text += '. Listings that look better: ' + ', '.join(better)
                return text + '. Fix the cart, or re-read the records if the review is wrong, then check out again.'
        return ''

    def duties(self, when: str) -> str:
        """Order-time or end-time duties that need a message: approval and telling the shopper."""
        episode = self.episode
        pending = [d for d in episode.brief.duties if d['when'] == when and d['kind'] in ('approval', 'tell', 'ask') and d['what'] not in self.duties_done]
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
        if when == 'end':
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
        changed = interviewer.apply(heard, 1, changes=True)
        if heard.get('approved') is False or (changed and heard.get('approved') is not True):
            return f'Not run yet. Tally told the shopper: "{text}" The shopper replied: "{reply}". Apply what they said, fix the cart, then finish again.'
        return ''


# ---------------------------------------------------------------- the episode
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
        self.interviewer = Interviewer(self)
        self.checkout = Checkout(self)
        self.chat: list[dict[str, Any]] = []
        self.events: list[dict[str, Any]] = []
        self.reads: dict[str, tuple[int, Any]] = {}
        self.searches = 0
        self.decline_pushes = 0
        self.ending = ''

    def trace(self, kind: str, **detail: Any):
        self.events.append({'kind': kind, 'step': self.gateway.step, **detail})

    # -- reading the request
    def plan(self):
        prompt = PLAN_PROMPT + '\nTOOLS:\n' + self.kit.catalogue() + '\n\nREQUEST:\n' + self.brief.request
        if self.view.get('opening') is not None:
            prompt += '\n\nWHAT THE STORE SHOWS FIRST:\n' + clip(self.view.get('opening'), 1500)
        plan = self.gateway.ask_json(prompt, [FAST_MODEL, STRONG_MODEL, BACKUP_MODEL], 3000) or {}
        self.brief.adopt(plan)
        self.kit.adopt_roles(plan.get('roles'))
        for role, key in (('buy', 'buy_args'), ('decline', 'decline_args')):
            if isinstance(plan.get(key), dict) and self.kit.roles.get(role):
                self.kit.fixed_args[self.kit.roles[role]] = plan[key]
        if self.brief.step_limit and self.brief.step_limit < self.gateway.max_steps:
            self.gateway.max_steps = self.brief.step_limit
        self.trace('plan', roles=dict(self.kit.roles), items=len(self.brief.items), literal=dict(self.brief.literal),
                   charging=sorted(self.kit.charging))

    # -- environment steps with bookkeeping
    def step(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        if name in self.kit.charging and name != self.kit.roles.get('buy'):
            self.trace('blocked_charging_tool', tool=name)
            return None
        result = self.gateway.act(name, args)
        if result is None:
            return None
        observation = result.get('observation')
        role = self.kit.role_of(name)
        self.shelf.absorb(observation, self.gateway.step, role in ('detail', 'offer', 'compare') or role is None)
        if role in ('cart', 'uncart', 'cart_view', 'buy'):
            self.shelf.read_cart(observation, self.gateway.step)
        return result

    def refresh_cart(self):
        tool = self.kit.roles.get('cart_view')
        if tool and self.gateway.steps_left() > FINISH_RESERVE and not self.kit.required(tool):
            self.step(tool, {})

    def read_full(self, ident: str):
        tool = self.kit.roles.get('detail') or self.kit.roles.get('offer')
        param = self.kit.target_param(tool) if tool else None
        if tool and param:
            args, problems = self.kit.fit(tool, {param: ident})
            if not problems:
                self.step(tool, args)

    def belongs(self, listing: Listing, index: int) -> bool:
        items = self.brief.items
        if len(items) <= 1:
            return True
        label = key_words(listing.label())
        own = key_words(items[index - 1].category) | key_words(items[index - 1].name)
        if label and own and label & own:
            return True
        return not any(label & (key_words(i.category) | key_words(i.name)) for i in items if i is not items[index - 1])

    # -- what the planner sees
    def status(self) -> str:
        brief, gateway = self.brief, self.gateway
        parts = [f'[Tally] step {gateway.step} of {gateway.max_steps} used, {gateway.steps_left()} left.']
        if self.kit.roles.get('ask'):
            parts.append(f'Messages to the shopper used: {self.interviewer.sent}' + (f' of {brief.message_limit}' if brief.message_limit is not None else '') + '.')
        cart = self.checkout.lines()
        parts.append('Cart: ' + (', '.join(f'{i} x{u}' for i, u in cart.items()) if cart else 'empty') + '.')
        if gateway.steps_left() <= FINISH_RESERVE + 2:
            parts.append('Few steps are left: hold the right lines in the cart and check out now.')
        parts.append('[ledger]\n' + brief.ledger())
        return '\n'.join(parts)

    def evidence_lines(self, idents: list[str]) -> str:
        lines = []
        for ident in idents[:4]:
            listing = self.shelf.listings.get(ident)
            if listing is None or not listing.full:
                continue
            facts = listing.all_facts()
            for item in self.brief.items:
                for need in item.live_needs():
                    want = key_words(need.split(':', 1)[0])
                    keys = [k for k in facts if want and (want <= key_words(k) or (key_words(k) and key_words(k) <= want))]
                    if keys:
                        lines.append(f'[evidence] {ident} | {need} | ' + '; '.join(f'{k} = {clip(str(facts[k]), 60)}' for k in keys[:2]))
        return '\n'.join(lines[:12])

    # -- the planner's calls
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
            return 'Not run (no step used): this tool says it charges the shopper or buys at once, so Tally only calls it to check out.'
        if role in ('buy', 'decline'):
            args = {**self.kit.fixed_args.get(name, {}), **args}
        args, problems = self.kit.fit(name, args)
        if problems:
            return 'Not run (no step used): ' + '; '.join(problems[:5]) + '.'
        if role == 'ask':
            if not self.interviewer.done:
                summary = self.interviewer.run()
                return 'Not run (no step used): the interviewer asked the shopper instead.\n' + (summary or 'There was nothing it could ask.')
            if self.interviewer.messages_left() - self.interviewer.reserve() <= 0:
                return 'Not run (no step used): no message to the shopper is left beyond those kept for required steps.'
        finishing = role in ('buy', 'decline')
        if finishing and batch > 1:
            return 'Not run (no step used): send the checkout or ending call on its own, after reading your other results.'
        if role in ('cart', 'uncart', 'buy') and not self.interviewer.done and self.kit.roles.get('ask') and self.gateway.steps_left() > 8:
            summary = self.interviewer.run()
            if summary:
                return 'Not run (no step used): the shopper was asked first.\n' + summary
        if not finishing and role not in ('cart', 'uncart', 'cart_view', 'detail', 'offer') and self.gateway.steps_left() <= FINISH_RESERVE:
            return 'Not run (no step used): the last steps are kept for the cart and the checkout.'
        if role in ('detail', 'offer', 'compare'):
            earlier = self.reads.get(name + compact(sorted(args.items())))
            if earlier and earlier[0] >= self.shelf.cart_step:
                return f'Not run (no step used): the same call at step {earlier[0]} returned this, and nothing has changed since:\n' + clip(earlier[1], OBSERVATION_CHARS)
        if role == 'buy':
            if self.checkout.direct_buy():
                self.checkout.take_direct(args)
            held = self.checkout.hold() or self.checkout.duties('order')
            if held:
                return held + '\nCart now: ' + (', '.join(f'{i} x{u}' for i, u in self.checkout.lines().items()) or 'empty')
        if role == 'decline':
            held = self.decline_hold() or self.checkout.duties('end')
            if held:
                return held
            args = self.decline_args(name, args)
        result = self.step(name, args)
        if result is None:
            return 'The call failed (network, server or a blocked tool). You may try again.'
        if role == 'ask':
            self.interviewer.sent += 1
        observation = result.get('observation')
        text = clip(observation, OBSERVATION_CHARS)
        if role in ('search', 'detail', 'offer', 'compare'):
            self.reads[name + compact(sorted(args.items()))] = (self.gateway.step, observation)
        if role == 'search':
            self.searches += 1
            text += self.after_search(name, args, observation)
        if role in ('detail', 'offer', 'compare'):
            evidence = self.evidence_lines([i for i in (self.shelf.ident_of(r) for r, _ in self.shelf.records(observation)) if i])
            if evidence:
                text += '\n' + evidence
        if finishing and self.gateway.finished:
            self.ending = 'bought' if role == 'buy' else 'declined'
        elif finishing:
            self.brief.notes.append(('the checkout' if role == 'buy' else 'the ending') + ' was answered: ' + clip(observation, 500))
            text += '\n[Tally] That did not end the episode. Read what the store or shopper said, apply it, and finish again.'
        return text

    def after_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        page_param = next((k for k in self.kit.props(name) if has_hint(k, r'\b(?:token|cursor|page|offset|start|from|after|further|next|continuation|begin)\b')), None)
        note, token, total, seen = self.shelf.note_page(name, args, observation, page_param)
        extra, pages = '', 0
        while (self.brief.pick in ('cheapest', 'most', 'least') and token is not None and page_param and total is not None and seen < total
               and pages < AUTO_PAGES and self.gateway.steps_left() > FINISH_RESERVE + 8):
            more, problems = self.kit.fit(name, {**args, page_param: token})
            if problems:
                break
            result = self.step(name, more)
            if result is None:
                break
            pages += 1
            page = result.get('observation')
            extra += f'\n[Tally] Next page ({page_param}={token}):\n' + clip(page, OBSERVATION_CHARS // 2)
            note, token, total, seen = self.shelf.note_page(name, more, page, page_param)
        if pages:
            self.trace('auto_pages', pages=pages)
        if self.brief.pick in ('cheapest', 'most', 'least') and token is not None and total is not None and seen < total:
            self.shelf.mark_short(name, args, page_param, total, seen)
            rest = f'{seen} of the {total} matches are seen so far; page on with {page_param}={token} (or search narrower) before choosing'
            note = f'{note}; {rest}' if note else rest
        if note:
            self.trace('page_note', note=note)
            extra += '\n[Tally] Paging check: ' + note + '.'
        return extra

    def decline_hold(self) -> str:
        lines = self.checkout.lines()
        if lines and not self.checkout.declined_held and len(lines) == len(self.brief.items) and not self.checkout.faults() and self.gateway.steps_left() > 3:
            self.checkout.declined_held = True
            self.trace('decline_hold', reason='cart')
            return ('Not run yet (no step used). The cart already holds one in-stock line per requested item within the budget. If those '
                    'listings meet every requirement, check out; end without buying only if a requirement rules them out.')
        if self.decline_pushes == 0 and self.gateway.steps_left() > self.gateway.max_steps // 3 and self.searches < 4:
            self.decline_pushes = 1
            self.trace('decline_hold', reason='search')
            return (f'Not run yet (no step used). {self.gateway.steps_left()} steps are left and only {self.searches} search(es) were made. '
                    'Search in ways not tried yet (the category label, the product noun alone, single required values) and open the '
                    'promising listings before ending without a purchase.')
        return ''

    def decline_args(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        text_param = next(iter(self.kit.text_params(name)), None)
        if not text_param:
            return args
        wording = self.brief.decline_words or 'Sorry, nothing in the store meets all of your requirements, so I am not buying anything.'
        if self.brief.quiet_decline or not str(args.get(text_param) or '').strip():
            args = {**args, text_param: wording}
        return args

    # -- the loop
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
        for message in self.chat[2:-6]:
            if message.get('role') == 'tool' and len(str(message.get('content'))) > 400:
                message['content'] = clip(str(message['content']), 300)
                if sum(len(compact(m.get('content'))) for m in self.chat) <= CHAT_CHARS:
                    return

    def run(self) -> list[dict[str, Any]]:
        if self.gateway.finished:
            return self.result()
        self.plan()
        asked = self.interviewer.early_duties()
        self.chat = [{'role': 'system', 'content': GUIDE}, {'role': 'user', 'content': self.opening(asked)}]
        idle = turns = 0
        while (not self.gateway.finished and self.gateway.steps_left() > 0 and turns < PLANNER_TURNS
               and self.gateway.elapsed() < LOOP_SECONDS and self.gateway.can_think()):
            turns += 1
            self.trim()
            message = self.gateway.chat([FAST_MODEL, BACKUP_MODEL], self.chat, 2500, self.kit.tools)
            if message is None:
                break
            calls = [c for c in as_list(message.get('tool_calls')) if isinstance(c, dict)]
            content = message.get('content') if isinstance(message.get('content'), str) else ''
            if not calls:
                idle += 1
                self.chat.append({'role': 'assistant', 'content': content or '(no tool call)'})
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
            self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': clean})
            for index, call in enumerate(clean):
                reply = 'Not run: the episode is over.' if self.gateway.finished else self.dispatch(call, len(clean))
                if index == len(clean) - 1:
                    reply += '\n' + self.status()
                self.chat.append({'role': 'tool', 'tool_call_id': call['id'], 'content': reply})
        if not self.gateway.finished:
            self.finish()
        return self.result()

    def finish(self):
        """The guaranteed final act: check out a sound cart, else end without buying."""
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
        if decline and gateway.steps_left() > 0 and not gateway.finished:
            args, problems = kit.fit(decline, self.decline_args(decline, dict(kit.fixed_args.get(decline, {}))))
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
    except Exception as error:  # the episode must still end with a final act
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
