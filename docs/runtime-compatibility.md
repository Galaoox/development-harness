# Offline runtime compatibility lab

This lab checks selected, unmodified Hermes discovery, edit-lock, and router functions with synthetic dependencies. It also includes a separate two-revision model. It does not install anything, inspect a live profile, or qualify any host for use. The regular core and adapter inventory and contract tests remain separate: `python -I -B -m unittest discover -s tests -v`. The runtime files are deliberately not a package and are not run by that command.

## Approve the inputs

Use a disposable Linux VM with rootful Podman and an already present, reviewed Python image. Resolve the exact local image ID before running; do not pull or use a moving tag. Record that ID, the candidate revision and exact test bytes, and the provenance and SHA-256 of each input in an approved private manifest outside this repository. Review all executable source, including dependencies; the gate is an environment check, not a way to make arbitrary Python safe to execute.

A full packet must contain every one of the 95 paths listed in the [launcher inventory](../tests/runtime/isolation.py), with no extras. The following groups describe those exact paths; they are not wildcard rules:

- `src/hermes_constants.py`, `src/hermes_yaml.py`, `src/agent/{skill_utils,runtime_cwd}.py`, `src/tools/skill_lock.py`, and `src/hermes_cli/{_startup_fast,config_backend,config_backend_selection}.py` from the approved Hermes revision. Include `src/agent/safe_worker_policy.py` and `src/utils/{__init__,files,urls,env}.py` from the same revision for the real configuration backend’s file signature and worker policy dependencies.
- `src/router/{knowledge,provider}.py` from the approved router revision and the 31 reviewed pure-Python modules listed under `src/ruamel/yaml/`. Do not patch source, bring a package environment, or include optional compiled extensions.
- `repo/skills/<name>/SKILL.md` for all 15 [canonical skills](../skills/README.md), all 26 listed Markdown references under `repo/skills/<name>/references/`, and the five `repo/adapters/<host>/README.md` files. Use the candidate's portable files, not installed copies or adapter payloads.
- `checks/test_discovery.py`, `checks/test_router.py`, and `checks/test_revisions.py` from [the lab tests](../tests/runtime/test_discovery.py) and the separate [launcher](../tests/runtime/isolation.py) as its first stdin record.

No source from a live profile, configuration, tokens, sockets, host paths, production route identifiers, or repositories with unresolved links belongs in the lab. Do not download dependencies or add missing runtime files to Git. If a required function or dependency is unavailable, record the unavailable item and block that check instead of supplying a substitute.

## Prepare stdin and run the gate

The first line is a UTF-8 JSON string containing the exact launcher text, terminated by a newline. For the **gate-only** run, end stdin there. For the **full** run, follow it with one UTF-8 JSON object from slash-relative file paths to standard base64 of the exact file bytes, then EOF. Path components are lowercase except the literal portable `SKILL.md` and `README.md` basenames. No path normalization or archives are accepted. The full object has exactly 95 entries; the byte limits are 2 MiB per file, 16 MiB total decoded, and 24 MiB on the wire.

For example, use the following encoder with the approved launcher and an optional already reviewed JSON manifest. The manifest is an array of objects with `target` (wire path), `file` (explicit, locally approved ordinary file), and `sha256` (reviewed byte digest). Do not build the manifest by walking a runtime installation. Verify the launcher separately against the approved candidate before encoding. Save each encoding to a separate private input file and check that the encoder succeeded before starting Podman; a pipeline that accidentally sends only the first line is not evidence of a full run.

```python
import base64
from hashlib import sha256
import json
from pathlib import Path
import sys

launcher = Path(sys.argv[1]).read_bytes().decode('utf-8')
payload = {}
if len(sys.argv) == 3:
    for entry in json.loads(Path(sys.argv[2]).read_text(encoding='utf-8')):
        target = entry['target']
        if target in payload:
            raise SystemExit('duplicate manifest target')
        data = Path(entry['file']).read_bytes()
        if sha256(data).hexdigest() != entry['sha256']:
            raise SystemExit('reviewed byte digest changed')
        payload[target] = base64.b64encode(data).decode('ascii')
    if not payload:
        raise SystemExit('empty full-run manifest')
sys.stdout.buffer.write((json.dumps(launcher) + '\n').encode('utf-8'))
if payload:
    sys.stdout.buffer.write(json.dumps(payload).encode('utf-8'))
```

Run the same command twice, first with gate-only stdin. Continue to the full packet in a new single-use container only after gate-only `ISOLATION_PASS` and exit 0. Replace `verified-local-image-id` with the verified full local image ID and `lab.stdin` with the prepared input for that run. Do not add bind mounts, relax controls, or reuse a container.

Run this pipeline in Bash with `set -o pipefail` before Podman so a nonzero exit from either process fails the run, even if the output contains `ISOLATION_PASS`. Podman logging is disabled. Merge stderr into stdout before the bounded reader, and do not log or `tee` the raw stream before that reader. It reads at most 65,537 bytes, closes the pipe, and rejects output above 65,536 bytes without printing any of the captured output. This bounds what the consumer reads and reports; it does not suppress writes inside the container or make untrusted inputs safe.

