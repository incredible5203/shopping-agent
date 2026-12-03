# Emerald wallet: SN15 registration and ORO submission

Verified on December 3, 2026. These are instructions for an operator; no
registration, credential connection, submission or paid evaluation was run.
The original inspection found `btcli` **9.23.2** and no `oro` executable.
An operator subsequently created `.venv-oro-cli`; this refactor does not inspect
or change its credentials or installation. Check the activated CLI version
before following version-specific commands.

## Deployment decision before paying registration costs

The December 3 code-requirements review found that ORO compares structural
similarity across hotkeys, including hotkeys owned by the same coldkey, and
restricts shared unpublished code and prompts. Cosmetic edits, model
substitutions and configuration changes do not establish meaningfully
different logic. See the official
[code requirements](https://oroagents.com/docs/miners/code-requirements).

**Pre-refactor snapshot:** the three bundles at commit `9fff25e` shared their
implementation and prompts. Parsing each with
Python 3.12, replacing only the top-level `BUILD_FAMILY` value with
`"<family>"`, and hashing `ast.dump(tree, include_attributes=False)` gives the
same SHA-256 for all three:

```text
b5e0529e4cdd5606d94d2500c1e79b7db5373c72d68ed0c7bef2fa43798adeea
```

The family selector activates different priorities, so this is not a claim
that their behavior is identical. It is concrete evidence of shared structure,
not a reproduction of the server detector or a prediction of its decision.
The single and multi replacements now use independent state-machine and
candidate-table implementations, with separate extraction protocols. Mixed
remains byte-for-byte unchanged. Their current structural hashes and exact
sizes are in the [delivery report](strategy-delivery-validation.json), and
the [implementation record](independent-family-remediation.md) documents
behavioral validation and limits. The historical equal hash above no longer
describes the replacements. Different local hashes are not server integrity
clearance. The current task performs no registration or submission.

The requested mapping is provisional, not clearance to submit all three:

| Hotkey in `emerald` | Development family | Current candidate |
| --- | --- | --- |
| `hot1` | Single-attribute precision | `miners/01_single_precision/agent.py` |
| `hot2` | Multi-attribute optimization | `miners/02_multi_optimizer/agent.py` |
| `hot3` | Mixed adaptive strategy | `miners/03_mixed_adaptive/agent.py` |

Use the [current registry](../miners/registry.json) for exact UTF-8 byte counts
and hashes; the builder enforces less than 900,000 bytes for every artifact.

The `hot1` example below is an illustration, not evidence that the single
family performs best. Any one family can instead be selected on that hotkey.
All three categories use the same subnet, **15**, on **Finney**.

## 1. Check the existing wallet and install the ORO CLI

Use the existing `emerald` wallet and its existing keys. The following v9
commands show public wallet information and balances; check that the expected
`hot1`, `hot2` and `hot3` addresses appear. Do not recreate existing keys.

```bash
btcli --version
btcli wallet list --wallet-name emerald
btcli wallet balance --wallet-name emerald --network finney
```

Install the ORO SDK in a separate environment, with Python 3.10 or newer:

```bash
cd /work/_tensor/oro/private/oro
python3 -m venv .venv-oro-cli
source .venv-oro-cli/bin/activate
python -m pip install -U "oro-sdk[bittensor]"
```

This installs `oro`; `python -m oro_sdk` is the documented alternative if
the executable is absent from PATH. Source:
[ORO quick start](https://oroagents.com/docs/miners/quick-start).

## 2. Register the hotkeys on-chain with the installed btcli 9.23.2

Run only the registrations you intend to use. Start with `hot1` while the
other implementations await independent evaluation. Skip keys already registered on SN15.
Each new registration charges the `emerald` coldkey independently. The price
floats; review the CLI's current quote and transaction confirmation rather
than assuming a fixed amount or that three registrations cost the same.
Registration cost and OpenRouter inference credit are separate balances.
Source: [Bittensor registration](https://www.bittensor.com/docs/tx/burned-register).

```bash
btcli subnets register --netuid 15 \
  --wallet-name emerald --wallet-hotkey hot1 --network finney
```

If you still intend to reserve the other registrations, these are their v9
commands. Registration does not establish code integrity acceptance:

```bash
btcli subnets register --netuid 15 \
  --wallet-name emerald --wallet-hotkey hot2 --network finney

btcli subnets register --netuid 15 \
  --wallet-name emerald --wallet-hotkey hot3 --network finney
```

These flags were verified in the installed `bittensor_cli/cli.py`,
`Options` definitions and `subnets_register`. Dotted v9 aliases
`--wallet.name`, `--wallet.hotkey` and `--subtensor.network` also exist.
Do not use the v9 `subnets burn-cost` command as the miner registration
quote: that command describes the price of creating a subnet.

### If btcli reports version 11 instead

The current [Bittensor CLI reference](https://www.bittensor.com/docs/cli)
documents a different interface. Do not mix v9 and v11 flag placement. In
v11, use the following for `hot1`, changing the hotkey when needed:

```bash
btcli --network finney query burn --netuid 15 --json

btcli --network finney --wallet emerald --wallet-hotkey hot1 \
  tx burned-register --netuid 15 --dry-run

btcli --network finney --wallet emerald --wallet-hotkey hot1 \
  tx burned-register --netuid 15

btcli --network finney --wallet emerald wallet registrations
```

The dry run previews without submitting. The command without `--dry-run`
registers and charges the wallet. See the current
[mining guide](https://www.bittensor.com/docs/guides/mining). No CLI upgrade
is needed to follow the verified v9 procedure on this host.

## 3. Connect OpenRouter for the selected hotkey

Fund your OpenRouter account. In Default Workspace → Observability, disable
both **Input & Output Logging** and **Broadcast**. Create a **management key**
at [OpenRouter management keys](https://openrouter.ai/settings/management-keys),
not an ordinary inference API key.

```bash
read -rsp "OpenRouter management key: " ORO_MANAGEMENT_KEY
printf '\n'

oro inference connect openrouter \
  --wallet-name emerald --wallet-hotkey hot1 \
  --api-key "$ORO_MANAGEMENT_KEY" \
  --base-url https://api.oroagents.com

unset ORO_MANAGEMENT_KEY

oro inference set-default openrouter \
  --wallet-name emerald --wallet-hotkey hot1 \
  --base-url https://api.oroagents.com

oro inference status \
  --wallet-name emerald --wallet-hotkey hot1 \
  --base-url https://api.oroagents.com
```

Credentials are connected per authenticated hotkey; repeat for `hot2`/`hot3`
when those miners are ready. Live evaluation bills the connected account;
a local `.env` key does not fund it. Current per-run caps are $2 qualifying
and $5 race, not flat fees. Source:
[inference providers](https://oroagents.com/docs/miners/inference-providers).

## 4. Validate locally, then submit one selected file

```bash
cd /work/_tensor/oro/private/oro
python3 verify_strategy_delivery.py
```

Proceed only after validation passes. This verifies local delivery contracts
and source size, not server acceptance or race performance. The private size
limit is strictly below 900,000 UTF-8 bytes. Upload the current family
`agent.py`; frozen `baselines/v1/agent.py` files are preservation records.

Example for `hot1`:

```bash
oro submit \
  --wallet-name emerald --wallet-hotkey hot1 \
  --agent-name oro-single-precision \
  --agent-file miners/01_single_precision/agent.py \
  --base-url https://api.oroagents.com
```

For another independently reviewed implementation, replace `--wallet-hotkey`,
`--agent-name` and `--agent-file` together. Suggested names are
`oro-multi-optimizer` and `oro-mixed-adaptive`. Do not batch-submit the current
three bundles as part of this local refactor. Wallet authentication is handled
by the CLI's hotkey signing.

Save the returned version UUID and `Next allowed at`. `ACCEPTED` is submission
admission, not qualification or race selection. The cooldown is **18 hours
per hotkey**, with at most **one submit request per minute per hotkey**.
Similarity rejections retain the full cooldown. After an uncertain response,
check existing versions before retrying. Source:
[submitting](https://oroagents.com/docs/miners/submitting).

## 5. Monitor evaluation and select an eligible version

```bash
ORO_AGENT_VERSION_ID="PASTE_RETURNED_UUID"
curl --fail-with-body --compressed \
  "https://api.oroagents.com/v1/public/agent-versions/$ORO_AGENT_VERSION_ID/status"
```

The status endpoint is public. Source:
[miner monitoring](https://oroagents.com/docs/miners/monitoring).

Once the version is eligible, optionally pin it:

```bash
oro pin --agent-version-id "$ORO_AGENT_VERSION_ID" \
  --wallet-name emerald --wallet-hotkey hot1
```

Or return to automatic selection:

```bash
oro unpin --wallet-name emerald --wallet-hotkey hot1
```

An existing pin survives new uploads. Without a pin, the selector uses the
highest-scoring eligible version above the qualifying threshold on that
hotkey. Pin/unpin is locked during `QUALIFYING_CLOSED` and `RACE_RUNNING`.
Source: [version selection](https://oroagents.com/docs/miners/dashboard).

For this ORO workflow, code upload replaces running a persistent local miner
service: validators execute the submitted agent. There is no separate
`oro register` step; on-chain registration, provider connection and code
submission are separate operations.
