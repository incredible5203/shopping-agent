# ORO's practice world as the sealed acceptance environment (D23)

Written on December 9, 2026 (UTC) by a subagent of Wesley's builder session, under decision D23 and review item E5
of the [X0 rebuild plan](../r20-x0-rebuild-plan.md) (step 2 of its "Order" table). It records the setup and the
runner contract, the wrapper, the sealed-data policy with an honest disclosure record, and a cost and time estimate.

**No model call and no paid call was made in this setup.** No agent was run. The OpenRouter key was not read: the
setup only checked that the key file exists, and its mode. The paid run is started only by the coordinator, when a
build is ready (D23).

## 1. Where the runner lives

| Item | Path |
|---|---|
| Runner copy of `public/oro` at `6b1342b52d51…` | `/work/_tensor/oro/practice-runner/oro-6b1342b/` |
| Compose overrides, outside the copy | `/work/_tensor/oro/practice-runner/compose.host-build.yml` (builds), `compose.pinned-run.yml` (runs) |
| Build logs | `/work/_tensor/oro/practice-runner/build-logs/` |
| Console logs of runs (sealed, mode 600) | `/work/_tensor/oro/practice-runner/run-logs/<label>.console.txt` |
| Pinned record that the wrapper checks | [`runner.lock`](runner.lock) |

**Why there.** The paid run happens later, so the runner must persist. The scratch folder can be cleared by a reboot
or by cleanup. The compose file also mounts host paths from the copy into the sandbox (`HOST_PROJECT_DIR=${PWD}`), so
the path must stay stable. `/work/_tensor/oro/practice-runner/` is outside both repositories:
`/work/_tensor/oro/.git` is an empty folder, not a repository. So the copy, the run logs written by root, and the `.env`
that exists only during a run can never enter the private repository or the public checkout. The folder is on the same
disk (128 GB free), and its ACL gives `wesley` rwx.

**How the copy was made.** `git clone` from `public/oro` was refused with "dubious ownership" on
`public/oro/.git`. Changing the global `safe.directory` setting was not wanted. Instead, a read-only
`git bundle create` from the checkout was written to scratch, cloned with `--no-checkout`, and checked out detached at
`6b1342b52d5172bfa4e04e4ab7aa8f81a12b7e7a`. The `origin` remote was then removed, so nothing can be pushed from the
copy into the checkout. Checks:

- The copy's tree is `be160243…`, the same as the source commit's.
- `diff -rq` against `public/oro`, excluding `.git` and `__pycache__`, found no difference.
- `public/oro` was only read. Its `git status` is still clean at `6b1342b`.

**The pack.** The verified pack from
`/tmp/claude-1001/s/730787918976/scratchpad/practice-world/download/env-pack.tar.gz` was installed at
`data/local-test/env-pack.tar.gz` in the copy, replacing the Git LFS pointer. Its SHA-256 there is
`deea6de0ba52834e6853f7fee913c5b29679a2792561f81b50050df16f3f2dc4`, equal to the pointer's oid. Its size is
4,404,969 bytes, equal to the pointer's size. The path is marked `skip-worktree`. The folders `/agents/`, `/logs/`,
`/.env` and `/build-logs/` are listed in the copy's `.git/info/exclude`. With these, `git status --porcelain` stays
empty, and the wrapper requires it to be empty before every run. The wrapper checks the pack's hash separately.

## 2. Build status: built

All four images were built from the copy on 2026-12-09, finishing at 16:20:43 UTC. Image ids:

| Compose service | Tag | Image id | Size |
|---|---|---|---|
| `test` (runner, validator Dockerfile) | `oro-local-test:local` | `sha256:313b1c74f3a045f71edc825eef84ff835e27933a4402cd1adb2d0dfb17c2f700` | 591 MB |
| `test-proxy` | `ghcr.io/oro-ai/oro/proxy:stable` | `sha256:289ac5514ceb1bec26b69c7a3d88f77bf718eee8d2f031a6c47bc8a539302ae0` | 122 MB |
| `test-search-server` | `oro-local-search:local` | `sha256:a2ee3f24ac768d328ed344bb29731bff91003d5f33c52104a3400103aae2ed93` | 1.34 GB |
| `sandbox` | `ghcr.io/oro-ai/oro/sandbox:stable` | `sha256:1fe4030d5e96266c131aa2e447fb6c62f82225c4350805b31ce7c1c92df81f9d` | 265 MB |