```bash
set -o pipefail
podman run --rm --pull=never --log-driver=none --network=none \
  --security-opt=mask=/dev/mqueue:/run/secrets:/etc/resolv.conf \
  --no-hosts --http-proxy=false --read-only --read-only-tmpfs=false \
  --cap-drop=ALL --security-opt=no-new-privileges --user=65534:65534 \
  --ipc=none --image-volume=ignore --pids-limit=32 --memory=256m \
  --memory-swap=256m --cpus=1 --timeout=60 \
  --tmpfs=/lab:rw,nosuid,nodev,noexec,size=64m,mode=1777 \
  --env=HOME=/lab/home --env=HERMES_HOME=/lab/profile --env=TMPDIR=/lab \
  --workdir=/lab --entrypoint=/usr/local/bin/python -i verified-local-image-id \
  -I -B -S -c 'import sys,json;exec(compile(json.loads(sys.stdin.buffer.readline()),"isolation.py","exec"))' \
  2>&1 < lab.stdin | python -I -B -c '
import os
import sys

limit = 65536
output = memoryview(bytearray(limit + 1))
size = 0
with os.fdopen(0, "rb", buffering=0) as stream:
    while size < len(output):
        count = stream.readinto(output[size:])
        if not count:
            break
        size += count
if size > limit:
    raise SystemExit("LAB_REJECTED: combined output exceeds 65536 bytes")
sys.stdout.buffer.write(output[:size])
'
```

Before reading the object or importing runtime code, the launcher checks the process identity, capability sets, privilege and seccomp state, cgroup v2 resource limits, read-only overlay root and device tmpfs, bounded writable lab tmpfs, mount allowlist (including exactly the expected base and effectively read-only, empty mask for each of the message queue and secrets paths), masked DNS configuration, environment keys, interfaces, IPv4 and IPv6 routes, and sockets visible to the process. It makes no network calls. It requires an outside write probe to fail and a disposable write under `/lab` to succeed. No environment values are reported. A missing or unrecognized observation fails closed. Approved files are created exclusively under new directories in `/lab` before any suite loads.

## Read the results

| Evidence | Expected observation |
| --- | --- |
| Isolation gate | `ISOLATION_PASS` before any suite output. With EOF after the launcher, nothing else runs. A nonzero exit, missing marker, or unexpected isolation observation blocks the run. |
| Staged Hermes discovery, YAML and lock functions | Trusted project, profile-local, create directory, then external directory. Assert both winning paths and bytes for distinct same-name copies, including a stale trusted project copy. Excluding trust removes that project copy. Missing and duplicate roots cannot multiply selections. Qualified aliases distinguish ambiguous names. The 15 native names resolve; the five adapter documents supply no native entries. Disabling an entry filters eligibility without changing the winner; edit locks refuse protected paths without preventing discovery shadowing. Only config-effective and usage inputs are synthetic. |
| Staged router functions | The exact synthetic category resolves portable profile-local bytes. An exact section includes its heading. Wrong category and missing reference raise `FileNotFoundError`; a missing or ambiguous heading returns empty. An ordinary file succeeds; file and category symlinks to otherwise readable content raise `ValueError` (`non-static source`). |
| Revision model only | One objective has one durable A/B pin, including competing claims. After B is available, an A objective's resumed reference and delegated instructions still come from A; a new objective uses B. Offline or partial input and missing or tampered pinned bytes do not silently substitute another revision. Rolling selection back to A affects new objectives, not the pins already written. |
| **NOT RUN — live behavior** | Actual config/manager behavior, automatic loading, runtime or plugin activation, router remaps and bindings, full prompts, native Windows reparse points, and integration with any of the five hosts. The model is not an updater or proof of production pinning. This lab does not satisfy the [router plugin switch gate](migration.md#router-plugin-switch-gate). |

The lock checks use the real helper with a populated set for a locked name and an empty set for its negative control. The unlocked path is still checked by the real path refusal helper; the lab does not stage or simulate the full skill manager.

Optional adapter READMEs are not profile-local skills. A handoff cannot target an adapter README through normal router `Source`, and external-only discovery does not place files in the router’s profile-local tree. No live routes are remapped.

A full result requires pipeline exit 0 and all three named suites reporting tests without failures, skips, or expected failures. A gate marker alone is not a suite pass. Reject missing, unexpected, duplicate, wrong-case, traversing, oversized, or invalidly encoded entries; do not repair a packet in flight. A selection, byte, heading, lock, or pin mismatch blocks the corresponding compatibility claim. Record image and input identities, the gate and full run exits, and the specific observations from each suite. Keep live checks marked **NOT RUN** even after an offline pass.

## Rollback

The container is disposable and the staged files never leave its tmpfs. After a failure, discard the run and prepared stdin according to the coordinator's retention rules; retain only approved evidence. Retry with a freshly reviewed image and packet after reconciling the mismatch, not by loosening the gate. The A/B rollback is exercised only in a fixture. There is no host install, mapping, profile, or session change to undo.
