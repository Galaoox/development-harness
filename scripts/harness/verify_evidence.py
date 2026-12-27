"""Verify a final, local delivery, not the truth of a test result. No extraction.

First run: pass the reviewed --candidate (full SHA-256), --record, --current
line numbers and --root. Retain the returned seal separately. Reopen with
--expect SEAL and identical arguments. Use Markdown links or --require for
all mandatory files (paths in ordinary prose are not links). Linked CSVs
are matrices unless declared with --attachment CSV or --zip-attachment ZIP MEMBER.
Use exact root- or archive-relative paths for declarations. Matrix paths resolve
from each document. Only unselected record lines may be historical.
"""
import csv
import io
import argparse
import hashlib
import json
import os
import re
import stat
import zlib
import sys
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import unquote


LINK = re.compile(r'\[\[([^\]\n]+)\]\]|\[[^\]\n]*\]\(\s*(<[^>\n]+>|(?:[^()\n]|\([^()\n]*\))+)\)')
ID = re.compile(r'(?i)(?<![\w-])[0-9a-f]{7,64}(?![\w-])')
LABEL = re.compile(r'(?i)\b(?:candidato|candidate)\b[ *`:=\t]+([a-f0-9]{7,64})\b')
DEVICE = re.compile(r'(?i)^(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)')
TEMP = {'scratch', 'tmp', 'temp'}
MAX_TEXT = 16 * 1024**2
FAILURES = (csv.Error, RecursionError, OSError, ValueError, RuntimeError, zipfile.BadZipFile, EOFError, zlib.error)


def links(line):
    for match in LINK.finditer(line):
        wiki, md = match.groups()
        raw = wiki.split('|')[0].rstrip('\\') if wiki else md
        raw = re.sub(r'\s+"[^"]*"$', '', raw.strip()).strip('<>')
        name = unquote(raw.split('#')[0].split('?')[0]).strip()
        if name and not re.match(r'(?i)^(https?://|mailto:)', name):
            yield name, bool(wiki)


def relative(base, value):
    """No absolute paths, device names, temporary trees or root escapes.

    >>> relative('entrega', '../insumos/a.pdf')
    'insumos/a.pdf'
    >>> relative('', '../fuera')
    Traceback (most recent call last):
    ...
    ValueError: ruta fuera de la entrega
    >>> relative('', 'NUL.txt')
    Traceback (most recent call last):
    ...
    ValueError: ruta temporal o ambigua
    """
    value = value.replace('\\', '/')
    if not value or value.startswith('/') or ':' in value or '\x00' in value:
        raise ValueError('ruta no local o absoluta')
    parts = list(PurePosixPath(base).parts)
    for part in value.split('/'):
        if part in ('', '.'):
            continue
        if part == '..':
            if not parts:
                raise ValueError('ruta fuera de la entrega')
            parts.pop()
        elif part.casefold() in TEMP or part.endswith((' ', '.')) or DEVICE.match(part):
            raise ValueError('ruta temporal o ambigua')
        else:
            parts.append(part)
    if not parts:
        raise ValueError('falta el nombre del archivo')
    return '/'.join(parts)


def attachment_path(name, suffix):
    if relative('', name) != name or not name.lower().endswith(suffix):
        raise ValueError(f'se requiere una ruta canónica {suffix}: {name}')
    return name


def resolve(base, value, wiki, exists):
    for folder in dict.fromkeys((base, '') if wiki else (base,)):
        path = relative(folder, value)
        if exists(path):
            return path
        if wiki and not path.lower().endswith('.md') and exists(path + '.md'):
            return path + '.md'
    raise ValueError('destino ausente: ' + value)


def check_ids(ids, expected):
    """A listed artifact must not claim a different candidate.

    >>> check_ids(LABEL.findall('Validación del candidato `aaaaaaaaaa` en QA'), {'0123456789ab'})
    Traceback (most recent call last):
    ...
    ValueError: candidato distinto en la evidencia
    """
    for token in ids:
        if token.lower() not in expected:
            raise ValueError('candidato distinto en la evidencia')


def matrix(content):
    rows = csv.DictReader(io.StringIO(content.decode('utf-8-sig'), newline=''), strict=True)
    fields = rows.fieldnames or []
    if not {'ID', 'Evidencia'} <= set(fields) or len(fields) != len(set(fields)):
        raise ValueError('matriz sin columnas únicas ID y Evidencia')
    ids = set()
    for row in rows:
        key = (row['ID'] or '').strip()
        if not key or key in ids or None in row or None in row.values():
            raise ValueError(f'fila inválida o ID duplicado: {key}')
        ids.add(key)
        for part in row['Evidencia'].split(';'):
            # A path may carry a V31 row annotation, not arbitrary trailing prose.
            part = re.sub(r' +\(fila [0-9]+\)$', '', part.strip())
            if not part:
                raise ValueError(f'falta evidencia para {key}')
            yield key, part
    if not ids:
        raise ValueError('matriz vacía')