Build log: `/work/_tensor/oro/practice-runner/build-logs/compose-build-20261209T161855Z.log` (exit 0). The build
definition is in `bake-definition.json` in the same folder. The only error-like line in the log is pip's expected
note that `pyserini` was installed with `--no-deps`. The image's own check after it, importing `LuceneSearcher`,
passed.

**Host problem and workaround.** The plain `docker compose build test test-proxy test-search-server sandbox` failed
at the first `RUN` step (`compose-build-20261209T161703Z.log`). The cause is on the host: the Docker default bridge
device `docker0` no longer exists ("adding interface … to bridge docker0 failed: Device does not exist"). Docker
still lists the `bridge` network. Custom bridge networks still work: a probe container on a new network started and
reached `openrouter.ai:443` and `api.oroagents.com:443`. The run itself uses only custom networks:
`shoppingbench-main` and `oro-6b1342b-test-sandbox`.

So the images were built on the host network, in three steps:

1. `compose.host-build.yml` adds only `build.network: host`.
2. Compose v5 always builds through bake, and bake asks for `--allow=network.host`, which `docker compose build`
   cannot pass (`compose-build-20261209T161819Z.log`; `COMPOSE_BAKE=false` gave the same answer,
   `compose-build-20261209T161836Z.log`).
3. So the definition that compose generates (`docker compose -f docker-compose.yml -f ../compose.host-build.yml build
   --print test test-proxy test-search-server sandbox`) was built with
   `docker buildx bake -f bake-definition.json --allow=network.host`.

The tags, Dockerfiles and context are the ones that compose itself produces. The build network does not change image
content.

`test` and `test-search-server` carry `pull_policy: build` in `6b1342b`, so a plain `docker compose run test` would
rebuild them, which fails on this host and would replace the recorded images. `compose.pinned-run.yml` sets
`pull_policy: never` for the three compose services. The wrapper also passes the sandbox image by its id
(`SANDBOX_IMAGE=sha256:1fe4…`), and it checks every tag against `runner.lock` before a run.

Restoring `docker0` needs root (for example `sudo systemctl restart docker`). It would affect every container on the
host, so it was not done. If it is restored, nothing here needs to change.

**Rebuilding** (only if the copy or the base images must change):

```bash
cd /work/_tensor/oro/practice-runner/oro-6b1342b
docker compose -f docker-compose.yml -f ../compose.host-build.yml build --print \
  test test-proxy test-search-server sandbox > ../build-logs/bake-definition.json
docker buildx bake -f ../build-logs/bake-definition.json --allow=network.host --progress=plain
```

Then update the `image.*` lines of `runner.lock`.

## 3. Runner contract (6b1342b's `subnet/local_generated_validator.py`, from `docs/miner-guide.md`, "Local Testing")

**The key and `.env`.**

- The runner reads `OPENROUTER_API_KEY` through compose interpolation from `.env` in the copy's root. The variable is
  `OPENROUTER_API_KEY=${OPENROUTER_API_KEY:-}` in the `test` service.
- The key lives only in `/home/wesley/.oro-openrouter-key` (mode 600, 73 bytes). No key was written during this
  setup.
- At run time the wrapper creates `/work/_tensor/oro/practice-runner/oro-6b1342b/.env` with umask 077 and then
  `chmod 600`. It holds exactly two lines: `OPENROUTER_API_KEY=<the key file's content>` and
  `INFERENCE_PROVIDER=openrouter`. The key passes only through a shell variable and the `printf` builtin, so it never
  appears in a process argument or in output.
- The wrapper deletes the file with `shred -u` right after `docker compose run` returns. A trap also deletes it on any
  exit or interrupt.
- The wrapper removes `OPENROUTER_API_KEY`, `CHUTES_API_KEY`, `SANDBOX_IMAGE`, `IMAGE_TAG`, `LOCAL_*` and `COMPOSE_*`
  from compose's environment. So nothing in the caller's shell can override `.env` or the pinned images.
- `.env` is in `.gitignore` and `.dockerignore`, so it enters neither git nor a build context.

**Where the key goes.** In a local run the raw key reaches three places:

