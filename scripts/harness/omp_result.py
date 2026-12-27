"""Summarize one finished OMP phase, without reading raw logs into chat.

Use the real process exit code, phase events and matching session. Supply a
fresh verify_candidate.py verify --expect result and --candidate only for a
claimed delivery. --tier is the observed effective response tier, not the
requested setting. Omit the proof and candidate on a deliberate stop. No
test or acceptance verdict.
"""
import argparse
import json
from pathlib import Path
import re


# BLOCKED can prefix a reason. Require a delimiter after FAIL/FAILED so
# "Failed tests before the fix" is not treated as a status.
NEGATIVE = re.compile(
    r'^[ \t]*(?:[-+>][ \t]+)?[#*_` \t]*'
    r'(?:(?:status|result|estado|resultado|verdict|veredicto)[*_` \t]*:[*_` \t]*)?'
    r'(?:(?:blocked|bloquead[oa])\b|fail(?:ed)?[*_` \t]*(?:[:.–—-]|\r?$))', re.I | re.M
)


def rows(path):
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError('invalid event')
            field(event, 'type')
            yield event


def field(obj, key):
    value = obj[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'invalid {key}')
    return value


def response(message):
    return tuple(field(message, key) for key in ('role', 'provider', 'model', 'serviceTier', 'stopReason'))


def report_parts(message):
    return tuple(part['text'] for part in message['content'] if part['type'] == 'text')


def check_session(a, repo, header, messages, final_report):
    stream = rows(a.session)
    first = next(stream, None)
    if first is not None and first['type'] == 'title':
        first = next(stream, None)
    if first is None or first['type'] != 'session':
        raise ValueError('missing session header')
    if first['id'] != header or Path(first['cwd']).resolve() != repo:
        raise ValueError('session or checkout mismatch')

    model = effort = tier = None
    ordered = iter(messages)
    expected_id = next(ordered)
    started = False
    for e in stream:
        kind = e['type']
        if kind == 'session':
            raise ValueError('session or checkout mismatch')
        elif kind == 'model_change':
            model = field(e, 'model')
        elif kind == 'thinking_level_change':
            effort = field(e, 'thinkingLevel')
        elif kind == 'service_tier_change':
            setting = e['serviceTier']
            # An explicit reset is distinct from an absent setting. Actual
            # responses must still independently report this literal tier.
            tier = 'default' if setting is None else field(setting, 'openai')
        elif kind == 'message':
            message = e['message']
            response_id = message.get('responseId')
            if response_id not in messages:
                if started and field(message, 'role') == 'assistant':
                    raise ValueError('extra assistant response in session')
                continue  # Unrelated resume history or non-assistant message.
            if response_id != expected_id or response(message) != messages[response_id]:
                raise ValueError('conflicting or out-of-order phase response in session')
            if (model, effort, tier) != (a.model, a.effort, a.tier):
                raise ValueError('wrong phase settings in session')
            started = True
            expected_id = next(ordered, None)
            if expected_id is None and report_parts(message) != final_report:
                raise ValueError('different final report in session')
    if expected_id is not None:
        raise ValueError('phase responses missing from session')


def inspect(a):
    if a.exit_code:
        raise ValueError(f'process exit {a.exit_code}')
    pending, reads, messages = {}, set(), {}
    header = final_report = None
    ended = False
    failed = 0
    repo = a.repo.resolve(strict=True)
    for e in rows(a.events):
        kind = e['type']
        if ended or (header is None and kind != 'session'):
            raise ValueError('not one OMP phase')
        if kind == 'session':
            if header is not None or Path(e['cwd']).resolve() != repo:
                raise ValueError('unexpected checkout or session')
            header = field(e, 'id')
        elif kind.startswith('tool_execution_'):
            if final_report is not None:
                raise ValueError('tool after final stop')
            call_id, name = field(e, 'toolCallId'), field(e, 'toolName')
            if kind == 'tool_execution_start':
                if call_id in pending:
                    raise ValueError('duplicate pending tool call')
                pending[call_id] = name, e.get('args', {}).get('path')
            elif kind in ('tool_execution_end', 'tool_execution_update'):
                if call_id not in pending or pending[call_id][0] != name:
                    raise ValueError('mismatched tool')
                if kind == 'tool_execution_end':
                    _, path = pending.pop(call_id)
                    error = e['isError']
                    if type(error) is not bool:
                        raise ValueError('invalid tool result')
                    if error:
                        failed += 1
                    elif name == 'read' and path:
                        reads.add((repo / path.removesuffix(':raw')).resolve())
            else:
                raise ValueError('unknown tool execution event')
        elif final_report is not None and kind in ('agent_start', 'turn_start', 'message_start',
                                                    'message_update', 'message_end'):
            raise ValueError('new activity after final stop')
        elif kind == 'message_end':
            message = e['message']
            if field(message, 'role') != 'assistant':
                continue
            info = response(message)
            _, provider, model, tier, stop = info
            if provider + '/' + model != a.model or tier != a.tier:
                raise ValueError('model or tier mismatch')
            response_id = field(message, 'responseId')
            if response_id in messages:
                raise ValueError('duplicate response ID')
            messages[response_id] = info
            if stop == 'stop':
                final_report = report_parts(message)
            elif stop != 'toolUse':
                raise ValueError('interrupted assistant response')
        elif kind == 'agent_end':
            if e.get('isTerminal') is not True or pending or final_report is None:
                raise ValueError('incomplete or interrupted phase')
            ended = True
    if not ended:
        raise ValueError('missing terminal phase end')
    text = '\n'.join(final_report).strip()
    if not text or NEGATIVE.search(text):
        raise ValueError('empty or negative final report')
    if any(f.resolve() not in reads for f in a.read):
        raise ValueError('missing required successful read')
    check_session(a, repo, header, messages, final_report)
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
    for key in ('model', 'effort'):
        parser.add_argument('--' + key, required=True)
    parser.add_argument('--tier', required=True, help='literal observed effective response serviceTier')
    parser.add_argument('--read', action='append', default=[], type=Path)
    parser.add_argument('--proof', type=Path)
    parser.add_argument('--candidate')
    try:
        report = inspect(parser.parse_args())
    except (OSError, UnicodeError, KeyError, TypeError, AttributeError, ValueError, RuntimeError) as exc:
        report = dict(status='BLOCKED', reason=str(exc) if type(exc) is ValueError else type(exc).__name__)
    print(json.dumps(report))
    raise SystemExit(2 if report['status'] == 'BLOCKED' else 0)
