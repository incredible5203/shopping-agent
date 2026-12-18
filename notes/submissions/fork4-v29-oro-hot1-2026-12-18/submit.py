"""Manual ORO commands for the frozen fork_4 v29, oro/hot1, agent song."""
import argparse
import getpass
import hashlib
from io import BytesIO
from pathlib import Path
import sys
import warnings
from uuid import UUID

from oro_sdk import cli
from oro_sdk.api.miner import (list_inference_auth, list_miner_agents, set_default_inference_provider,
                               store_inference_credential, submit_agent)
from oro_sdk.api.public import get_agent_version_status
from oro_sdk.client import Client
from oro_sdk.models.body_submit_agent import BodySubmitAgent
from oro_sdk.models.set_default_provider_request import SetDefaultProviderRequest
from oro_sdk.models.store_inference_credential_request import StoreInferenceCredentialRequest
from oro_sdk.models.submit_agent_response import SubmitAgentResponse
from oro_sdk.types import File

ROOT = Path(__file__).resolve().parents[3]
FILE = ROOT / 'forks/fork_4/agent_v29.py'
HASH = 'fa4496553bf241d0c21c2691178f5d75bb81fd8a9f1474813aad7f998cd6d6f9'
ADDRESS = '5Ggv3hfiZQBW2XDy5yHvVa2xfQVRtDwMBgeD1seUjGEdocHM'
URL = 'https://api.oroagents.com'
V11 = UUID('06b242d0-aa05-7e9b-8000-d78840801a66')
PROVIDER = 'openrouter'
NAME = 'song'


def frozen():
    data = FILE.read_bytes()
    if len(data) != 892000 or hashlib.sha256(data).hexdigest() != HASH:
        raise SystemExit('Frozen v29 size or SHA-256 mismatch.')
    return data


def ok(response, op):
    if response.status_code != 200:
        raise SystemExit(f'{op} failed (HTTP {response.status_code}). Check status before retrying.')
    return response.parsed


def provider(client):
    info = ok(list_inference_auth.sync_detailed(client=client), 'Provider status')
    connected = any(p.provider == PROVIDER and p.connected for p in info.providers or [])
    print('OpenRouter connected:', connected, 'default:', info.default_provider)
    return connected and info.default_provider == PROVIDER


def overview(client):
    listing = ok(list_miner_agents.sync_detailed(client=client), 'Miner listing')
    print('can_submit:', listing.can_submit, 'next_allowed_at:', listing.next_allowed_at)
    print('Pinned:', listing.selected_agent_version_id, 'Racing:', listing.racing_agent_version_id)
    print('Agents:', [a.agent_name for a in listing.agents])
    for agent in listing.agents:
        if agent.miner_hotkey != ADDRESS:
            raise SystemExit('Unexpected miner identity.')
        if agent.agent_name == NAME and agent.latest_version:
            v = agent.latest_version
            print(NAME, 'version', v.version_number, v.agent_version_id, v.state, 'score:', v.final_score)
    return listing


def prior_release():
    old = ok(get_agent_version_status.sync_detailed(V11, client=Client(base_url=URL)), 'v11 public status')
    if old.agent_version_id != V11 or old.agent_name != 'fork4':
        raise SystemExit('Unexpected v11 record.')
    print('ridge/hot2 fork4 v11:', old.state, old.release_state, 'code_available_at:', old.code_available_at)
    if old.release_state != 'RELEASED':
        print('WARNING: v11 is not public. Cross-hotkey overlap is substantial. Deferring upload is recommended.')
    print('The platform can reject similar agents even after public release.')


def connect(client):
    warnings.simplefilter('error', getpass.GetPassWarning)
    key = getpass.getpass('New OpenRouter Management API key for oro/hot1 (hidden): ').strip()
    if not key:
        raise SystemExit('Empty key. No change.')
    try:
        ok(store_inference_credential.sync_detailed(client=client, provider=PROVIDER,
           body=StoreInferenceCredentialRequest(credential=key)), 'OpenRouter connection')
    except Exception:
        raise SystemExit('Connection outcome uncertain. Run status before retrying.') from None
    finally:
        del key
    ok(set_default_inference_provider.sync_detailed(client=client,
       body=SetDefaultProviderRequest(provider=PROVIDER)), 'Default provider selection')
    if not provider(client):
        raise SystemExit('OpenRouter is not connected and default. Check status.')
    print('OpenRouter configured. No upload made.')


def upload(client):
    prior_release()
    if not provider(client):
        raise SystemExit('Run connect first.')
    if overview(client).can_submit is not True:
        raise SystemExit('Upload unavailable. Check next_allowed_at.')
    if input('Type SUBMIT for a paid evaluation of song on oro/hot1, or Enter to stop: ') != 'SUBMIT':
        return
    body = BodySubmitAgent(agent_name=NAME, file=File(payload=BytesIO(frozen()), file_name=FILE.name,
                                                      mime_type='text/x-python'))
    result = ok(submit_agent.sync_detailed(client=client, body=body), 'Upload')
    if not isinstance(result, SubmitAgentResponse) or result.hotkey != ADDRESS:
        raise SystemExit('Unverified response. Check status before retrying.')
    print('Status:', result.admission_status, 'Version:', result.agent_version_id)
    print('Reason:', result.admission_reason, 'Next allowed at:', result.next_allowed_at)
    if result.admission_status != 'ACCEPTED' or not result.agent_version_id:
        raise SystemExit('No confirmed acceptance. Check status before retrying.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check', 'status', 'connect', 'submit'])
    mode = parser.parse_args().action
    print('fork_4 v29', len(frozen()), HASH)
    if mode == 'check':
        return
    if mode != 'status' and not sys.stdin.isatty():
        raise SystemExit('Use an interactive terminal.')
    args = argparse.Namespace(wallet_name='oro', wallet_hotkey='hot1', base_url=URL)
    _, address, client = cli._load_wallet_and_client(args)
    if address != ADDRESS:
        raise SystemExit('Unexpected oro/hot1 public address.')
    print('oro/hot1', address, 'agent:', NAME)
    if mode == 'status':
        overview(client)
        provider(client)
        prior_release()
    elif mode == 'connect':
        connect(client)
    else:
        upload(client)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit(f'{type(error).__name__}. Check status before retrying.') from None
