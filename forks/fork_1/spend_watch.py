"""Stop paid runs when their recorded spend reaches a cap.

The runner's own limit (`--limit-usd`) counts spend plus conservative reservations for calls in flight, so a limit
close to the expected spend refuses calls well before the money is spent. This watch lets the runner limit keep
headroom while the actual spend stays capped: it sums the `cost` of every answered call in each run's
`calls.jsonl`, and when the total reaches the cap it writes the flag file and stops the runner processes of those runs.
A runner process is a python process whose arguments name `fork_eval.py` or `replica_eval.py` and give one of the
watched folders as `--out`; the watch itself and the shells around the runs are left alone. Calls in flight when a
runner stops may still be billed without being recorded.

Usage: python3 -I forks/fork_1/spend_watch.py CAP_USD DONE_FILE FLAG_FILE OUT_DIR [OUT_DIR ...]
The watch ends when DONE_FILE exists (the run script touches it last) or after it stops the runs.
"""
import json
import os
import signal
import sys
import time
from pathlib import Path

RUNNERS = ('fork_eval.py', 'replica_eval.py')


def spent(folders):
    total = 0.0
    for folder in folders:
        log = folder / 'calls.jsonl'
        if not log.exists():
            continue
        for line in open(log, 'rb'):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get('capped'):
                continue
            try:
                total += float(row.get('cost') or 0)
            except (TypeError, ValueError):
                pass
    return total


def runners(folders):
    wanted = {str(f.resolve()) for f in folders}
    found = []
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            args = (entry / 'cmdline').read_bytes().split(b'\0')
        except OSError:
            continue
        args = [a.decode('utf-8', 'replace') for a in args if a]
        if not args or 'python' not in Path(args[0]).name or not any(a.endswith(RUNNERS) for a in args):
            continue
        outs = [args[i + 1] for i, a in enumerate(args[:-1]) if a == '--out']
        cwd = os.readlink(entry / 'cwd') if (entry / 'cwd').exists() else '/'
        if any(str((Path(cwd) / o).resolve()) in wanted for o in outs):
            found.append(int(entry.name))
    return found


def main():
    cap, done, flag = float(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    folders = [Path(p) for p in sys.argv[4:]]
    shown = -1.0
    total = 0.0
    while not done.exists():
        total = spent(folders)
        if total >= cap:
            flag.write_text(f'STOPPED at {total:.4f}\n')
            pids = runners(folders)
            for pid in pids:
                try:
                    os.kill(pid, signal.SIGTERM)
                except OSError:
                    pass
            print(f'STOPPED: spend {total:.4f} reached {cap}; runner processes stopped: {pids}', flush=True)
            return
        if total - shown >= 0.1:
            print(f'spend {total:.3f}', flush=True)
            shown = total
        time.sleep(3)
    print(f'runs finished; spend {total:.4f}', flush=True)


if __name__ == '__main__':
    main()
