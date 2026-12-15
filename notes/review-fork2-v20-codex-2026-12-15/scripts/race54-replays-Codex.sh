#!/bin/bash
# Run after the documented run_pipeline.sh 54 RAW WORK_DIR rebuild.
# Usage from private/oro: bash race54-replays-Codex.sh forks/fork_2 WORK_DIR
set -eu
FORK=$(realpath "$1")
WORK=$(realpath "$2")
cd "$WORK"
export TMPDIR="$WORK"
for script in decline_replay finish_replay finish_replay_task; do
    for version in v19 v20; do
        params=()
        if [[ $script = finish_replay_task ]]; then params=(--task-items); fi
        log="${script%_task}54_${version}${script#"${script%_task}"}.out"
        echo "$(date -u +%T) $script $version"
        python3 -I -B "$FORK/analysis/v17-build/${script%_task}.py" 54 "$version" \
            "v19=$FORK/agent_v19.py" "v20=$FORK/agent_v20.py" "${params[@]}" > "$log" 2>&1
        head -n 3 "$log"
    done
done