def inspect_text(name, content, expected):
    if name.lower().endswith('.csv'):
        return [(path, False) for _, path in matrix(content)]
    if name.lower().endswith('.json'):
        obj = json.loads(content)
        if isinstance(obj, dict):
            check_ids([str(obj[k]) for k in ('candidate', 'candidato') if k in obj], expected)
        return []
    text = content.decode('utf-8-sig')
    text = re.sub(r'(?ms)^(```|~~~)[^\n]*\n.*?^\1\s*$', '', text)
    check_ids(LABEL.findall(text), expected)
    return list(links(text))


def check_zip(path, expected, attachments):
    # No extraction. Reject ambiguous names before using the ZIP index.
    with zipfile.ZipFile(path) as z:
        seen, files, total = set(), set(), 0
        for item in z.infolist():
            name = item.filename.removesuffix('/')
            folded = name.casefold()
            if (not name or relative('', name) != name or folded in seen
                    or item.orig_filename != item.filename
                    or stat.S_ISLNK(item.external_attr >> 16) or item.flag_bits & 1):
                raise ValueError('miembro ZIP ambiguo, cifrado o inseguro')
            seen.add(folded)
            total += item.file_size
            if not item.is_dir():
                if item.file_size:
                    files.add(name)
                elif folded.endswith('.csv'):
                    raise ValueError(f'CSV vacío en ZIP: {name}')
        if attachments and not attachments <= files:
            raise ValueError('adjunto ZIP ausente: ' + ', '.join(sorted(attachments - files)))
        if not files or total > 512 * 1024**2 or z.testzip() is not None:
            raise ValueError('ZIP vacío, mayor de 512 MiB descomprimido o CRC incorrecto')
        count = 0
        for name in sorted(files):
            if not name.lower().endswith(('.md', '.json', '.csv')):
                continue
            if z.getinfo(name).file_size > MAX_TEXT:
                raise ValueError('texto de más de 16 MiB en ZIP')
            if attachments and name in attachments:
                continue
            for target, wiki in inspect_text(name, z.read(name), expected):
                resolve(str(PurePosixPath(name).parent), target, wiki, files.__contains__)
                count += 1
        return count


