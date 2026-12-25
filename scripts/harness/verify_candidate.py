"""Check an exact Git increment in a trusted, idle checkout. No repository writes.

capture --repo R --allow new.py --resume existing.py SHA256 --protect config
verify --repo R --baseline BASE.json --baseline-id ID [--expect CANDIDATE]
Keep capture stdout outside R and the baseline_id separately. Pin the first
verify candidate before tests; repeat with --expect after. --resume is for
explicitly approved, already dirty regular files only, never a wildcard.
Git inventory plus explicit protected files; ignored outputs and transient
changes are not covered. A matching identity does not prove behavior.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys


class Blocked(Exception):
    pass


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
    return hashlib.sha256(data.encode('ascii')).hexdigest()


def safe_name(name):
    """Reject ambiguous Windows paths before touching the filesystem.

    >>> safe_name('tests/añadido uno.txt')
    'tests/añadido uno.txt'
    >>> safe_name('../externo')
    Traceback (most recent call last):
    ...
    verify_candidate.Blocked: ruta no admitida: ../externo
    >>> safe_name('.git/config')
    Traceback (most recent call last):
    ...
    verify_candidate.Blocked: ruta no admitida: .git/config
    """
    for part in name.split('/'):
        if (not part or part.endswith(('.', ' ')) or part.casefold() == '.git'
                or re.search(r'[\x00-\x1f\\:*?"<>|]', part)
                or re.fullmatch(r'(?i)con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$',
                                part.split('.')[0].strip())):
            raise Blocked('ruta no admitida: ' + name)
    return name


def fingerprint(root, name):
    path = root
    for part in safe_name(name).split('/'):
        path = path / part
        try:
            meta = path.lstat()
        except FileNotFoundError:
            return None
        if stat.S_ISLNK(meta.st_mode) or getattr(meta, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise Blocked('enlace o redirección: ' + name)
    if not stat.S_ISREG(meta.st_mode) or path.resolve(strict=True) != path:
        raise Blocked('se requiere archivo normal: ' + name)
    sha = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            sha.update(chunk)

    # Reading the file can itself update the access time.
    def identity(s):
        return s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns

    if identity(meta) != identity(path.lstat()):
        raise Blocked('archivo inestable: ' + name)
    return {'sha256': sha.hexdigest(), 'mode': stat.S_IMODE(meta.st_mode)}


def git(root, *args, data=None):
    # WindowsApps Git may resolve on PATH but deny execution by uv Python.
    exe = None
    if os.name == 'nt' and os.environ.get('ProgramFiles'):
        native = Path(os.environ['ProgramFiles']) / 'Git' / 'cmd' / 'git.exe'
        if native.is_absolute() and native.is_file():
            exe = str(native)
    exe = exe or shutil.which('git')
    if not exe or not os.path.isabs(exe):
        raise Blocked('Git no disponible por ruta absoluta')
    cmd = [exe, '--no-optional-locks', '--no-lazy-fetch', '-C', str(root),
           '-c', 'core.fsmonitor=false', '-c', 'core.untrackedCache=false', *args]
    result = subprocess.run(cmd, input=data, capture_output=True, timeout=45,
                            env={**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GIT_ALLOW_PROTOCOL': ''})
    if result.returncode or result.stderr.strip():
        raise Blocked('Git falló o emitió advertencias: ' + args[0])
    return result.stdout


def inventory(root):
    top, gitdir, common, head = git(root, 'rev-parse', '--path-format=absolute',
                                   '--show-toplevel', '--git-dir', '--git-common-dir', 'HEAD').decode().splitlines()
    if Path(top).resolve() != root or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', head):
        raise Blocked('indique la raíz exacta de un checkout con HEAD')
    branch = git(root, 'rev-parse', '--symbolic-full-name', 'HEAD').decode().strip()
    index = hashlib.sha256()
    tracked = bytearray()
    for row in git(root, 'ls-files', '-v', '--stage', '-z').split(b'\0'):
        if not row:
            continue
        fields, name = row.split(b'\t', 1)
        if not fields.startswith(b'H ') or not fields.endswith(b' 0') or fields.startswith(b'H 160000 '):
            raise Blocked('índice con conflictos, submódulos o entradas ocultas')
        index.update(row[2:] + b'\0')  # exactly git ls-files --stage -z
        tracked.extend(name + b'\0')
    # git status can otherwise execute a configured external clean filter.
    if tracked:
        attrs = git(root, 'check-attr', '--stdin', '-z', 'filter', data=tracked).split(b'\0')
        if any(v not in (b'unspecified', b'unset') for v in attrs[2::3]):
            raise Blocked('filtro de contenido: requiere revisión específica')
    rows = git(root, 'status', '--porcelain=v1', '--no-renames', '--untracked-files=all',
               '--ignore-submodules=none', '-z').split(b'\0')
    dirty = {}
    for row in rows:
        if not row:
            continue
        if row[2:3] != b' ' or row[:2] in (b'!!', b'  '):
            raise Blocked('estado Git ambiguo')
        name = safe_name(row[3:].decode())
        if name in dirty:
            raise Blocked('estados superpuestos: ' + name)
        dirty[name] = row[:2].decode()
    return dict(repo=str(root), git_dir=gitdir, common_dir=common, branch=branch,
                head=head, index=index.hexdigest(), dirty=dirty)


def snapshot(root, allow, protect, previous=None, resume=()):
    if any(k in os.environ for k in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE',
                                      'GIT_COMMON_DIR', 'GIT_OBJECT_DIRECTORY', 'GIT_NAMESPACE')):
        raise Blocked('entorno Git redirigido')
    for name in allow + protect + [n for n, _ in resume]:
        safe_name(name)
    info = inventory(root)
    dirty = set(info['dirty'])
    if previous is None:
        overlap = set(allow) & (dirty | set(protect))
        if overlap:
            raise Blocked('cambio previo o protegido en alcance: ' + ', '.join(sorted(overlap)))
        for name, expected in resume:
            if name in allow or name in protect or info['dirty'].get(name) not in (' M', '??'):
                raise Blocked('continuación no permitida: ' + name)
            if not re.fullmatch('[0-9a-f]{64}', expected):
                raise Blocked('huella de continuación inválida')
            allow.append(name)
    else:
        for field in ('repo', 'git_dir', 'common_dir', 'branch', 'head', 'index'):
            if info[field] != previous[field]:
                raise Blocked('cambió ' + field)
        outside = dirty - set(previous['dirty']) - set(allow) - set(protect)
        if outside:
            raise Blocked('fuera de alcance: ' + ', '.join(sorted(outside)))
    paths = sorted(dirty | set(allow) | set(protect) | set((previous or {}).get('files', {})))
    if len({n.casefold() for n in paths}) != len(paths) or len(allow + protect) != len(set(allow + protect)):
        raise Blocked('rutas duplicadas o ambiguas')
    for name in dirty:
        if (info['dirty'][name] == '??' and name not in protect and name not in allow
                and set(name.casefold().split('/')[:-1]) & {'node_modules', 'obj', 'bin', 'dist',
                                                           '.venv', '__pycache__', 'coverage', 'testresults'}):
            raise Blocked('artefactos sin ignorar: clasifique antes de capturar: ' + name)
    files = {n: fingerprint(root, n) for n in paths}
    for name, expected in resume:
        if not files[name] or files[name]['sha256'] != expected:
            raise Blocked('no coincide el archivo aceptado: ' + name)
    if inventory(root) != info:
        raise Blocked('checkout inestable durante la lectura')
    return dict(info, version=2, allow=sorted(allow), protect=sorted(protect), files=files)


def run(args):
    root = args.repo.resolve(strict=True)
    if args.action == 'capture':
        base = snapshot(root, args.allow, args.protect, resume=args.resume)
        return dict(base, baseline_id=digest(base))
    source = args.baseline.resolve(strict=True)
    if not source.is_file() or source.is_relative_to(root):
        raise Blocked('la base debe estar fuera del checkout')
    base = json.loads(source.read_text(encoding='utf-8-sig'))
    if (not isinstance(base, dict) or base.pop('status', None) != 'PASS'
            or base.pop('baseline_id', None) != args.baseline_id
            or digest(base) != args.baseline_id or base.get('version') != 2):
        raise Blocked('base inválida o modificada')
    now = snapshot(root, base['allow'], base['protect'], base)
    changed = changes(base, now)
    candidate = digest(now)
    if args.expect is not None and args.expect != candidate:
        raise Blocked('candidato distinto al registrado antes de las pruebas')
    return dict(repo=str(root), baseline_id=args.baseline_id, candidate=candidate, compared=args.expect is not None,
                head=now['head'], branch=now['branch'], index=now['index'], changes=changed)


def changes(base, now):
    """Compare bytes even if Git reports the same status before and after.

    >>> base = dict(allow=['a'], protect=[], files={'a': None, 'b': 'old'}, dirty={'b': ' M'})
    >>> changes(base, dict(files={'a': 'new', 'b': 'old'}, dirty={'a': '??', 'b': ' M'}))
    {'a': {'change': 'A', 'file': 'new', 'git': '??'}}
    >>> changes(base, dict(files={'a': None, 'b': 'new'}, dirty={'b': ' M'}))
    Traceback (most recent call last):
    ...
    verify_candidate.Blocked: archivo protegido o preexistente: b
    """
    changed = {}
    for name, old in base['files'].items():
        new = now['files'][name]
        if old == new and base['dirty'].get(name) == now['dirty'].get(name):
            continue
        if name not in base['allow'] or name in base['protect']:
            raise Blocked('archivo protegido o preexistente: ' + name)
        changed[name] = {'change': 'A' if old is None else 'D' if new is None else 'M',
                         'file': new, 'git': now['dirty'].get(name)}
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='action', required=True)
    for operation in ('capture', 'verify'):
        sub = commands.add_parser(operation, allow_abbrev=False)
        sub.add_argument('--repo', required=True, type=Path)
        if operation == 'capture':
            sub.add_argument('--allow', action='append', default=[], help='archivo editable; repetir por ruta')
            sub.add_argument('--resume', action='append', nargs=2, default=[], metavar=('PATH', 'APPROVED_SHA256'))
            sub.add_argument('--protect', action='append', default=[], help='archivo protegido adicional; repetir por ruta')
        else:
            sub.add_argument('--baseline', required=True, type=Path)
            sub.add_argument('--baseline-id', required=True, help='baseline_id conservado por el revisor')
            sub.add_argument('--expect', help='candidate registrado antes de las pruebas')
    args = parser.parse_args()
    try:
        print(json.dumps(dict(run(args), status='PASS'), sort_keys=True))
        return 0
    except Blocked as exc:
        error = str(exc)
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        error = 'lectura no verificable: ' + type(exc).__name__
    print(json.dumps({'status': 'BLOCKED', 'error': error}))
    return 2


if __name__ == '__main__':
    sys.exit(main())
