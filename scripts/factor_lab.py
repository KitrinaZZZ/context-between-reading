"""Eight-condition context experiment. No inference on import or preparation.

The same source comment is crossed with title, reply and retrospective event
background. Formal records are immutable; edited inputs use exploratory storage.
"""
import concurrent.futures
import itertools
import json
import os
import random
import shutil
import signal
import subprocess
import sys
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import context_lab as source
from run_context_v13 import validate_shape

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / 'experiments/context-v1.4'
PRIVATE = ROOT / 'data/restricted/context-run-v1.4'
FACTORS = ('title', 'reply', 'event')
CONDITIONS = {
    '_'.join(f for f, enabled in zip(FACTORS, bits) if enabled) or 'comment': dict(zip(FACTORS, bits))
    for bits in itertools.product((False, True), repeat=3)
}
PILOT = ('N002', 'N007', 'N024', 'N028', 'N035')
SEED = 20261011
INSTRUCTION = ('Interpret only the supplied text. Separate explicit meaning from plausible inference. '
               'Background statements may postdate the comment: do not attribute later knowledge to the commenter. '
               'Treat quoted claims and thread titles as attributed discussion, not established facts. '
               'Return the fixed output contract in Chinese; English reading copies will be derived separately.')

def now():
    return datetime.now(timezone.utc).isoformat()

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def write(path, value, private=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if private:
        os.chmod(tmp, 0o600)
    tmp.replace(path)

def condition_name(flags):
    return '_'.join(f for f in FACTORS if flags[f]) or 'comment'

def build_input(sid, record, flags, background, contract):
    return {
        'sample_id': sid,
        'comment': {'id': 'COMMENT', 'text': record['comment_text']},
        'source_context': {
            'thread_title': {'id': 'TITLE', 'text': record['thread_title'], 'role': 'Discussion framing, not verified event fact'} if flags['title'] else None,
            'quoted_reply': {'id': 'REPLY', 'text': record['quoted_visible_text'], 'role': 'Visible quoted statement, not verified fact'} if flags['reply'] else None,
        } if flags['title'] or flags['reply'] else None,
        'event_background': background if flags['event'] else [],
        'output_contract': contract,
        'instruction': INSTRUCTION,
    }

def blocks(payload):
    result = {'COMMENT': payload['comment']['text']}
    for item in (payload.get('source_context') or {}).values():
        if item:
            result[item['id']] = item['text']
    result.update({item['id']: item['text'] for item in payload['event_background']})
    return result

def check_response(pred, payload):
    validate_shape(pred)
    available = blocks(payload)
    citations = [e for c in pred['supported_claims'] for e in c['evidence']]
    mismatches = [{'claim_index': i, **e} for i, c in enumerate(pred['supported_claims'])
                  for e in c['evidence'] if e['input_id'] not in available or e['exact_quote'] not in available[e['input_id']]]
    issues = []
    if pred['supported_claims'] and not any(e['input_id'] == 'COMMENT' for e in citations):
        issues.append('no_comment_evidence_for_supported_reading')
    if any(not c['evidence'] for c in pred['supported_claims']):
        issues.append('claim_without_evidence')
    if (pred['social_action'] == 'undetermined' or pred['evidence_sufficiency'] == 'insufficient') and not pred['unresolved_information']:
        issues.append('uncertainty_without_specific_gap')
    missing = [b for b in pred['background_use'] if b not in available]
    return {'quote_match': not mismatches, 'quote_mismatches': mismatches,
            'background_ids_present': not missing, 'missing_background_ids': missing,
            'contract_issues': issues, 'citation_count': len(citations),
            'cited_input_ids': sorted({e['input_id'] for e in citations}), 'semantic_review': 'pending'}

def job_key(job):
    return f"{job['sample_id']}__{job['condition']}__r{job['repetition']}"

def source_material():
    _, selection = source.validate(True)
    selected = [s for s in selection['samples'] if s['context_kind'] == 'quoted_reply_and_thread_title']
    source.require(len(selected) == 35, 'Expected 35 source-complete quoted replies')
    raw = {r['record_id']: r for r in load(source.PRIVATE / 'records.json')['records']}
    for s in selected:
        source.require(raw[s['record_id']]['quoted_visible_text'], 'Missing captured reply')
    return selected, raw

def validate_pack(pack):
    selected, raw = source_material()
    source.require(pack['selection'] == selected, 'Source selection changed')
    source.require(pack['background'] == load(EXP / 'event_background.json')['facts'], 'Background changed')
    source.require(pack['contract'] == load(EXP / 'output_contract.json'), 'Contract changed')
    by_id = {s['sample_id']: raw[s['record_id']] for s in selected}
    seen = set()
    for packet in pack['inputs']:
        pair = (packet['sample_id'], packet['condition'])
        source.require(pair not in seen, 'Duplicate packet'); seen.add(pair)
        expected = build_input(pair[0], by_id[pair[0]], CONDITIONS[pair[1]], pack['background'], pack['contract'])
        source.require(packet['model_input'] == expected, 'Input differs from captured source or factor flags')
        source.require(packet['input_sha256'] == source.digest(expected), 'Input fingerprint changed')
    source.require(seen == set(itertools.product(by_id, CONDITIONS)), 'Incomplete factorial inputs')
    source.require(len(pack['repeated_ids']) == 10 and len(set(pack['repeated_ids'])) == 10, 'Repeat subset invalid')
    expected_jobs = {(sid, cond, rep) for sid, cond in seen for rep in ((1, 2) if sid in pack['repeated_ids'] else (1,))}
    actual = {(j['sample_id'], j['condition'], j['repetition']) for j in pack['run_plan']}
    source.require(actual == expected_jobs and len(pack['run_plan']) == 360, 'Frozen jobs changed')
    source.require(all(j['input_sha256'] == next(p['input_sha256'] for p in pack['inputs'] if (p['sample_id'], p['condition']) == (j['sample_id'], j['condition'])) for j in pack['run_plan']), 'Job/input mismatch')

def prepare():
    source.require(not (EXP / 'manifest.json').exists(), 'Already frozen: preparation refuses overwrite')
    selected, raw = source_material()
    background = load(EXP / 'event_background.json')['facts']
    contract = load(EXP / 'output_contract.json')
    rng = random.Random(SEED)
    repeated, groups = [], set()
    for cluster, count in [('HUPU-THREAD-01', 4), ('HUPU-THREAD-02', 2), ('HUPU-THREAD-03', 4)]:
        candidates = [s for s in selected if s['cluster_id'] == cluster]
        rng.shuffle(candidates)
        chosen = []
        for s in candidates:
            if s['anonymous_author_group'] not in groups:
                chosen.append(s['sample_id']); groups.add(s['anonymous_author_group'])
            if len(chosen) == count:
                break
        source.require(len(chosen) == count, 'Insufficient distinct visible profile groups')
        repeated.extend(chosen)
    packets = []
    for s in selected:
        for condition, flags in CONDITIONS.items():
            payload = build_input(s['sample_id'], raw[s['record_id']], flags, background, contract)
            packets.append({'sample_id': s['sample_id'], 'condition': condition, 'input_sha256': source.digest(payload), 'model_input': payload})
    jobs = [{'sample_id': p['sample_id'], 'condition': p['condition'], 'repetition': rep, 'input_sha256': p['input_sha256']}
            for p in packets for rep in ((1, 2) if p['sample_id'] in repeated else (1,))]
    rng.shuffle(jobs)
    jobs.sort(key=lambda j: not (j['sample_id'] in PILOT and j['repetition'] == 1))
    old_files = {p.name: source.file_digest(p) for p in (ROOT / 'data/restricted/context-run-20261010-v1.3/results').glob('*.json')}
    source.require(len(old_files) == 249, 'Previous completed outputs unavailable')
    pack = {'version': 'context-v1.4', 'selection': selected, 'background': background, 'contract': contract,
            'inputs': packets, 'repeated_ids': repeated, 'run_plan': jobs, 'seed': SEED, 'previous_results_sha256': old_files}
    validate_pack(pack)
    write(PRIVATE / 'prepared.json', pack, True)
    os.chmod(PRIVATE, 0o700)
    runtime_files = [EXP / 'annotation_system.md', EXP / 'output.schema.json', EXP / 'output_contract.json', EXP / 'event_background.json',
                     EXP / 'run_config.json', Path(__file__), ROOT / 'scripts/run_context_v13.py', ROOT / 'scripts/context_lab.py']
    manifest = {'version': 'context-v1.4', 'frozen_at': now(), 'sample_count': 35, 'main_jobs': 280, 'additional_repeat_jobs': 80,
                'planned_jobs': 360, 'pilot_ids': list(PILOT), 'pilot_main_jobs': 40, 'factors': CONDITIONS,
                'seed': SEED, 'repeat_sample_ids': repeated, 'repeat_rule': '4/2/4 thread-stratified random selection; at most one per observed profile group; no new output consulted.',
                'private_pack_sha256': source.file_digest(PRIVATE / 'prepared.json'), 'run_plan_sha256': source.digest(jobs),
                'runtime_files_sha256': {str(p.relative_to(ROOT)): source.file_digest(p) for p in runtime_files},
                'source_selection_sha256': source.file_digest(ROOT / 'data/public/context_selection.v1.3.json'),
                'previous_results_digest': source.digest(old_files),
                'packets': [{k: p[k] for k in ('sample_id', 'condition', 'input_sha256')} for p in packets],
                'limits': ['35 comments are not 280 independent people.', 'Retrospective EVENT statements can postdate comments.',
                           'No author intent or accuracy is established by source matching.', 'Provider snapshot and temperature are not exposed.']}
    write(EXP / 'manifest.json', manifest)
    return manifest

def frozen_pack():
    manifest = load(EXP / 'manifest.json')
    for name, sha in manifest['runtime_files_sha256'].items():
        source.require(source.file_digest(ROOT / name) == sha, 'Frozen runtime changed: ' + name)
    source.require(source.file_digest(PRIVATE / 'prepared.json') == manifest['private_pack_sha256'], 'Prepared inputs changed')
    pack = load(PRIVATE / 'prepared.json')
    validate_pack(pack)
    previous = ROOT / 'data/restricted/context-run-20261010-v1.3/results'
    source.require({p.name: source.file_digest(p) for p in previous.glob('*.json')} == pack['previous_results_sha256'], 'Previous outputs changed')
    return pack

def command():
    config = load(EXP / 'run_config.json')
    cmd = config['command_template'].copy()
    codex = os.environ.get('HANHONG_CODEX_BIN') or shutil.which('codex') or '/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex'
    source.require(Path(codex).is_file(), 'Codex CLI unavailable; install and authenticate it first')
    return [arg.replace('{codex}', codex).replace('{experiment}', str(EXP)) for arg in cmd], config

def run_one(job, packet, area=None):
    area = area or PRIVATE
    target = area / 'results' / (job_key(job) + '.json')
    previous = load(target) if target.exists() else None
    if previous and previous['execution_status'] == 'completed':
        source.require(previous['input_sha256'] == packet['input_sha256'], 'Cannot reuse output for changed input')
        return previous
    attempts = previous['attempts'].copy() if previous else []
    if len(attempts) >= 3:
        return previous
    cmd, config = command()
    for d in ('attempts', 'results', 'isolated'):
        (area / d).mkdir(parents=True, exist_ok=True); os.chmod(area / d, 0o700)
    request = json.dumps(packet['model_input'], ensure_ascii=False, separators=(',', ':'))
    for attempt in range(len(attempts) + 1, 4):
        stem = area / 'attempts' / f'{job_key(job)}__a{attempt}'
        answer, events_path, error_path = (stem.with_suffix(s) for s in ('.answer.json', '.events.jsonl', '.stderr.txt'))
        started, tick = now(), time.monotonic()
        proc, events, failure = None, [], None
        try:
            with events_path.open('wb') as out, error_path.open('wb') as err:
                os.chmod(events_path, 0o600); os.chmod(error_path, 0o600)
                proc = subprocess.Popen(cmd + ['--output-last-message', str(answer), '-'], stdin=subprocess.PIPE,
                                        stdout=out, stderr=err, cwd=area / 'isolated', start_new_session=True)
                proc.communicate(request.encode(), timeout=config['timeout_seconds'])
            source.require(proc.returncode == 0, 'Model transport exit code ' + str(proc.returncode))
            pred = load(answer); os.chmod(answer, 0o600); validate_shape(pred)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL); proc.wait(); failure = 'Transport timeout; partial event log retained'
        except Exception as exc:
            failure = type(exc).__name__ + ': ' + str(exc)[:200]
        finally:
            if proc and proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL); proc.wait()
        for line in events_path.read_text(errors='replace').splitlines():
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                pass
        activity = [e for e in events if e.get('type') in ('item.started', 'item.completed') and e.get('item', {}).get('type') not in ('agent_message', 'reasoning')]
        completed = next((e for e in events if e.get('type') == 'turn.completed'), None)
        thread = next((e.get('thread_id') for e in events if e.get('type') == 'thread.started'), None)
        if not failure and not completed:
            failure = 'Missing turn.completed event'
        if activity:
            failure = 'Unexpected tool activity; halt experiment'
        attempts.append({'attempt': attempt, 'started_at': started, 'completed_at': now(),
                         'duration_seconds': round(time.monotonic() - tick, 2), 'status': 'failed' if failure else 'completed',
                         'error': failure, 'thread_id': thread, 'usage': completed.get('usage') if completed else None,
                         'tool_activity_count': len(activity), 'event_log_sha256': source.file_digest(events_path)})
        row = {**job, 'input_sha256': packet['input_sha256'], 'execution_status': 'failed' if failure else 'completed',
               'request_sha256': source.digest(packet['model_input']), 'wire_request_sha256': __import__('hashlib').sha256(request.encode()).hexdigest(),
               'runtime_config_sha256': source.file_digest(EXP / 'run_config.json'), 'model_requested': config['model_requested'],
               'prediction': None if failure else pred, 'checks': None if failure else check_response(pred, packet['model_input']), 'attempts': attempts}
        write(target, row, True)
        if activity:
            raise RuntimeError(failure)
        if not failure:
            return row
    return previous if not attempts else row

