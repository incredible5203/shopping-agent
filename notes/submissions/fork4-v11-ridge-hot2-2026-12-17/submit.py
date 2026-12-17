"""Interactive operator command for the frozen fork_4 v11 on ridge/hot2."""
import argparse
import getpass
import hashlib
from pathlib import Path
import sys
import warnings

from oro_sdk import cli
from oro_sdk.api.miner import list_inference_auth, list_miner_agents, store_inference_credential
from oro_sdk.models.store_inference_credential_request import StoreInferenceCredentialRequest

FILE = Path(__file__).resolve().parents[3] / 'forks/fork_4/agent_v11.py'
DIGEST = 'd53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4'
HOTKEY = '5GCZtgPaFQCm5LEcztA9kpDzprqv5n1Bpe2dPhadkMEHqRB7'


def check_file():
    data = FILE.read_bytes()
    if len(data) != 841425 or hashlib.sha256(data).hexdigest() != DIGEST:
        raise SystemExit('Frozen file mismatch. Stopped.')
    print('fork_4 v11', len(data), DIGEST)


def check_miner(client):
    listing = list_miner_agents.sync(client=client)
    if listing is None:
        raise SystemExit('Could not verify submission status.')
    print('Agents:', [a.agent_name for a in listing.agents])
    for agent in listing.agents:
        if agent.agent_name == 'fork4' and agent.latest_version:
            version = agent.latest_version
            print('fork4 latest:', version.agent_version_id, version.state, 'score:', version.final_score)
    print('can_submit:', listing.can_submit, 'next_allowed_at:', listing.next_allowed_at)
    print('Pinned:', listing.selected_agent_version_id, 'Racing:', listing.racing_agent_version_id)
    if listing.can_submit is not True:
        raise SystemExit('New uploads unavailable. Run status.py to check the last submission.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-file', action='store_true', help='Offline file verification only')
    parser.add_argument('--name', default='fork4', help='ORO agent name on hot2')
    opts = parser.parse_args()
    check_file()
    if opts.check_file:
        return
    if not sys.stdin.isatty():
        raise SystemExit('Run in an interactive terminal.')
    args = argparse.Namespace(wallet_name='ridge', wallet_hotkey='hot2', provider='openrouter',
                              base_url='https://api.oroagents.com', agent_name=opts.name, agent_file=FILE)
    _, address, client = cli._load_wallet_and_client(args)
    if address != HOTKEY:
        raise SystemExit('ridge/hot2 differs from the recorded public address. Stopped.')
    print('ridge/hot2', address, 'agent:', opts.name)
    check_miner(client)
    cli._inference_status(args)
    print('Continue only after confirming hot2 on Finney SN15 and reviewing the current versions.')
    if input('Type CONNECT to replace the OpenRouter credential, or Enter to stop: ') != 'CONNECT':
        return
    warnings.simplefilter('error', getpass.GetPassWarning)
    key = getpass.getpass('OpenRouter Management API key (hidden): ').strip()
    if not key:
        raise SystemExit('Empty key. Stopped.')
    try:
        response = store_inference_credential.sync_detailed(
            client=client, provider='openrouter', body=StoreInferenceCredentialRequest(credential=key))
    except Exception:
        raise SystemExit('Connection uncertain. Check provider status before retrying.') from None
    finally:
        del key
    if response.status_code != 200:
        raise SystemExit(f'OpenRouter connection failed (HTTP {response.status_code}). Stopped.')
    del response
    cli._inference_set_default(args)
    cli._inference_status(args)
    info = list_inference_auth.sync(client=client)
    if not info or info.default_provider != 'openrouter' or not any(
            p.provider == 'openrouter' and p.connected for p in info.providers or []):
        raise SystemExit('OpenRouter is not connected and default. Stopped.')
    if input(f'Type SUBMIT to upload v11 as {opts.name} on ridge/hot2 (paid evaluation): ') != 'SUBMIT':
        return
    check_miner(client)
    check_file()
    cli._submit(args)


if __name__ == '__main__':
    main()