- the `test` container, which is ORO's validator code;
- the validator's shopper-classifier client;
- the sandbox container as `INFERENCE_ACCESS_TOKEN`. The agent process inherits it.

So the agent can read the raw key. This is the reason only our own reviewed agent files may be run here, never a
downloaded or archived agent. The copy is mounted at `/workspace` read-only in the `test` container, so `.env` is
visible to the validator during the run. The sandbox sees only the agent file and its run folder, not `.env`.

**Placing an agent file.**

- The agent must be one self-contained Python file with a top-level `agent_main(problem_data) -> list`.
- It runs on Python 3.11.18 in the sandbox image. Besides the standard library, only `requests` 2.34.2,
  `pydantic` 2.14.4 and the image's `src.agent` helpers are available.
- It must lie inside the copy, because only the copy is mounted at `/workspace`. The wrapper uses
  `agents/<label>/<original file name>` (folder 0755, file 0644) and passes the relative path, as in
  `--agent-file agents/<label>/<file>.py`.
- The runner resolves that path under `/workspace` and maps it to the host path through `HOST_PROJECT_DIR=${PWD}`.
  So compose must be started from the copy's root, which the wrapper does. It then bind-mounts the single file
  read-only at `/app/user_agent.py` in a sandbox container.
- That container has a read-only root, all capabilities dropped except five, 4 GB of memory, 256 pids and
  `--cpus 15`. Each task runs as its own uid with a private `/tmp`. The network is internal and reaches only the proxy.
- The proxy checks every agent model against the live Backend allowlist
  (`https://api.oroagents.com/v1/public/inference/models?provider=openrouter`) and fails closed. A model that has been
  dropped from that list makes the agent's calls fail.

**Tasks, seed and workers.**

- By default all 30 tasks run. The roster is the sorted task ids, and `summary.json` records
  `selection_mode: all_tasks`.
- `--problems N` instead runs a random sample of N tasks (1-30). The seed is random unless given. It is printed and
  recorded as `selection_seed`.
- `--seed S` is valid only together with `--problems` and repeats that sample. **The wrapper passes neither.** Sealed
  acceptance is all 30 tasks, once.
- `LOCAL_MAX_WORKERS` (guide default 7) is how many tasks run at once inside the one sandbox container.
- `LOCAL_TIMEOUT` (guide default 1800 s) bounds both each task and the whole sandbox process (plus 60 s of grace).
  The run's inference grant lasts `LOCAL_TIMEOUT + 300` s from the start of the run.
- On the network, defaults in `subnet/validator/config.py` are 30 workers, 300 s per task and 1800 s per sandbox.
- **The wrapper defaults to 30 workers and `LOCAL_TIMEOUT=300`.** With these, every task runs at once with the
  network's per-task limit. The cost is that a re-run of an environment fault (at most 2 per task) that starts late
  can lose inference after 600 s. Set `PRACTICE_MAX_WORKERS=7 PRACTICE_TIMEOUT=1800` for the guide's defaults. These
  are more lenient per task.
- Only one run can happen at a time on this host, because the network name `shoppingbench-main` is fixed. The
  wrapper takes a lock.

**Where results land.**

- The runner writes to `/work/_tensor/oro/practice-runner/oro-6b1342b/logs/environment-runs/local-<32 hex>/`. The
  folder is root-owned and `wesley` can read it. It holds:
  - `summary.json`: delivery digest, world id, roster, per-task score, category and outcome, the aggregate, and the
    error, if any;
  - `trajectories.html`: the self-contained viewer;
  - `episode_results.jsonl`: one row per episode with the verdict, ledger, call trace, steps, wall time,
    `terminal_reason` (`order`, `decline` or other) and the request text;
  - `sandbox/sandbox_output.jsonl`: untrusted sandbox output, which includes the agent's usage counters
    (`_shadow_inference_usage`);
  - `environment_sessions.json`, `problems.jsonl`, and `rerun-<n>/` when environment faults were re-run.
- The extracted pack, **with its answers**, is cached at `logs/environment-runs/.deliveries/`.
- Runner exit codes: 0 completed; 1 run error, classified as configuration, infrastructure, environment or verifier;
  2 configuration error before the run.
