"""Stdin bootstrap for the offline lab. Do not import staged code before the gate."""

import base64
import binascii
import errno
import ipaddress
import json
import os
from pathlib import Path
import re
import stat
import sys
import unittest


LAB = Path('/lab')
MIB = 1024 * 1024
MAX_FILES = 256
MAX_FILE = 2 * MIB
MAX_BYTES = 16 * MIB
MAX_WIRE = 24 * MIB
SUITES = ('test_discovery', 'test_router', 'test_revisions')
REQUIRED = {
    'checks/test_discovery.py',
    'checks/test_revisions.py',
    'checks/test_router.py',
    'repo/adapters/codex/README.md',
    'repo/adapters/grok-cli/README.md',
    'repo/adapters/hermes/README.md',
    'repo/adapters/obsidian/README.md',
    'repo/adapters/oh-my-pi/README.md',
    'repo/skills/business-rule-tracing/SKILL.md',
    'repo/skills/business-rule-tracing/references/integration-flows.md',
    'repo/skills/business-rule-tracing/references/rule-cases.md',
    'repo/skills/business-rule-tracing/references/rule-source.md',
    'repo/skills/code-review/SKILL.md',
    'repo/skills/code-review/references/evidence-and-baselines.md',
    'repo/skills/code-review/references/specialized-review.md',
    'repo/skills/codebase-inspection/SKILL.md',
    'repo/skills/codebase-inspection/references/performance-audit.md',
    'repo/skills/cross-repository-contracts/SKILL.md',
    'repo/skills/cross-repository-contracts/references/reconciliation.md',
    'repo/skills/cross-repository-contracts/references/ui-and-ordering.md',
    'repo/skills/development-orchestration/SKILL.md',
    'repo/skills/development-orchestration/references/core.md',
    'repo/skills/development-orchestration/references/migrations-and-improvements.md',
    'repo/skills/development-orchestration/references/scope.md',
    'repo/skills/development-orchestration/references/workspaces-and-corrections.md',
    'repo/skills/functional-testing/SKILL.md',
    'repo/skills/functional-testing/references/execution.md',
    'repo/skills/git-operations/SKILL.md',
    'repo/skills/git-operations/references/isolated-index.md',
    'repo/skills/objective-tracking/SKILL.md',
    'repo/skills/objective-tracking/references/handoff-and-evidence.md',
    'repo/skills/planning-and-decisions/SKILL.md',
    'repo/skills/planning-and-decisions/references/decision-cases.md',
    'repo/skills/scope-validation/SKILL.md',
    'repo/skills/scope-validation/references/boundaries.md',
    'repo/skills/software-engineering/SKILL.md',
    'repo/skills/software-engineering/references/contracts.md',
    'repo/skills/software-engineering/references/design-and-readability.md',
    'repo/skills/software-engineering/references/testing-strategy.md',
    'repo/skills/systematic-debugging/SKILL.md',
    'repo/skills/systematic-debugging/references/failure-boundaries.md',
    'repo/skills/technical-documentation/SKILL.md',
    'repo/skills/technical-documentation/references/review-checklist.md',
    'repo/skills/technical-estimation/SKILL.md',
    'repo/skills/technical-estimation/references/methodology.md',
    'repo/skills/technical-estimation/references/paired-delivery.md',
    'repo/skills/test-driven-development/SKILL.md',
    'repo/skills/test-driven-development/references/database-regressions.md',
    'repo/skills/test-driven-development/references/http-deadline-tests.md',
    'src/agent/runtime_cwd.py',
    'src/agent/safe_worker_policy.py',
    'src/agent/skill_utils.py',
    'src/hermes_cli/_startup_fast.py',
    'src/hermes_cli/config_backend.py',
    'src/hermes_cli/config_backend_selection.py',
    'src/hermes_constants.py',
    'src/hermes_yaml.py',
    'src/router/knowledge.py',
    'src/router/provider.py',
    'src/ruamel/yaml/__init__.py',
    'src/ruamel/yaml/anchor.py',
    'src/ruamel/yaml/comments.py',
    'src/ruamel/yaml/compat.py',
    'src/ruamel/yaml/composer.py',
    'src/ruamel/yaml/configobjwalker.py',
    'src/ruamel/yaml/constructor.py',
    'src/ruamel/yaml/cyaml.py',
    'src/ruamel/yaml/docinfo.py',
    'src/ruamel/yaml/dumper.py',
    'src/ruamel/yaml/emitter.py',
    'src/ruamel/yaml/error.py',
    'src/ruamel/yaml/events.py',
    'src/ruamel/yaml/loader.py',
    'src/ruamel/yaml/main.py',
    'src/ruamel/yaml/mergevalue.py',
    'src/ruamel/yaml/nodes.py',
    'src/ruamel/yaml/parser.py',
    'src/ruamel/yaml/reader.py',
    'src/ruamel/yaml/representer.py',
    'src/ruamel/yaml/resolver.py',
    'src/ruamel/yaml/scalarbool.py',
    'src/ruamel/yaml/scalarfloat.py',
    'src/ruamel/yaml/scalarint.py',
    'src/ruamel/yaml/scalarstring.py',
    'src/ruamel/yaml/scanner.py',
    'src/ruamel/yaml/serializer.py',
    'src/ruamel/yaml/tag.py',
    'src/ruamel/yaml/timestamp.py',
    'src/ruamel/yaml/tokens.py',
    'src/ruamel/yaml/util.py',
    'src/tools/skill_lock.py',
    'src/utils/__init__.py',
    'src/utils/env.py',
    'src/utils/files.py',
    'src/utils/urls.py',
}
ENV = {
    'HOME', 'HERMES_HOME', 'TMPDIR', 'GPG_KEY', 'HOSTNAME', 'LANG', 'PATH',
    'PYTHON_SHA256', 'PYTHON_VERSION', 'container',
}
STACKED_MASKS = {'/dev/mqueue': ('mqueue', 'rw'), '/run/secrets': ('tmpfs', 'ro')}
READONLY_TMPFS = {
    '/proc/acpi', '/proc/scsi',
    '/sys/firmware', '/sys/fs/selinux', '/sys/devices/virtual/powercap',
    '/sys/devices/system/cpu',
}
PROC_READONLY = {'/proc/bus', '/proc/fs', '/proc/irq', '/proc/sys', '/proc/sysrq-trigger'}
PROC_NULL = {'/proc/kcore', '/proc/keys', '/proc/latency_stats', '/proc/timer_list', '/proc/sched_debug'}


