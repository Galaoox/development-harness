"""Summarize one finished OMP phase, without reading raw logs into chat.

Use the real process exit code, phase events and matching session. Supply a
fresh verify_candidate.py verify --expect result and --candidate only for a
claimed delivery. Omit both on a deliberate stop. No test or acceptance verdict.
"""
import argparse
import json
from pathlib import Path
import re


def rows(path):
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            event = json.loads(line)
            if not isinstance(event, dict) or not event.get('type'):
                raise ValueError('invalid event')
            yield event


def inspect(a):
    if a.exit_code:
        raise ValueError(f'process exit {a.exit_code}')
    pending, reads, messages = {}, set(), set()
    header = final = None
    ended = False
    failed = 0
    repo = a.repo.resolve(strict=True)
    for e in rows(a.events):
        kind = e['type']
        if ended or (header is None and kind != 'session'):
            raise ValueError('not one OMP phase')
        if kind == 'session':
            if header or not e['id'] or Path(e['cwd']).resolve() != repo:
                raise ValueError('unexpected checkout or session')
            header = e['id']
        elif kind == 'tool_execution_start':
            pending[e['toolCallId']] = (e['toolName'], e.get('args', {}).get('path'))
        elif kind == 'tool_execution_end':
            name, path = pending.pop(e['toolCallId'])
            if name != e['toolName']:
                raise ValueError('mismatched tool')
            if e['isError'] is not False:
                failed += 1
            elif name == 'read' and path:
                reads.add((repo / path.removesuffix(':raw')).resolve())
        elif kind == 'message_end' and e['message']['role'] == 'assistant':
            final = e['message']
            if final['provider'] + '/' + final['model'] != a.model or final['serviceTier'] != a.tier:
                raise ValueError('model or tier mismatch')
            if not final.get('responseId') or final['responseId'] in messages:
                raise ValueError('missing or duplicate response ID')
            messages.add(final['responseId'])
        elif kind == 'agent_end':
            ended = e.get('isTerminal') is True
    if not ended or pending or not final or final['stopReason'] != 'stop':
        raise ValueError('incomplete or interrupted phase')
    text = ' '.join(x.get('text', '') for x in final['content'] if x['type'] == 'text').strip()
    if not text or re.search(r'(?im)^\s*[*#` ]*(BLOCKED|FAIL(?:ED)?)\b', text):
        raise ValueError('empty or negative final report')
    if any(f.resolve() not in reads for f in a.read):
        raise ValueError('missing required successful read')
    session = model = effort = tier = None
    remaining = messages.copy()
    for e in rows(a.session):
        kind = e['type']
        if kind == 'session':
            if session or e['id'] != header or Path(e['cwd']).resolve() != repo:
                raise ValueError('session or checkout mismatch')
            session = e['id']
        elif kind == 'model_change':
            model = e['model']
        elif kind == 'thinking_level_change':
            effort = e['thinkingLevel']
        elif kind == 'service_tier_change':
            tier = e['serviceTier']['openai']
        elif kind == 'message' and e['message'].get('responseId') in remaining:
            if (session, model, effort, tier) != (header, a.model, a.effort, a.tier):
                raise ValueError('wrong phase settings in session')
            remaining.remove(e['message']['responseId'])
    if remaining:
        raise ValueError('phase responses missing from session')
    out = dict(session=header, model=a.model, effort=a.effort, tier=a.tier,
               responses=len(messages), distinct_reads=len(reads), tool_errors=failed)
    if not a.candidate or not a.proof:
        return dict(out, status='BLOCKED', reason='no verified candidate supplied; inspect final report and diff')
    proof = json.loads(a.proof.read_bytes())
    if (not re.fullmatch('[0-9a-f]{64}', a.candidate) or proof.get('candidate') != a.candidate
            or proof.get('status') != 'PASS' or proof.get('compared') is not True
            or proof.get('repo') != str(repo)):
        raise ValueError('candidate proof mismatch')
    return dict(out, candidate=a.candidate, status='REVIEW_REQUIRED')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('events', 'session', 'repo'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--exit-code', type=int, required=True)
    for key in ('model', 'effort', 'tier'):
        parser.add_argument('--' + key, required=True)
    parser.add_argument('--read', action='append', default=[], type=Path)
    parser.add_argument('--proof', type=Path)
    parser.add_argument('--candidate')
    try:
        report = inspect(parser.parse_args())
    except (OSError, UnicodeError, KeyError, TypeError, AttributeError, ValueError, RuntimeError) as exc:
        report = dict(status='BLOCKED', reason=str(exc) if type(exc) is ValueError else type(exc).__name__)
    print(json.dumps(report))
    raise SystemExit(2 if report['status'] == 'BLOCKED' else 0)