- A run where more than 30% of episodes end without a verdict is an infrastructure failure.
- The wrapper copies `summary.json` and `episode_results.jsonl` to `runs/<label>/` here, and writes `report.json`
  next to them.

## 4. The wrapper: `run_practice.sh`

```bash
notes/practice-world/run_practice.sh --self-check          # Docker only: no key read, no .env, no model call
notes/practice-world/run_practice.sh AGENT_FILE LABEL       # PAID full 30-task run; the coordinator only
```

A run goes through these steps:

1. Check the arguments: the label matches `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`, the agent is a `.py` file that is not
   a link and has `def agent_main(`, and neither `runs/<label>` nor the agent folder exists yet.
2. Take the lock.
3. Preflight: the copy is at `6b1342b` with a clean status, the pack's hash and size match, every image id matches
   `runner.lock`, and no runner service is running.
4. Copy the agent to `agents/<label>/`.
5. Write `.env` (mode 600).
6. Optionally read the key's cumulative usage from OpenRouter's free `GET /api/v1/key`. Only the `usage` number is
   kept.
7. Run `docker compose -f docker-compose.yml -f ../compose.pinned-run.yml run --rm -T test --agent-file
   agents/<label>/<file>`, with the console going to `run-logs/<label>.console.txt`.
8. Run `compose --profile test down`, then delete `.env`.
9. After a 60 s settle, read the key's usage again.
10. Copy `summary.json` and `episode_results.jsonl` to `runs/<label>/`, and write `runs/<label>/report.json`.
11. Scan for key material: the copied outputs, the whole run folder and the console log are checked for:
    - the exact key;
    - any 16-character piece of it;
    - `sk-or-v1-…` and `sk-or-…` token shapes;
    - `Bearer sk-…`;
    - `OPENROUTER_API_KEY=`/`CHUTES_API_KEY=` followed by a value.

    It prints file names and the kind of match only. A copied file with a hit is deleted, `KEY_SCAN_FAILED.txt` is
    written, and the wrapper exits 3: rotate the key.

**What it prints.** Only the aggregate report: the score, status, task count, category counts, requirement-violating
orders, wrong declines and spend. The per-task console is not printed. Exit codes are 0, 1 (runner error), 2
(precondition), 3 (key material) and 130/143 (interrupted).

**Settings:**

- `PRACTICE_MAX_WORKERS` (default 30) and `PRACTICE_TIMEOUT` (default 300);
- `PRACTICE_KEY_FILE`;
- `PRACTICE_KEY_USAGE=0` skips the usage readings;
- `PRACTICE_USAGE_SETTLE_SECONDS` sets the wait before the second reading.

**Tested on 2026-12-09, Docker only.** `--self-check` passed in 38 s:

- The pinned images and the pack hash matched.
- The sandbox image, run by its id, and the runner image each answered `--help` offline.
- The runner's own `oro-env-runtime` 4.1.0 verified the pack offline: the signature, runtime contract 8, kind
  `practice`, 30 tasks and 3 indexes.
- `test-search-server` and `test-proxy` became healthy.
- `compose run test --help` worked.
- `compose run test --agent-file README.md` with no `.env` stopped at "set OPENROUTER_API_KEY or CHUTES_API_KEY in
  .env" (exit 2). So the agent path, the pack and the mounts pass, and the key is the only missing input.
- The services were stopped and no network was left behind.
- The key scanner found a planted piece of a synthetic key and passed a clean file. The real key was not read.

The argument checks were also tested (no arguments, a missing file, a bad label, a file without `agent_main`). The
report code was tested on synthetic data. **No agent was run.**

## 5. Sealed-data policy

1. **Acceptance data only.** The practice world's 30 tasks, their hidden needs, situations and answers, and every
   episode of a run in it are acceptance data. They are never development data. This covers the pack (`answers/`,
   `tasks/`), the runner's `.deliveries` cache, `episode_results.jsonl`, `trajectories.html`,
   `sandbox_output.jsonl`, `summary.json`'s per-task rows and the console logs.
2. **No patching from it.** Nobody reads task answers, request texts, hidden needs or episode details to change an
   engine, its prompts, its rules, its thresholds or its tests. This applies to people and agents, and to builders
   and reviewers. A failing practice task is never turned into a test case or a rule. A change motivated by a
   practice episode is rejected as fitted (rebuild plan E5).
