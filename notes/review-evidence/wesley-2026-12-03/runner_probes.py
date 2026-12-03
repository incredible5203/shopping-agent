"""Reproduce Wesley runner observations offline; results describe current behavior.

This audit is not a regression specification. It only loads private submission
candidates and test fixtures, and replaces transport and time before running.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path)
    args = parser.parse_args()
    root = args.root or next(p for p in Path(__file__).resolve().parents if (p / 'mining_runtime.py').is_file())
    sys.path.insert(0, str(root / 'tests'))
    from test_mining_runtime import TOOLS, episode, plan, record, requirement
    from test_review_runner import Clock, ScriptedProxy, work

    output = {'scope': 'Offline synthetic evidence; no network, paid inference, world scoring or winner execution.', 'artifacts': {}}
    for path in sorted((root / 'miners').glob('*/agent.py')):
        name = '_wesley_' + path.parent.name
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        family = module.BUILD_FAMILY
        measurements = {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size}

        def run(proxy, *, clock=None, max_steps=30, opening=None):
            clock = clock or Clock()
            original_proxy, original_time = module.ProxyClient, module.time
            module.ProxyClient = lambda **kwargs: proxy
            module.time = SimpleNamespace(monotonic=clock.monotonic, sleep=clock.sleep)
            data = episode()
            data['environment']['policy_view']['max_steps'] = max_steps
            if opening is not None:
                data['environment']['policy_view']['opening'] = opening
            try:
                dialogue = module.run_episode(data, family)
                return {'dialogue_steps': len(dialogue), 'environment_calls': len(proxy.environment_calls), 'planner_calls': len(proxy.planners), 'actor_calls': len(proxy.actors), 'exception': None}
            except Exception as error:
                return {'dialogue_steps': None, 'environment_calls': len(proxy.environment_calls), 'planner_calls': len(proxy.planners), 'actor_calls': len(proxy.actors), 'exception': type(error).__name__, 'message': str(error)}
            finally:
                module.ProxyClient, module.time = original_proxy, original_time

        def queue(n, required=False):
            return [work('FindItems', {'query': f'batch-{n}-read-{i}'}, required=required) for i in range(8)]
        def env(n, call):
            return {'observation': {'results': [], 'total': 0, 'has_more': False}, 'finished': n == 8}
        proxy = ScriptedProxy(lambda n, c: plan(work=queue(n)), env)
        measurements['W8_optional_new_reads'] = run(proxy)
        proxy = ScriptedProxy(lambda n, c: plan(work=queue(n, True)), env)
        measurements['W8_required_queue_control'] = run(proxy)

        clock = Clock()
        def final_env(n, call):
            clock.now = 220
            return {'observation': record(), 'finished': n == 2}
        proxy = ScriptedProxy(lambda n, c: plan(work=[work(), work()] if n == 1 else [work(required=True)]), final_env)
        measurements['W9_finish_limits'] = run(proxy, clock=clock)
        measurements['W9_finish_limits']['planner_limits'] = [{'phase': c['phase'], 'max_tokens': p['max_tokens']} for c, p in proxy.planners]
        measurements['W9_finish_limits']['timeouts'] = proxy.timeouts
        proxy = ScriptedProxy(lambda n, c: plan(work=[work(required=True)]), final_env)
        measurements['W9_required_context_overflow'] = run(proxy, opening={'notice': 'x' * 430000})

        proxy = ScriptedProxy(lambda n, c: plan(work=[work(required=True)]), lambda n, call: None)
        measurements['W10_ambiguous_environment'] = run(proxy)

        class FailedActor(ScriptedProxy):
            def post(self, path, *, json_data):
                if path == '/inference/chat/completions' and not json_data.get('response_format'):
                    self.actors.append((None, copy.deepcopy(json_data)))
                    return None
                return super().post(path, json_data=json_data)
        proxy = FailedActor(lambda n, c: plan(), lambda n, call: {'observation': record(), 'finished': True})
        measurements['W11_actor_outage'] = run(proxy)

        state = module.LivePlan('Buy one item.', copy.deepcopy(TOOLS), family)
        state.sources['opening'] = {'role': 'environment', 'kind': 'opening', 'value': {'request': 'Buy one red item.'}}
        state.apply(plan(requirements=[requirement(source_id='opening', quote='red')]), 0)
        measurements['W16_opening_authority'] = {'grounded': state.grounded(requirement(source_id='opening', quote='red')), 'requirements_known': state.engine.requirements_known, 'diagnostics': state.constraint_diagnostics}
        output['artifacts'][str(path.relative_to(root))] = measurements
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