class Rejected(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Rejected(reason)


def read(path):
    return Path(path).read_text(encoding='ascii')


def identity():
    require(sys.platform == 'linux' and Path.cwd() == LAB, 'expected Linux and /lab cwd')
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site,
            'expected isolated Python without site or bytecode')
    require(set(os.environ) <= ENV, 'unexpected environment key')
    for key, value in (('HOME', '/lab/home'), ('HERMES_HOME', '/lab/profile'), ('TMPDIR', '/lab')):
        require(os.environ.get(key) == value, 'unexpected synthetic directory environment')
    require('GPG_KEY' not in os.environ or re.fullmatch('[0-9A-F]{40}', os.environ['GPG_KEY']),
            'unexpected image public key ID')
    status = dict(line.split(':', 1) for line in read('/proc/self/status').splitlines())
    for field in ('Uid', 'Gid'):
        ids = status[field].split()
        require(len(ids) == 4 and all(int(value) == 65534 for value in ids),
                'unexpected process UID or GID')
    require(all(int(group) > 0 for group in status['Groups'].split()), 'root supplementary group')
    for field in ('CapInh', 'CapPrm', 'CapEff', 'CapBnd', 'CapAmb'):
        require(int(status[field], 16) == 0, 'process has capabilities')
    require(status['NoNewPrivs'].strip() == '1', 'no-new-privileges not set')
    require(status['Seccomp'].strip() == '2', 'seccomp filter not active')


def is_null(path):
    info = os.stat(path, follow_symlinks=False)
    return stat.S_ISCHR(info.st_mode) and os.major(info.st_rdev) == 1 and os.minor(info.st_rdev) == 3


def empty_readonly(path):
    return bool(os.statvfs(path).f_flag & os.ST_RDONLY) and not any(Path(path).iterdir())