3. **What a run reports.** The wrapper's `report.json` is computed mechanically from the runner's outputs. It holds
   only:
   - the aggregate score;
   - the failure-category counts;
   - spend;
   - requirement-violating orders: finishes by order with verdict category "request not met";
   - wrong declines: finishes by decline with verdict category "request not met";
   - run metadata: status, task count, times, agent hash and settings.

   That is all that gets relayed, compared against the targets (score at least 0.70, zero requirement-violating
   orders, zero wrong declines) or written into notes.
4. **Raw outputs stay unread.** `runs/<label>/summary.json` and `episode_results.jsonl` are kept for audit and for
   re-computing the report. Nobody opens them for analysis. Searches of the repository should exclude
   `notes/practice-world/runs/`.
   - `episode_results.jsonl` is in [`.gitignore`](.gitignore) here, so that episode details do not enter git history,
     where every later session could read them. The coordinator may reverse this deliberately.
   - The runner's own logs are outside the repository.
5. **Once per build.** A build gets its sealed run once, after integration and gates. Re-running the same build to get
   a better number is not allowed. An infrastructure failure (exit 1 with no graded run) may be repeated.
6. **Repeated measurement wears out the data.** Each sealed run leaks a little through the aggregate. If successive
   builds start to track the practice score, treat that as a warning sign. Fresh sealed data (released race
   episodes, E5) takes precedence.

### Disclosure: what of this data has already been seen

This record is honest about earlier exposure. The practice world is not fully unseen.

- **The replica agent read the answers once, for the D18 membership check** (on 2026-12-09, recorded in
  [`../qualifying-replica/README.md`](../qualifying-replica/README.md), section "Membership verification (D18) … ORO's
  practice world (D19)"). The agent extracted the pack in scratch. `membership.py --practice` read every task's
  answer variants: the accepted listings, the stated-requirement listings and the decline-is-correct flags. It also
  read the 12,441-listing catalogue, and computed category membership for all 30 tasks.
- **What is now in the repository:**
  - The README states the pack's structure: 8 tools and their argument names, the limits, the classifier models, the
    grading categories, 95/95 accepted sets in one category, and 5 of 100 variants where a decline is correct.
  - It names example listings and their categories for practice tasks: a hoodie and a watch that appear for the milk
    task `t-069a67a0c4`, "Denim Skirt Pants" filed under Jeans (skirt task), "unisex hoodies" jackets filed under
    Bomber Jackets (hoodie task), "palda" school skirts (accepted for a skirt task), and hooded jackets (accepted for
    a hoodie task).
  - `membership.json` (committed in `f4d8e455e`) has a `practice` section with aggregate counts and 20 example
    listings that name 7 of the 30 practice task ids, with accepted category names and listing titles.
- **Effect on independence.** The D18 rule ("a listing's kind is its store category") was adopted after it was
  verified on qualifying, on races 47 and 48, *and* on the practice world's answers. v34 carries it
  (`category_member`).
  - Practice-world acceptance is therefore not independent evidence for the category-membership mechanism. A gain on
    category errors there is partly seen.
  - It is still independent for everything else: the decision rule, finishing, pacing, the dialogue, the tool
    protocol under unfamiliar names, and price choice.
  - The practice tools differ from qualifying (`find_products` with `search_using`, `keep_to_bag` with `cart_step`),
    and the engines were not tuned to them.
- **Still readable on disk.** The extracted pack, with plain-JSON answers, is still at
  `/tmp/claude-1001/s/730787918976/scratchpad/practice-world/extracted/`. **Recommendation:** delete `extracted/`
  once nobody needs to re-run `membership.py --practice`. The tarball stays in `download/` and in the runner.
- **This setup session** read only:
  - the manifest: limits and delivery;
  - the world code's shopper-message handler (`message` and its decide helper) and the first lines of `grade()`, to
    see which calls reach a model;
  - from each task file, only the classifier model chain, the classifier prompt's length, the per-task step limit
    and the number of situations.

  It did not read any request text, hidden need, situation content or answer.

## 6. Cost and time per run (estimate)

**Inputs.**

- **Tasks:** 30. The full roster runs, with no sampling.
- **Limits** (the manifest's `limits`): 38 steps per episode, where every tool call is one step. No task overrides
  that: `params.max_steps` is absent in all 30. Also 78 turns, a message budget of 3, and 4,096 bytes per argument.
- **Situations:** 0-3 per task (4 tasks with 0, 6 with 1, 19 with 2, 1 with 3).
- **Shopper classifier calls.** Only `message` calls a model (grading makes no model call). Each shopper message
  first calls `typesafe/jev-1.13` through `/inference/alpha/decisions`. Only when that fails, or is ambiguous, does it
  fall back in turn to `google/gemma-4-31b-it`, `openai/gpt-oss-120b` and `meta-llama/llama-4-maverick`. Each fallback
  is a completion whose prompt is about 1,080 characters of hidden-need text plus the message (about 300-450 tokens),
  and the answer is a short label. The runtime's reader retries each call up to 2 times.
  - Typical: 1 call per message.
  - Most messages per run: 30 × 3 = 90.
  - Most calls per run: 360, before retries.

  At small-model prices these calls cost about $0.0001-0.0003 each. Jev's price is not recorded in our notes. The
  shopper side is a few cents typically, and at most about $0.3 even if every message falls through the whole chain.
- **Agent spend (updated December 10, 2026, for the current lines).** The earlier estimate used X0 v33 ($1.90-1.93
  per live 30-task qualifying run; $1.787 on the paid replica, 31 calls per episode). The current lines spend far less:
  - X0 v37/v38: about 4-6 calls per episode in the harness, $0.0112 per episode at the harness's $0.002 per call,
    about **$0.34 per 30 tasks** for the agent;
  - X2 v9-v11: about 6 calls per episode, mostly small-model calls; its last paid measurement (v4) was about $0.0013 per
    episode, about **$0.04 per 30 tasks**;
  - both guards now hold the agent to a per-episode share of $0.0377 (80% of the cap minus the validator's share,
    D33 and AGENTS.md "Run cost and key refusals").

**Per run.** About **$0.4-0.6** for X0 and **$0.1-0.3** for X2, the shopper's calls included (a few cents typically,
at most about $0.3). The wrapper measures the real figure as `key_usage_delta_usd`: the agent plus the shopper, and
anything else using the key in that window. It reports the agent's part separately from the sandbox usage counters,
so the first sealed run also calibrates the validator's share (`VALIDATOR_SHARE_USD` in X0, `SHOPPER_SHARE` in X2;
the code assumes $0.0067 per task). Under D33 the key total must be at most $1.60 for the line to be proposed.