def verify(args):
    errors, warnings, digests, visited = [], [], {}, set()
    root = Path(args.root).resolve(strict=True)
    if not root.is_dir() or any(x.casefold() in TEMP for x in root.parts):
        raise ValueError('la raíz debe ser una carpeta definitiva, fuera de scratch')

    def local(name):
        p = (root / name).resolve()
        if not p.is_relative_to(root) or any(x.casefold() in TEMP for x in p.parts):
            raise ValueError('destino externo o temporal')
        return p

    def exists(name):
        p = local(name)
        return p.is_file() and p.stat().st_size > 0

    record = relative('', args.record)
    record_bytes = local(record).read_bytes()
    lines = record_bytes.decode('utf-8-sig').splitlines()
    hashes = {record: hashlib.sha256(record_bytes).hexdigest()}
    current = set(args.current)
    if not current or min(current) < 1 or max(current) > len(lines):
        raise ValueError('línea vigente fuera del registro')
    selected = '\n'.join(lines[n - 1] for n in sorted(current))
    expected = {s.lower() for s in args.candidate}
    tokens = {s.lower() for s in ID.findall(LINK.sub('', selected))}
    if any(not re.fullmatch('[a-f0-9]{64}', s) for s in expected) or not expected <= tokens:
        errors.append('candidato esperado ausente del texto vigente')
    check_ids(LABEL.findall(selected), expected)
    folder = str(PurePosixPath(record).parent)
    queue = []
    for i, line in enumerate(lines, 1):
        for name, wiki in links(line):
            try:
                target = resolve(folder, name, wiki, exists)
                if i in current:
                    queue.append(target)
            except FAILURES as exc:
                (errors if i in current else warnings).append(f'L{i}: {exc}')
    required = [relative('', x) for x in args.require]
    attachments = {attachment_path(name, '.csv') for name in args.attachment}
    zip_attachments = {}
    for archive, member in args.zip_attachment:
        zip_attachments.setdefault(attachment_path(archive, '.zip'), set()).add(attachment_path(member, '.csv'))
    if attachments.intersection(required):
        raise ValueError('el mismo CSV se requiere como matriz y adjunto')
    queue.extend(required)
    queue.extend(sorted(attachments))
    queue.extend(sorted(zip_attachments))
    for digest, target in args.sha256:
        name = relative('', target)
        if not re.fullmatch('[a-fA-F0-9]{64}', digest):
            raise ValueError('SHA-256 inválido')
        if name in digests and digests[name] != digest.lower():
            raise ValueError('huellas contradictorias')
        digests[name] = digest.lower()
        queue.append(name)
    if not queue:
        errors.append('falta evidencia local obligatoria')
    inside = 0
    bad_rows, bad_targets = set(), set()
    for name in queue:
        if name in visited:
            continue
        visited.add(name)
        try:
            p = local(name)
            if not exists(name) or p == local(record):
                raise ValueError('archivo ausente, vacío o autorreferencia')
            with p.open('rb') as stream:
                sha = hashlib.sha256()
                for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                    sha.update(chunk)
            hashes[name] = sha.hexdigest()
            if name in digests and hashes[name] != digests[name]:
                raise ValueError('SHA-256 distinto al registrado')
            suffix = p.suffix.lower()
            if name in attachments:
                if not p.name.lower().endswith('.csv') or p.stat().st_size > MAX_TEXT:
                    raise ValueError('adjunto CSV inválido o mayor de 16 MiB')
            elif suffix == '.zip':
                inside += check_zip(p, expected, zip_attachments.get(name))
            elif name in zip_attachments:
                raise ValueError('un adjunto ZIP requiere un archivo .zip')
            elif suffix in ('.md', '.json', '.csv'):
                if p.stat().st_size > MAX_TEXT:
                    raise ValueError('texto de más de 16 MiB')
                data = p.read_bytes()
                if hashlib.sha256(data).hexdigest() != hashes[name]:
                    raise ValueError('archivo inestable')
                base = str(PurePosixPath(name).parent)
                if suffix == '.csv':
                    for key, target in matrix(data):
                        try:
                            queue.append(resolve(base, target, False, exists))
                        except FAILURES as exc:
                            bad_rows.add((name, key))
                            bad_targets.add((base, target))
                            errors.append(f'{name} [{key}] {target}: {exc}')
                else:
                    for target, wiki in inspect_text(name, data, expected):
                        queue.append(resolve(base, target, wiki, exists))
        except FAILURES as exc:
            errors.append(f'{name}: {exc}')
    proof = dict(files=hashes, current=sorted(current), candidate=sorted(expected), record=record)
    if attachments or zip_attachments:
        proof['attachments'] = dict(csv=sorted(attachments),
                                    zip_csv={name: sorted(members) for name, members in zip_attachments.items()})
    seal = hashlib.sha256(json.dumps(proof, sort_keys=True).encode()).hexdigest()
    if args.expect is not None and seal != args.expect:
        errors.append('entrega distinta de la revisada')
    return dict(errors=errors, warnings=warnings, files_checked=len(visited), zip_links=inside,
                matrix_rows_with_errors=len(bad_rows), invalid_matrix_targets=len(bad_targets),
                seal=None if errors else seal, compared=args.expect is not None,
                hashes_requested=len(digests), candidates=sorted(expected), current=sorted(current))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True)
    parser.add_argument('--expect', help='Huella de entrega guardada fuera de la carpeta')
    parser.add_argument('--record', required=True)
    parser.add_argument('--current', type=int, nargs='+', required=True)
    parser.add_argument('--candidate', nargs='+', required=True, help='SHA-256 del candidato revisado')
    parser.add_argument('--require', action='append', default=[], metavar='FILE')
    parser.add_argument('--sha256', action='append', nargs=2, default=[], metavar=('HASH','FILE'))
    parser.add_argument('--attachment', action='append', default=[], metavar='CSV',
                        help='CSV opaco obligatorio, sin --require para el mismo archivo')
    parser.add_argument('--zip-attachment', action='append', nargs=2, default=[], metavar=('ZIP','MEMBER'),
                        help='CSV opaco obligatorio identificado por ZIP y miembro exactos')
    args = parser.parse_args()
    try:
        report = verify(args)
    except FAILURES as exc:
        report = dict(errors=[str(exc)], warnings=[])
    status = 'BLOCKED' if report['errors'] else 'UNSEALED' if not args.expect else 'WARNING' if report['warnings'] else 'PASS'
    print(json.dumps(dict(status=status, **report), ensure_ascii=True))
    return 2 if status == 'BLOCKED' else 0


if __name__ == '__main__':
    sys.exit(main())
