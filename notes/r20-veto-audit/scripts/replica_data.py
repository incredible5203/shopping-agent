"""Load the qualifying replica's real labelled episodes and rebuild what each episode observed, step by step.

Read-only. Inputs: notes/qualifying-replica/data/*.gz and notes/r20-relaxation-analysis/task-structure.json."""
import gzip
import json
from collections import defaultdict

REPO = '/work/_tensor/oro/private/oro/'
DATA = REPO + 'notes/qualifying-replica/data/'


def _lines(name):
    with gzip.open(DATA + name, 'rt', encoding='utf-8') as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _read(name):
    with gzip.open(DATA + name, 'rt', encoding='utf-8') as handle:
        return json.load(handle)


class Replica:
    def __init__(self):
        self.tasks = _read('tasks.json.gz')
        self.catalogue = {row['id']: row for row in _lines('catalogue.jsonl.gz')}
        self.pages = {(row['q'], row['t']): row for row in _lines('search_pages.jsonl.gz')}
        self.episodes = _lines('episodes.jsonl.gz')
        self.twins = _read('twins.json.gz')
        self.structure = json.load(open(REPO + 'notes/r20-relaxation-analysis/task-structure.json'))

    # ------------------------------------------------------------------ listing facts
    def row(self, pid):
        entry = self.catalogue.get(pid)
        return (entry or {}).get('row') or {}

    def facts(self, pid):
        entry = self.catalogue.get(pid) or {}
        detail = entry.get('detail')
        return None if detail is None else dict(detail.get('facts') or {})

    # ------------------------------------------------------------------ labels
    def single_labels(self, task):
        out = {}
        for key, entry in (self.tasks[task]['labels'].get('orders') or {}).items():
            lines = json.loads(key)
            if len(lines) == 1 and lines[0][1] == 1 and entry.get('category') not in ('conflict', 'process_only', None):
                out[lines[0][0]] = entry['category']
        return out


def reply_of(step):
    if step.get('shopper_message') is not None:
        return str(step['shopper_message'])
    obs = step.get('obs')
    if isinstance(obs, dict) and isinstance(obs.get('value'), str):
        return obs['value']
    return None


def view(replica, episode):
    """What one real episode did and observed. Steps are numbered by their index ``i`` (1-based)."""
    seen = {}            # pid -> first step its row was observed (search page or comparison/detail)
    opened = {}          # pid -> first step its detail (facts) was observed
    chains = defaultdict(dict)   # query -> {token: (step, page row)}
    order_in_chain = {}  # query -> ordered list of ids as fetched
    replies = []
    cart = defaultdict(int)
    finish = None
    for step in episode['steps']:
        i, tool, args = step['i'], step['tool'], step.get('args') or {}
        if tool == 'find_goods' and 'ref' in step:
            q, t = args.get('free_search_for'), args.get('token_token')
            page = replica.pages.get((q, t))
            if page is None:
                continue
            chains[q][t] = (i, page)
            for pid in page['ids']:
                seen.setdefault(pid, i)
        elif tool == 'detail_product' and 'ref' in step:
            pid = args.get('chosen_item_id')
            if pid in replica.catalogue:
                seen.setdefault(pid, i)
                opened.setdefault(pid, i)
        elif tool == 'contrast_products' and 'ref' in step:
            for pid in args.get('chosen_listings') or []:
                if pid in replica.catalogue:
                    seen.setdefault(pid, i)
                    opened.setdefault(pid, i)
        elif tool == 'contact_customer':
            replies.append((i, args.get('note_text'), reply_of(step)))
        elif tool == 'put_quantity':
            obs = step.get('obs') or {}
            pid = args.get('article')
            if isinstance(obs, dict) and 'qty' in obs and pid is not None:
                cart[pid] = int(obs['qty'])
                if cart[pid] <= 0:
                    cart.pop(pid, None)
        elif tool == 'submit_purchase' and isinstance(step.get('obs'), dict) and step['obs'].get('fine'):
            finish = ('order', sorted([[pid, qty] for pid, qty in cart.items()]), i)
        elif tool == 'decline' and isinstance(step.get('obs'), dict) and step['obs'].get('fine'):
            finish = ('decline', None, i)
    return {
        'episode': episode['episode_result_id'], 'agent': episode['agent_version_id'], 'task': episode['task_id'],
        'passed': bool(episode['passed']), 'category': episode['failure_category'] or 'correct',
        'termination': episode['termination_code'], 'steps': episode['step_count'],
        'seen': seen, 'opened': opened, 'chains': dict(chains), 'replies': replies, 'finish': finish,
    }


def chain_state(chains, query, upto):
    """Rows of one query's chain fetched up to step ``upto`` in chain order, and whether the chain was read to its
    end (every page from the first to one with no continuation)."""
    pages = {t: page for t, (i, page) in chains.get(query, {}).items() if i <= upto}
    rows, token, complete, guard = [], None, False, 0
    while token in pages and guard < 400:
        page = pages[token]
        rows.extend(page['ids'])
        if not page.get('further'):
            complete = True
            break
        token = page['further']
        guard += 1
    return rows, complete