**Time, wrapper defaults (30 workers, 300 s).**

- All 30 tasks start together.
- X0 v33's replica episodes took 104 s median and 142 s at most, so the sandbox phase is about 2.5-5 minutes, with a
  hard stop at 360 s.
- Service start and health take about 0.5-1 minute. Pack verification, index upload and grading take seconds.
- The usage reading adds a 60 s settle.

**Total: about 5-8 minutes.** With the guide's defaults (7 workers, 1800 s), the tasks run in about 5 waves: about
9-12 minutes, bounded by 31 minutes.

## 7. What could block or distort a run

- **Ready now.** No blocker is known for a run: the images are built and pinned, the pack is verified, the services
  are healthy, and only the key is missing, which the wrapper adds at run time.
- **`docker0` is missing on the host** (section 2). Runs use custom networks and are not affected. Rebuilding needs
  the bake command above. Restoring `docker0` needs root.
- **The live model allowlist.** The proxy fails closed if an agent model is no longer allowlisted. It is cached for
  15 minutes, with a 60-minute grace period if the Backend cannot be reached. Before a paid run, check the agent's
  models against `GET https://api.oroagents.com/v1/public/inference/models?provider=openrouter`, which needs no key.
- **Spend attribution.** If another process uses the same key during the run (for example a replica paid run), the
  key delta includes that spend too. Run alone.
- **Root-owned run logs.** `logs/` in the copy is owned by root (the containers write it), and `wesley` can read it
  but not delete it. Removing old runs needs root or a container.
- **The pack is in the extraction cache.** After the first run, `logs/environment-runs/.deliveries/` holds the
  extracted pack with its answers (policy item 1).
- **Python 3.11.** An agent that uses newer syntax fails at import in every task. The network sandbox uses the same
  image, so a qualifying-proven build is fine.