def check_stack(point, records):
    require(len(records) == 2, 'expected exactly two isolation mask layers')
    base, mask = records
    if base[1] == mask[0]:
        base, mask = mask, base
    base_id, _, base_origin, base_kind, base_options = base
    _, mask_parent, mask_origin, mask_kind, mask_options = mask
    kind, mode = STACKED_MASKS[point]
    opposite = 'rw' if mode == 'ro' else 'ro'
    require(base_kind == kind and {mode, 'nosuid', 'nodev', 'noexec'} <= base_options
            and opposite not in base_options and base_origin.startswith('/')
            and (kind != 'mqueue' or base_origin == '/'), 'unexpected mount beneath isolation mask')
    require(mask_parent == base_id and mask_kind == 'tmpfs' and mask_origin.startswith('/')
            and mask_origin != '/' and 'ro' in mask_options and 'rw' not in mask_options
            and empty_readonly(point), 'isolation mask is missing, writable or not empty')


def mounts():
    seen = set()
    stacks = {point: [] for point in STACKED_MASKS}
    for line in read('/proc/self/mountinfo').splitlines():
        left, right = line.split(' - ', 1)
        mount_id, parent_id, _, origin, point, options, *_ = left.split()
        kind, _, _ = right.split()
        options = set(options.split(','))
        readonly = 'ro' in options and 'rw' not in options
        if point in stacks:
            stacks[point].append((mount_id, parent_id, origin, kind, options))
            continue
        require(point not in seen, 'stacked mounts in isolation namespace')
        seen.add(point)
        if point == '/':
            ok = origin == '/' and kind == 'overlay' and readonly
        elif point == '/lab':
            ok = (origin == '/' and kind == 'tmpfs'
                  and {'rw', 'nosuid', 'nodev', 'noexec'} <= options and 'ro' not in options)
        elif point in {'/dev', '/dev/pts', '/proc', '/sys', '/sys/fs/cgroup'}:
            expected = {'/dev': 'tmpfs', '/dev/pts': 'devpts', '/proc': 'proc',
                        '/sys': 'sysfs', '/sys/fs/cgroup': 'cgroup2'}
            ok = kind == expected[point] and (point in {'/dev/pts', '/proc'} or readonly)
            if point != '/sys/fs/cgroup':
                ok = ok and origin == '/'
        elif point in READONLY_TMPFS:
            ok = (kind == 'tmpfs' and readonly and origin.startswith('/')
                  and (origin == '/' or empty_readonly(point)))
        elif point in PROC_READONLY:
            ok = origin == point.removeprefix('/proc') and kind == 'proc' and readonly
        elif point == '/proc/interrupts':
            ok = origin == '/null' and kind == 'devtmpfs' and is_null(point)
        elif point in PROC_NULL or point == '/etc/resolv.conf':
            ok = kind in {'tmpfs', 'devtmpfs'} and is_null(point)
        elif point in {'/run/.containerenv', '/etc/hostname'}:
            ok = readonly and stat.S_ISREG(os.stat(point, follow_symlinks=False).st_mode)
        else:
            ok = False
        require(ok, 'unexpected mount or mount options')

    require({'/', '/lab', '/proc', '/sys', '/sys/fs/cgroup', '/dev', '/dev/pts',
             '/etc/resolv.conf'} <= seen, 'required mount missing')
    for point, records in stacks.items():
        check_stack(point, records)
    with open('/etc/resolv.conf', 'rb') as file:
        require(file.read(1) == b'', 'DNS mask is not empty')
    labfs = os.statvfs(LAB)
    require(0 < labfs.f_blocks * labfs.f_frsize <= 64 * MIB, 'lab tmpfs exceeds size limit')
    require(not any(LAB.iterdir()), 'lab tmpfs was not empty at startup')


def resources():
    # The specified cgroup-v2 container has its own namespace rooted at its limits.
    require(read('/proc/self/cgroup').strip() == '0::/', 'expected private cgroup v2 root')
    root = Path('/sys/fs/cgroup')
    quota, period = read(root / 'cpu.max').split()
    require(quota != 'max' and 0 < int(quota) <= int(period), 'CPU quota exceeds one core')
    for name, ceiling in (('pids.max', 32), ('memory.max', 256 * MIB)):
        value = read(root / name).strip()
        require(value != 'max' and 0 < int(value) <= ceiling, f'{name} exceeds limit')