def results():
    return {p.stem: load(p) for p in (PRIVATE / 'results').glob('*.json')}

def summarize(found):
    done = [r for r in found.values() if r['execution_status'] == 'completed']
    main = [r for r in done if r['repetition'] == 1]
    pilot = [r for r in main if r['sample_id'] in PILOT]
    usage = Counter()
    for row in found.values():
        for a in row['attempts']:
            usage.update({k: v for k, v in (a.get('usage') or {}).items() if isinstance(v, (int, float))})
    gate = len(pilot) == 40 and all(r['checks']['quote_match'] and r['checks']['background_ids_present'] and not r['checks']['contract_issues'] for r in pilot)
    return {'planned_jobs': 360, 'completed_jobs': len(done), 'completed_main_jobs': len(main),
            'completed_additional_repeats': len(done) - len(main), 'failed_jobs': sum(r['execution_status'] != 'completed' for r in found.values()),
            'attempts': sum(len(r['attempts']) for r in found.values()), 'failed_attempts': sum(a['status'] == 'failed' for r in found.values() for a in r['attempts']),
            'citation_count': sum(r['checks']['citation_count'] for r in done),
            'quote_mismatch_outputs': sum(not r['checks']['quote_match'] for r in done),
            'absent_background_outputs': sum(not r['checks']['background_ids_present'] for r in done),
            'contract_issue_outputs': sum(bool(r['checks']['contract_issues']) for r in done),
            'pilot_completed': len(pilot), 'pilot_technical_gate_passed': gate, 'usage': dict(usage),
            'semantic_review': 'not_completed', 'independent_human_reviewers': 0, 'updated_at': now()}

