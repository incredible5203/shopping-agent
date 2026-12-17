"""Necessary conditions for the proposed v14 screens using approved v13 totals only."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / 'v13-build' / 'out'
PIN = '2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc'
INPUTS = {'interfaces':'b20b886162be1258a65690b63d5bd6de355acf19147116d20bc2c867f88d8d97',
          'summary':'2e0a712252b3f481830a5b7a6c62a3548c95524cc0021195cee2bace8c5cee2b'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(name):
    raw = (OUT / (name+'.json')).read_bytes()
    assert digest(raw) == INPUTS[name]
    return json.loads(raw)


def bounds(arm, floor, target, order_target, stop_limit):
    total = arm['versions']['v13_final']['total_per_version']
    assert total['worlds'] == sum(total[k] for k in ('correct','stop','wrong_order','wrong_decline')) == 720
    assert total['orders'] == total['correct_orders'] + total['wrong_order']
    assert not any(total[k] for k in ('process_misses','invalid_calls','hung','errors','responder_faults'))
    changes = {v:arm['comparisons'][v+'_to_v13_final']['transitions'] for v in
               ('v9_final','v10_final','v11_checkout','v12_final','v13_neutral','v13_core')}
    pair = arm['comparisons']['v9_final_to_v13_final']['paired_counts']
    t = changes['v9_final']
    assert not any(k.startswith('stop_to_') or k.endswith('_to_correct') for k in t)
    assert pair['correct']['gained'] == pair['correct_orders']['gained'] == 0
    assert pair['correct']['lost'] == t.get('correct_to_stop',0) + t.get('correct_to_wrong_decline',0)
    # No new wrong orders or declines on any pair, including against v9 and v13.
    # A v9 mistake now wrongly declined has just two allowable destinations.
    was_good = t.get('correct_to_wrong_decline',0)
    was_bad_order = t.get('wrong_order_to_wrong_decline',0)
    assert was_good + was_bad_order == pair['wrong_decline']['gained']
    must_fix = max(0, was_bad_order-stop_limit)
    gain = target-total['correct']
    buys = order_target-total['correct_orders']
    return dict(v13=total, earlier_floor=floor, correct_target=target, order_target=order_target,
                stop_limit=stop_limit, need_correct=gain, need_correct_orders=buys,
                lost_v9_correct=pair['correct']['lost'], lost_v9_orders=pair['correct_orders']['lost'],
                correct_still_needed_after_v9_restoration=gain-pair['correct']['lost'],
                purchases_still_needed_after_v9_restoration=buys-pair['correct_orders']['lost'],
                stops_that_must_become_correct=max(0,total['stop']-stop_limit),
                wrong_declines_to_correct_from_total_only=max(0,gain-total['wrong_order']-total['stop']),
                new_wrong_declines_vs_v9=was_good+was_bad_order,
                from_v9_wrong_order_requiring_correct=must_fix,
                wrong_declines_to_correct_with_paired_rules=was_good+must_fix,
                v9_process_misses=arm['versions']['v9_final']['total_per_version']['process_misses'],
                transitions_to_v13=changes)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    source = Path(sys.argv[1])
    raw = source.read_bytes()
    assert digest(raw) == PIN and raw == (source.parent/'dist'/'agent.py').read_bytes()
    d, s = read('interfaces'), read('summary')
    assert d['controls_reproduced'] and d['engine_sha256']['v13_final'] == PIN
    assert s['bytes'] == len(raw) and s['comparisons']['pin']['sha256'] == PIN
    a = bounds(d['arms']['no_action'],321,324,0,29)
    b = bounds(d['arms']['supplemental_read_only_search'],475,504,141,26)
    assert a['v13']['orders'] == 0 and a['stops_that_must_become_correct'] == 26
    assert b['wrong_declines_to_correct_with_paired_rules'] == 40
    print(json.dumps(dict(sha256=PIN, bytes=len(raw), room=899999-len(raw), reports=INPUTS,
                          no_action=a, read_only_search=b),indent=2))
