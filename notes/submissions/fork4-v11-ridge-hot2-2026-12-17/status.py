"""Read the latest fork4 version on ridge/hot2. Never upload, reconnect or pin."""
from argparse import Namespace
from datetime import datetime, timezone
import json

from oro_sdk import cli
from oro_sdk.api.miner import get_owned_agent_version_status, list_miner_agents

WALLET = Namespace(wallet_name='ridge', wallet_hotkey='hot2', base_url='https://api.oroagents.com')
HOTKEY = '5GCZtgPaFQCm5LEcztA9kpDzprqv5n1Bpe2dPhadkMEHqRB7'


def main():
    _, address, client = cli._load_wallet_and_client(WALLET)
    if address != HOTKEY:
        raise SystemExit('Unexpected ridge/hot2 address.')
    listing = list_miner_agents.sync(client=client)
    if listing is None:
        raise SystemExit('No authenticated listing.')
    print('UTC', datetime.now(timezone.utc).isoformat())
    print('can_submit:', listing.can_submit, 'next_allowed_at:', listing.next_allowed_at)
    print('Pinned:', listing.selected_agent_version_id, 'Racing:', listing.racing_agent_version_id)
    matches = [a for a in listing.agents if a.agent_name == 'fork4' and a.miner_hotkey == HOTKEY]
    if len(matches) != 1 or not matches[0].latest_version:
        raise SystemExit('No unique latest fork4 version under this address.')
    latest = matches[0].latest_version
    print('fork4', 'version', latest.version_number, latest.agent_version_id, latest.submitted_at, latest.state, flush=True)
    response = get_owned_agent_version_status.sync_detailed(latest.agent_version_id, client=client)
    if response.status_code != 200:
        raise SystemExit(f'No version details (HTTP {response.status_code}).')
    status = response.parsed.to_dict()
    if (status['miner_hotkey'] != HOTKEY or status['agent_name'] != 'fork4' or
            status['agent_version_id'] != str(latest.agent_version_id)):
        raise SystemExit('Version identity mismatch.')
    fields = ('agent_name', 'agent_version_id', 'version_number', 'submitted_at', 'state',
              'success_count', 'required_successes', 'active_count', 'is_closed', 'final_score',
              'is_active_qualifier', 'eliminated_at', 'release_state', 'code_available_at', 'sha256')
    print(json.dumps({k: status[k] for k in fields if k in status}, indent=2))


if __name__ == '__main__':
    main()
