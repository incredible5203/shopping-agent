"""What the validator's own calls can cost on a task: the reader chain of the practice world, at public prices.

For finding F5 of the v18 review (f5-root-cause.md). Under decision D44 the practice pack may be read; it is read
here in memory, and only each task's reader chain (model names and settings) and the length of the reader's prompt
are taken. Nothing is executed and nothing is copied into an agent.

Every message of the agent is labelled by the simulator's reader: a decisions model first, then three completion
models in turn, each only when the one before gave no label; the runtime retries a call up to twice (the
practice-world notes, section 6). The validator's share of a task is what those calls cost, and they run on the
miner's run key. The completion models' prices are the provider's public list as read on December 14, 2026; the
decisions model is not on that list.

usage: python3 -I -B validator_share_bound.py ENV_PACK_TAR_GZ [MESSAGES_A_TASK]
"""
import collections
import json
import sys
import tarfile

sys.dont_write_bytecode = True
PRICES = {  # USD a million tokens, prompt and completion (openrouter.ai/api/v1/models, 2026-12-14)
    'google/gemma-4-31b-it': (0.20, 0.40),
    'openai/gpt-oss-120b': (0.09, 0.36),
    'meta-llama/llama-4-maverick': (0.35, 1.00),
}
TOKEN_CHARS, MESSAGE_TOKENS, RETRIES, ASSUMED = 3.0, 60, 2, 0.0067
messages = int(sys.argv[2]) if len(sys.argv) > 2 else 3
pack = tarfile.open(sys.argv[1])
chains, sizes = collections.Counter(), []
for name in pack.getnames():
    if not (name.startswith('tasks/') and name.endswith('.json')):
        continue
    reader = (json.load(pack.extractfile(name)).get('params') or {}).get('bezifa') or {}
    chain = tuple((g.get('rahi'), 'decision' if 'meza' in g else 'completion', (g.get('gutubi') or {}).get('max_tokens')) for g in reader.get('kubono') or [])
    chains[chain] += 1
    prompt = len(reader.get('meba') or '') + sum(len(a) + 2 + len(b) + 1 for a, b in zip(reader.get('melugo') or [], reader.get('duno') or [])) + len(reader.get('fase') or '') + len(reader.get('sufe') or '') + 12
    sizes.append(prompt)
sizes.sort()
print(f'tasks {len(sizes)}; reader chains {len(chains)}; the reader\'s prompt without the message: {sizes[0]} to {sizes[-1]} characters (median {sizes[len(sizes) // 2]})')
tokens = sizes[-1] / TOKEN_CHARS + MESSAGE_TOKENS
once = 0.0
for chain, n in chains.items():
    print(f'   {n} tasks:')
    for model, kind, cap in chain:
        if model in PRICES:
            cost = tokens * PRICES[model][0] / 1e6 + (cap or 0) * PRICES[model][1] / 1e6
            once += cost
            print(f'      {model:30s} {kind}, at most {cap} tokens out: ${cost:.6f} a call')
        else:
            print(f'      {model:30s} {kind}: no public price')
chain_all = once * (1 + RETRIES)
print(f'one message: the three completion models once each ${once:.5f}; with {RETRIES} retries each ${chain_all:.5f}')
print(f'a task of {messages} messages: every message through the whole chain with every retry ${chain_all * messages:.4f}; one fallback call a message about ${once / 3 * messages:.4f};'
      f' the decisions model comes on top (one call a message as a rule)')
print(f'the guard\'s formula assumes ${ASSUMED} a task: that leaves ${(ASSUMED - chain_all * messages) / messages:.5f} a message for the decisions model when the whole chain runs, and ${ASSUMED / messages:.5f} when it answers alone')
