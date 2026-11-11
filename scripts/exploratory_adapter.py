"""One-attempt English visitor inference, separate from formal Chinese jobs.

Shares the frozen CLI command builder and evidence-block mapping. English string limits use a separate visitor schema and validator.
The language instruction and scope differ and are recorded explicitly.
"""
import os
import signal
import subprocess
import time
import factor_lab as lab

def visitor_contract():
    contract = lab.load(lab.EXP / 'output_contract.json')
    contract['language'] = 'English exploratory output; not included in the formal Chinese study'
    return contract

def validate_runtime():
    manifest = lab.load(lab.EXP / 'manifest.json')
    for name, sha in manifest['runtime_files_sha256'].items():
        lab.source.require(lab.source.file_digest(lab.ROOT / name) == sha, 'Frozen runtime changed: ' + name)

def validate_node(value, schema):
    types = schema['type'] if isinstance(schema['type'], list) else [schema['type']]
    kind = 'null' if value is None else 'object' if isinstance(value, dict) else 'array' if isinstance(value, list) else 'string' if isinstance(value, str) else 'unsupported'
    lab.source.require(kind in types, 'Visitor output type mismatch')
    if 'enum' in schema: lab.source.require(value in schema['enum'], 'Invalid visitor enum')
    if kind == 'object':
        lab.source.require(set(value) == set(schema['required']), 'Unexpected visitor fields')
        for k, v in value.items(): validate_node(v, schema['properties'][k])
    elif kind == 'array':
        lab.source.require(len(value) <= schema.get('maxItems', 999), 'Visitor array too long')
        for v in value: validate_node(v, schema['items'])
    elif kind == 'string':
        lab.source.require(schema.get('minLength', 0) <= len(value) <= schema.get('maxLength', 9999), 'Visitor string length mismatch')

def check_visitor(pred, payload):
    validate_node(pred, lab.load(lab.EXP / 'visitor_output.schema.json'))
    available = lab.blocks(payload)
    citations = [e for c in pred['supported_claims'] for e in c['evidence']]
    mismatches = [{'claim_index': i, **e} for i, c in enumerate(pred['supported_claims']) for e in c['evidence'] if e['input_id'] not in available or e['exact_quote'] not in available[e['input_id']]]
    missing = [b for b in pred['background_use'] if b not in available]
    issues = []
    if pred['supported_claims'] and not any(e['input_id'] == 'COMMENT' for e in citations): issues.append('no_comment_evidence_for_supported_reading')
    if any(not c['evidence'] for c in pred['supported_claims']): issues.append('claim_without_evidence')
    if (pred['social_action'] == 'undetermined' or pred['evidence_sufficiency'] == 'insufficient') and not pred['unresolved_information']: issues.append('uncertainty_without_specific_gap')
    return {'quote_match': not mismatches, 'quote_mismatches': mismatches, 'background_ids_present': not missing, 'missing_background_ids': missing, 'contract_issues': issues, 'citation_count': len(citations), 'cited_input_ids': sorted({e['input_id'] for e in citations}), 'semantic_review': 'pending'}

def execute(packet, area):
    cmd, config = lab.command()
    for i, arg in enumerate(cmd):
        if arg.startswith('model_instructions_file='):
            cmd[i] = 'model_instructions_file="' + str(lab.EXP / 'visitor_system.md') + '"'
    cmd[cmd.index('--output-schema') + 1] = str(lab.EXP / 'visitor_output.schema.json')
    area.mkdir(parents=True, exist_ok=True); os.chmod(area, 0o700)
    answer, events_path, error_path = (area / name for name in ('answer.json', 'events.jsonl', 'stderr.txt'))
    started, tick = lab.now(), time.monotonic()
    request = lab.json.dumps(packet['model_input'], ensure_ascii=False, separators=(',', ':'))
    process, error, prediction, events = None, None, None, []
    try:
        with events_path.open('wb') as out, error_path.open('wb') as err:
            os.chmod(events_path, 0o600); os.chmod(error_path, 0o600)
            process = subprocess.Popen(cmd + ['--output-last-message', str(answer), '-'], stdin=subprocess.PIPE,
                                       stdout=out, stderr=err, cwd=area, start_new_session=True)
            process.communicate(request.encode(), timeout=config['timeout_seconds'])
        lab.source.require(process.returncode == 0, 'Model transport did not complete')
        prediction = lab.load(answer); os.chmod(answer, 0o600); validate_node(prediction, lab.load(lab.EXP / 'visitor_output.schema.json'))
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL); process.wait(); error = 'Timeout; partial logs preserved'
    except Exception as exc:
        error = type(exc).__name__ + ': ' + str(exc)[:200]
    finally:
        if process and process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL); process.wait()
    for line in events_path.read_text(errors='replace').splitlines():
        try: events.append(lab.json.loads(line))
        except lab.json.JSONDecodeError: pass
    activity = [e for e in events if e.get('type') in ('item.started', 'item.completed') and e.get('item', {}).get('type') not in ('agent_message', 'reasoning')]
    completed = next((e for e in events if e.get('type') == 'turn.completed'), None)
    if activity or not completed:
        error = 'Unexpected tool activity' if activity else 'Missing completion event'
    row = {'scope': 'exploratory_not_formal', 'language': 'English', 'execution_status': 'failed' if error else 'completed',
           'input_sha256': packet['input_sha256'], 'model_requested': config['model_requested'],
           'visitor_schema_sha256': lab.source.file_digest(lab.EXP / 'visitor_output.schema.json'),
           'visitor_system_sha256': lab.source.file_digest(lab.EXP / 'visitor_system.md'),
           'prediction': None if error else prediction, 'checks': None if error else check_visitor(prediction, packet['model_input']),
           'attempts': [{'started_at': started, 'completed_at': lab.now(), 'duration_seconds': round(time.monotonic() - tick, 2),
                         'error': error, 'tool_activity_count': len(activity), 'usage': completed.get('usage') if completed else None,
                         'thread_id': next((e.get('thread_id') for e in events if e.get('type') == 'thread.started'), None),
                         'event_log_sha256': lab.source.file_digest(events_path)}]}
    lab.write(area / 'result.json', row, True)
    return row