def save_summary(found):
    s = summarize(found)
    write(EXP / 'execution_summary.json', {'version': 'context-v1.4', 'status': 'completed' if s['completed_jobs'] == 360 else 'incomplete', 'summary': s})
    return s

def run_batch(pilot=False):
    pack = frozen_pack(); found = results(); _, config = command()
    source.require(pilot or summarize(found)['pilot_technical_gate_passed'], 'Pilot technical gate must pass before full execution')
    frozen = {(p['sample_id'], p['condition']): p for p in pack['inputs']}
    jobs = [j for j in pack['run_plan'] if not pilot or (j['sample_id'] in PILOT and j['repetition'] == 1)]
    pending = [j for j in jobs if found.get(job_key(j), {}).get('execution_status') != 'completed']
    print(f'Executing {len(pending)} missing jobs; {config["max_workers"]} workers. Raw logs remain private.', flush=True)
    save_summary(found)
    with concurrent.futures.ThreadPoolExecutor(max_workers=config['max_workers']) as pool:
        futures = [pool.submit(run_one, j, frozen[(j['sample_id'], j['condition'])]) for j in pending]
        for future in concurrent.futures.as_completed(futures):
            row = future.result(); found[job_key(row)] = row; s = save_summary(found)
            print(json.dumps({k: s[k] for k in ('completed_jobs', 'failed_jobs', 'quote_mismatch_outputs', 'contract_issue_outputs')}) , flush=True)
    return save_summary(found)

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'validate', 'status', 'pilot', 'run'))
    args = parser.parse_args()
    if args.action == 'prepare':
        result = prepare(); result = {k: result[k] for k in ('sample_count', 'planned_jobs', 'pilot_main_jobs', 'repeat_sample_ids')}
    elif args.action == 'validate':
        frozen_pack(); result = {'inputs': 280, 'jobs': 360, 'source_and_previous_results_unchanged': True}
    elif args.action == 'status':
        result = summarize(results())
    else:
        result = run_batch(pilot=args.action == 'pilot')
    print(json.dumps(result, ensure_ascii=False, indent=2))
