# fork_4 v29 · proposed oro/hot1 agent song · December 18, 2026

**Defer the new-hotkey upload.** The proposed name is `song`. The user requested operator commands. No credential was stored, no upload was attempted and no final submission decision was recorded in this session. The [engineering hold](../../../forks/fork_4/analysis/v29-build/README.md) also remains. The [frozen artifact](../../../forks/fork_4/agent_v29.json) is 892,000 bytes, SHA-256 `fa4496553bf241d0c21c2691178f5d75bb81fd8a9f1474813aad7f998cd6d6f9`.

## Read-only inventory

* At 18:44 UTC the public Finney state at block 9,751,251 returned SN15 UID 14 for `5Ggv3hfiZQBW2XDy5yHvVa2xfQVRtDwMBgeD1seUjGEdocHM`. The owner was `5Hos5ZVbnLcR4rUXvTNhs9BzofQoi3AmsMLNaX6JbtYkzELG`. The owner's hotkey list contained only this address. Local public files match oro/hot1. There was no second same-owner hotkey to compare.
* The ORO SDK listing returned no agents, no racing or pinned version, `can_submit=True`, no cooldown date, no provider and no default. No prior rejection was found in the local ledger. The listing cannot establish the absence of attempts that created no version.
* The earlier [ridge/hot2 submission](../fork4-v11-ridge-hot2-2026-12-17/README.md) is a separate address and owner. Its [ORO record](https://api.oroagents.com/v1/public/agent-versions/06b242d0-aa05-7e9b-8000-d78840801a66/status) showed `fork4` version 1, `ELIGIBLE`, score 0.7834, active qualifier and `HIDDEN`. Expected availability is December 22, 2026 at 18:42:18.829037 UTC. Check actual release status again. The local v11 bytes match the operator's earlier digest. The hidden remote file cannot yet be independently hashed.

## Reproducible comparison

[measure.py](measure.py) checks all three archive records and verifies v0 against the downloaded public Hero v1 bytes. It regenerates the [measurements](measurements.json) without executing miner code. The whole-file numbers use the shared fork builder. Both v0 comparisons exactly reproduce the source entries in the [v11](../../../forks/fork_4/dist/gate-v11.json) and [v29](../../../forks/fork_4/dist/gate-v29.json) gates. The second method uses the [static reachability audit](../../../forks/fork_4/analysis/v1-build/originality.py). Name-based reachability can include paths a particular execution never takes.

| Left and right | Whole-file structure | Whole-file prompts | Reachable structure | Reachable prompts | Distinct shared normalized functions | Shared long paragraphs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v0 and v11 | 60.7729% | 84.5928% | 62.6395% | 95.4018% | 771 | 209 |
| v0 and v29 | 57.3115% | 82.7991% | 58.8672% | 93.1330% | 768 | 209 |
| v11 and v29 | 90.3812% | 96.8497% | 90.4355% | 97.0689% | 1,296 | 240 |

Jaccard is the count in both sets divided by the count in either set. The file measures use 12-node sequences of normalized syntax and seven-word sequences from strings with at least 200 characters. The reachability method collects structural sequences within functions and roots, removing docstrings before analysis. The prompt measure is a long-string proxy. Distinct function signatures here are normalized syntax hashes of functions with at least 25 nodes, after docstring removal. Matching pairs including duplicates in the whole-file gate number 775, 772 and 1,302 respectively. Long paragraphs use lowercased whitespace-normalized lines of 80+ characters in strings of 120+ characters. Model IDs and four model lanes are unchanged across all three versions.

**After subtracting v0 features separately from both later versions**, 528 of 544 v11 function hashes (97.06%) and 31 of 31 v11 paragraphs remain in v29. The corresponding v29 totals are 565 and 50. Whole-file structural and prompt Jaccards on those reduced sets are 70.6722% and 56.2100%. This subtraction covers the public baseline alone. It cannot determine which remaining material is original or public elsewhere. Separately, 1,339 of 1,359 indexed v11 definitions retain their syntax, 20 change, 19 are added and none are removed. A formatting change does not establish independent implementation.

The [v29 general comparison](../../../forks/fork_4/dist/gate-v29.json) covered 437 peers. Its comparison set excludes earlier versions within fork_4. The [team audit](../../../forks/fork_4/analysis/v29-build/out/static-source.json) found no unexplained peer match in its separate scope. Neither checks the specific v11 cross-hotkey risk measured here. [ORO's rules](https://oroagents.com/docs/miners/code-requirements) treat hotkeys separately. Prior versions on the same hotkey are exempt from that comparison. Consider continuing on the existing hotkey or deferring until v11 is actually public and reviewing compliance then. A name change does not affect the measured code. No local threshold predicts acceptance. A similarity rejection can consume the [18-hour cooldown](https://oroagents.com/docs/miners/submitting).

## Operator use

Use the private repository and installed oro-sdk 7.0.2. [submit.py](submit.py) binds the public address, file size, digest, official API and agent name. `check` is offline. `status` uses read-only requests. `connect` independently stores a new [OpenRouter Management API key](https://openrouter.ai/settings/management-keys) from a hidden terminal prompt and sets the default. Keep Input & Output Logging and Broadcast off for the Default Workspace and verify the [provider prerequisites](https://oroagents.com/docs/miners/inference-providers). `submit` warns about the earlier version, checks the provider and cooldown, and requires manual `SUBMIT` confirmation. Evaluation can incur charges. Never retry an uncertain result without checking status. Only file and read-only checks were run live. Provider replacement and submission were exercised against local mocks.

```bash
cd /work/_tensor/oro/private/oro
dir=notes/submissions/fork4-v29-oro-hot1-2026-12-18
python3 -IB "$dir/measure.py" | cmp - "$dir/measurements.json"
.venv-oro-cli/bin/python -IB "$dir/submit.py" check
.venv-oro-cli/bin/python -IB "$dir/submit.py" status
```
