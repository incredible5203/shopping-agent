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
    return isinstance(value, dict) and any(k in value for k in ('id', 'sku', 'product_id', 'sku_code')) and len(value) >= 3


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


RENAMES = {
    'A': {'tools': {'find_goods': 'locate_listings', 'detail_product': 'open', 'contact_customer': 'ask_buyer',
                    'trolley_contents': 'balance_report', 'put_in_trolley': 'stash_to_cart', 'take_from_trolley': 'drop_from_bag',
                    'settle_trolley': 'order_item', 'walk_away': 'pass_request', 'add_to_trolley': 'stash_to_cart',
                    'checkout_trolley': 'order_item', 'report_no_match': 'pass_request', 'buy_listing': 'order_item'},
          'args': {'free_search_for': 'search_for_string', 'token_token': 'result_results_page_key', 'chosen_item_id': 'which_listing_id',
                   'note_text': 'words', 'how_many': 'piece_count', 'reason_note': 'parting_words', 'reason_text': 'closing_words',
                   'chosen_variant': 'pick_variant_code'},
          'keys': {'count_count': 'tally', 'further': 'onward_key', 'listings_set': 'entries', 'facts': 'details', 'about_text': 'description',
                   'aisle_name': 'product_department', 'stock_ok': 'in_stock', 'name': 'title', 'id': 'sku_code', 'price': 'price',
                   'brand': 'product_marque', 'lines_lines': 'bag_items', 'grand_total_cost': 'subtotal', 'how_many': 'line_pieces',
                   'line_cost': 'line_total', 'variants_variants': 'versions_list', 'variant_code': 'version_code'}},
}


def _rename_keys(value, keys):
    if isinstance(value, dict):
        return {keys.get(k, k): _rename_keys(v, keys) for k, v in value.items()}
    if isinstance(value, list):
        return [_rename_keys(v, keys) for v in value]
    return value


class ContractWorld:
    def __init__(self, world, records: str | None = None, wrap: str | None = None, rename: str | None = None):
        self.world, self.records, self.wrap = world, records, wrap
        self.names = RENAMES.get(rename) if rename else None

    def __getattr__(self, name):
        return getattr(self.world, name)

    def episode(self):
        data = self.world.episode()
        if self.names:
            tools = data['environment']['policy_view']['tools']
            for tool in tools:
                fn = tool['function']
                fn['name'] = self.names['tools'].get(fn['name'], fn['name'])
                params = fn.get('parameters') or {}
                params['properties'] = {self.names['args'].get(k, k): v for k, v in (params.get('properties') or {}).items()}
                params['required'] = [self.names['args'].get(k, k) for k in params.get('required') or []]
                for old, new in list(self.names['tools'].items()) + list(self.names['args'].items()):
                    fn['description'] = fn.get('description', '').replace(old, new)
        return data

    def respond(self, envelope):
        if self.names:
            envelope = copy.deepcopy(envelope)
            back_tools = {v: k for k, v in self.names['tools'].items() if k in {t['function']['name'] for t in self.world.tools}}
            back_args = {v: k for k, v in self.names['args'].items()}
            action = envelope['action']
            action['name'] = back_tools.get(action['name'], action['name'])
            action['args'] = {back_args.get(k, k): v for k, v in (action.get('args') or {}).items()}
            if self.world.envelopes and len(self.world.envelopes) >= envelope.get('step', 0) > 0:
                envelope = self.world.envelopes[envelope['step'] - 1]
        result = copy.deepcopy(self.world.respond(envelope))
        observation = result.get('observation')
        if isinstance(observation, dict) and isinstance(observation.get('value'), str):
            return result
        if self.names:
            observation = _rename_keys(observation, self.names['keys'])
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
    contract = {k: options.pop(k) for k in ('records', 'wrap', 'rename') if k in options}
    kind = options.pop('shopper', None)
    if kind:
        import r16_live_worlds as r16
        options['shopper'] = shopper_for(kind, r16.default_shopper)
    return options, contract
