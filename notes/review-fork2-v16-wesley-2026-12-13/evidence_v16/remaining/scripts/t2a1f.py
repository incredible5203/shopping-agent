import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v15wf/remaining-verify/scripts')
from load52 import *
TASK = sys.argv[1] if len(sys.argv) > 1 else 't-2a1f5b1683'
for name, ag in (('train', TRAIN52), ('sasu', SASU52)):
    for it in items(52, ag):
        if it['item_id'] != TASK: continue
        b = fb(52, it['episode_result_id'])
        print('='*90); print(name, it['validator_hotkey'][:6], it['verdict_status'], it.get('family'), 'fail', b.get('failure_category') if b else None, 'end', b.get('end_reason') if b else None, 'steps', b.get('step_count') if b else None)
        if not b: continue
        seen376 = None
        for i, s in enumerate(b.get('interaction') or [], 1):
            for c in s.get('calls') or []:
                obs = sj(c.get('observation'), 100000)
                if seen376 is None and 'p-7e6df7b13e6b' in obs: seen376 = i
                tn = c.get('tool_name')
                if tn in ('listings_query',) and i < 30: continue
                print(f'  [{i}] {tn} {sj(c.get("args"),160)} -> {sj(c.get("observation"),260)}')
            if s.get('shopper_message'): print(f'  [{i}] SHOPPER: {sj(s.get("shopper_message"),300)}')
            if s.get('message'): print(f'  [{i}] AGENTMSG: {sj(s.get("message"),300)}')
        print('  first step that shows p-7e6df7b13e6b (376):', seen376)
