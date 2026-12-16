"""Additional independent receipt checks for the declared v23 test contracts."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'v22-plan'))
import cart_judge_repair as previous


def accepted(record):
    if not isinstance(record, dict):
        return True
    for field, value in record.items():
        name = previous.key(field)
        if name in {'status', 'result status', 'operation status'}:
            if previous.key(value) in {'failed', 'failure', 'rejected', 'refused', 'denied', 'unknown',
                                        'incomplete', 'partial', 'not applied', 'error'}:
                return False
        if name in {'rejected', 'refused', 'incomplete', 'partial', 'partially applied', 'error', 'fault'} and value:
            return False
        if name in {'applied', 'succeeded', 'added', 'was applied', 'success', 'ok'} and value is not True:
            return False
        if name in {'result', 'meta', 'metadata', 'transaction', 'operation'} and not accepted(value):
            return False
    return True


def current_quote(world, carts, prices, after, through, required=None):
    result = previous.current_quote(world, carts, prices, after, through, required)
    if result is None:
        return None
    index = result['step'] - 1
    fields = previous.DEFAULT
    if world.canonical_calls[index]['name'] == 'put_quantity':
        fields = previous.prior.RW.RACE48_STYLES[world.contract_style]['cart_keys']
    lines_key, names, _ = fields
    ids = {previous.key(names['id']), 'id', 'sku', 'sku code', 'product id', 'item id', 'listing id'}
    counts = {previous.key(names['qty']), 'qty', 'quantity', 'line pieces', 'count', 'units', 'pieces'}
    actual = world.canonical_observations[index]
    if world.canonical_calls[index]['name'] == 'put_quantity':
        for field, value in actual.items():
            role = previous.key(field)
            if role in ids and value != actual['id']:
                return None
            if role in counts and (type(value) is not int or value != actual['qty']):
                return None
    for body in (actual, world.observations[index]):
        while isinstance(body, dict):
            if not accepted(body):
                return None
            if lines_key in body or len(body) != 1:
                break
            body = next(iter(body.values()))
        if not isinstance(body, dict) or lines_key not in body:
            continue
        for line in body[lines_key]:
            if not accepted(line):
                return None
            for field, value in line.items():
                key = previous.key(field)
                if key in ids and value != line[names['id']]:
                    return None
                if key in counts and (type(value) is not int or value != line[names['qty']]):
                    return None
    return result
