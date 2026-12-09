"""Fork-local store-contract variants for the R16 local worlds (test tooling, not agent code).

The frozen R16 harness stays byte-identical. This wrapper only changes what the agent sees in each
observation, in the forms released race 48 showed:
  * records=text  every listing row and cart line becomes one text record,
                  "key: value | key: value", with a nested attribute dict written as "k=v; k=v";
                  a single listing view becomes {"record": "<text>"}.
  * wrap=KEY      the whole observation is placed under one extra key, {"KEY": {...}}.
Shopper replies ({"value": ...}) are never changed. Grading reads the world's own state, so the
judge is unaffected.
"""
from __future__ import annotations

import copy


def _scalar(value):
    if value is None:
        return 'None'
    if isinstance(value, bool):
        return 'True' if value else 'False'
    if isinstance(value, dict):
        return '; '.join(f'{k}={_scalar(v)}' for k, v in value.items())
    if isinstance(value, list):
        return ', '.join(_scalar(v) for v in value)
    return str(value)


def text_record(row: dict) -> str:
    return ' | '.join(f'{key}: {_scalar(value)}' for key, value in row.items())


def _is_row(value) -> bool:
    return isinstance(value, dict) and any(k in value for k in ('id', 'sku', 'product_id')) and len(value) >= 3


def textify(observation):
    if not isinstance(observation, dict) or isinstance(observation.get('value'), str):
        return observation
    out = {}
    for key, value in observation.items():
        if isinstance(value, list) and value and all(_is_row(v) for v in value):
            out[key] = [text_record(v) for v in value]
        else:
            out[key] = value
    if _is_row(observation) and not any(isinstance(v, list) and v and all(isinstance(x, str) for x in v) for v in out.values()):
        return {'record': text_record(observation)}
    return out


class ContractWorld:
    def __init__(self, world, records: str | None = None, wrap: str | None = None):
        self.world, self.records, self.wrap = world, records, wrap

    def __getattr__(self, name):
        return getattr(self.world, name)

    def respond(self, envelope):
        result = copy.deepcopy(self.world.respond(envelope))
        observation = result.get('observation')
        if isinstance(observation, dict) and isinstance(observation.get('value'), str):
            return result
        if self.records == 'text':
            observation = textify(observation)
        if self.wrap and isinstance(observation, dict):
            observation = {self.wrap: observation}
        result['observation'] = observation
        return result


CONFUSED = 'Jargon has me in the ditch, so kindly pull me out with a clearer version.'
PACING = 'Ask me singly, please, one thing at a time.'


def shopper_for(kind: str, base):
    state = {'n': 0}

    def reply(text, world):
        state['n'] += 1
        if kind == 'confused' and state['n'] == 1:
            return CONFUSED
        if kind == 'pacing' and state['n'] == 1 and (' and which ' in text or ',' in text):
            return PACING
        return base(text, world)
    return reply


def split_options(options: dict) -> tuple[dict, dict]:
    contract = {k: options.pop(k) for k in ('records', 'wrap') if k in options}
    kind = options.pop('shopper', None)
    if kind:
        import r16_live_worlds as r16
        options['shopper'] = shopper_for(kind, r16.default_shopper)
    return options, contract