def network():
    require(set(os.listdir('/sys/class/net')) == {'lo'}, 'unexpected network interface')
    for line in read('/proc/net/route').splitlines()[1:]:
        interface, destination, gateway, _, _, _, _, mask, *_ = line.split()
        address = ipaddress.IPv4Address(int.from_bytes(bytes.fromhex(destination), sys.byteorder))
        prefix_mask = int.from_bytes(bytes.fromhex(mask), sys.byteorder)
        require(interface == 'lo' and address.is_loopback and int(gateway, 16) == 0
                and prefix_mask & 0xff000000 == 0xff000000, 'unexpected IPv4 route')
    interfaces = Path('/proc/net/if_inet6')
    if interfaces.exists():
        for line in read(interfaces).splitlines():
            address, _, _, _, _, interface = line.split()
            require(interface == 'lo' and int(address, 16) == 1, 'unexpected IPv6 address')
    routes = Path('/proc/net/ipv6_route')
    if routes.exists():
        for line in read(routes).splitlines():
            dest, prefix, source, source_prefix, hop, _, _, _, flags, interface = line.split()
            # The kernel may report a non-forwarding reject default on loopback.
            loopback = int(dest, 16) == 1 and int(prefix, 16) == 128
            reject_default = int(dest, 16) == int(prefix, 16) == 0 and int(flags, 16) & 0x200
            require(interface == 'lo' and int(source, 16) == int(source_prefix, 16) == int(hop, 16) == 0
                    and (loopback or reject_default), 'unexpected IPv6 route')
    for name in ('unix', 'tcp', 'udp', 'raw', 'packet', 'tcp6', 'udp6', 'raw6'):
        table = Path('/proc/net') / name
        if name.endswith('6') and not table.exists():
            continue
        require(len(read(table).splitlines()) == 1, 'unexpected socket in namespace')
    for fd in os.listdir('/proc/self/fd'):
        try:
            mode = os.fstat(int(fd)).st_mode
        except OSError as exc:
            if exc.errno != errno.EBADF:  # The directory-listing descriptor has closed.
                raise
        else:
            require(not stat.S_ISSOCK(mode), 'unexpected inherited socket')


def write_probes():
    outside = Path('/tmp/.runtime-lab-write-probe')
    try:
        with outside.open('xb'):
            pass
    except OSError as exc:
        require(exc.errno in (errno.EROFS, errno.EACCES), 'outside write probe failed unexpectedly')
    else:
        outside.unlink()
        raise Rejected('write outside /lab succeeded')
    inside = LAB / '.write-probe'
    with inside.open('xb') as file:
        file.write(b'lab-only')
    require(inside.read_bytes() == b'lab-only', 'lab write probe failed')
    inside.unlink()


def gate():
    identity()
    mounts()
    resources()
    network()
    write_probes()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate packet entry')
        result[key] = value
    return result


def stage(wire):
    require(len(wire) <= MAX_WIRE, 'packet exceeds wire limit')
    try:
        files = json.loads(wire.decode('utf-8'), object_pairs_hook=unique_object)
    except (ValueError, RecursionError):
        raise Rejected('invalid packet JSON') from None
    require(isinstance(files, dict) and len(files) <= MAX_FILES, 'expected bounded file map')
    paths = files.keys()
    if paths != REQUIRED:
        require(paths <= REQUIRED, 'unexpected packet path')
        raise Rejected('required packet input missing')
    for encoded in files.values():
        require(isinstance(encoded, str) and len(encoded) <= 4 * ((MAX_FILE + 2) // 3),
                'invalid or oversized file value')
    for root in ('src', 'repo', 'checks', 'home', 'profile'):
        (LAB / root).mkdir()
    total = 0
    for path, encoded in files.items():
        try:
            data = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError):
            raise Rejected('invalid packet base64') from None
        total += len(data)
        require(len(data) <= MAX_FILE and total <= MAX_BYTES, 'packet exceeds decoded size limit')
        target = LAB / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as file:
            file.write(data)


def run_suites():
    sys.path[:0] = [str(LAB / 'src'), str(LAB / 'checks')]
    loader = unittest.TestLoader()
    suites = [loader.loadTestsFromName(name) for name in SUITES]
    counts = [suite.countTestCases() for suite in suites]
    require(all(counts), 'required suite empty')
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(suites))
    require(not loader.errors and result.testsRun == sum(counts) and result.wasSuccessful()
            and not result.skipped and not result.expectedFailures, 'runtime suites did not all pass')


def main():
    try:
        gate()
        print('ISOLATION_PASS', flush=True)
        wire = sys.stdin.buffer.read(MAX_WIRE + 1)
        if wire:
            stage(wire)
            run_suites()
    except Rejected as exc:
        print(f'LAB_REJECTED: {exc}', file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError):
        print('LAB_REJECTED: required isolation observation or input unavailable', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
