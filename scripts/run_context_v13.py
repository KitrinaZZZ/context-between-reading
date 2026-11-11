"""Execute the frozen 249-job context experiment. Defaults to a read-only status.

--run --pilot executes 15 MAIN jobs (five prespecified cases, three conditions).
--run executes remaining frozen jobs after the technical pilot gate passes.
Uses the previously authenticated official CLI; no credentials are read here.
Full inputs, outputs, events and errors remain in ignored private storage.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import random
import shutil
import subprocess
import time
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path

import context_lab as lab

ROOT=lab.ROOT
EXP=ROOT/'experiments/context-v1.3'
PRIVATE=ROOT/'data/restricted/context-run-20261010-v1.3'
MODEL='gpt-6.1-sol'
PILOT_IDS=['N002','N020','N028','N043','N049']
ACTIONS=['support_or_defense','criticism_or_refusal','boundary_distinction','explanation_or_question','other','undetermined']

def now():return datetime.now(timezone.utc).isoformat()
def sha(data):return hashlib.sha256(data).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def private_write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    os.chmod(tmp,0o600);tmp.replace(path)
def key(job):return f"{job['sample_id']}__{job['condition']}__r{job['repetition']}"
def setup():
    lab.validate(True)
    PRIVATE.mkdir(exist_ok=True);os.chmod(PRIVATE,0o700)
    for directory in ['isolated','attempts','results']:
        (PRIVATE/directory).mkdir(exist_ok=True);os.chmod(PRIVATE/directory,0o700)
    config=load(EXP/'run_config.v1.3.json')
    for filename,digest in config['frozen_runtime_sha256'].items():
        lab.require(lab.file_digest(EXP/filename)==digest,'Runtime file changed: '+filename)
    prepared=load(lab.PRIVATE/'prepared_inputs.json')
    cmd=config['command_template'].copy()
    cmd[0]=shutil.which('codex') or '/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex'
    lab.require(Path(cmd[0]).is_file(),'Authenticated official CLI is unavailable')
    for i,value in enumerate(cmd):
        if value.startswith('model_instructions_file='):
            cmd[i]='model_instructions_file="'+str(EXP/'annotation_system.v1.3.md')+'"'
    cmd[cmd.index('--output-schema')+1]=str(EXP/'output.schema.v1.3.json')
    return prepared,cmd,config

def validate_shape(pred):
    fields={'primary_reading','social_action','target','supported_claims','alternative_reading','unresolved_information','evidence_sufficiency','background_use'}
    lab.require(isinstance(pred,dict) and set(pred)==fields,'Unexpected output fields')
    for field,n,nullable in [('primary_reading',140,False),('target',80,True),('alternative_reading',140,True)]:
        v=pred[field];lab.require((nullable and v is None) or (isinstance(v,str) and 0<len(v)<=n),'Invalid '+field)
    lab.require(pred['social_action'] in ACTIONS,'Invalid action')
    lab.require(pred['evidence_sufficiency'] in ['insufficient','limited','adequate'],'Invalid support assessment')
    lab.require(isinstance(pred['unresolved_information'],list) and len(pred['unresolved_information'])<=3 and all(isinstance(s,str) and 0<len(s)<=100 for s in pred['unresolved_information']),'Invalid missing information')
    lab.require(isinstance(pred['background_use'],list) and len(pred['background_use'])<=3 and all(s in ['EVENT01','EVENT02','EVENT03'] for s in pred['background_use']),'Invalid background use')
    lab.require(isinstance(pred['supported_claims'],list) and len(pred['supported_claims'])<=3,'Invalid claims')
    for claim in pred['supported_claims']:
        lab.require(set(claim)=={'claim','evidence','support_level'} and isinstance(claim['claim'],str) and 0<len(claim['claim'])<=120,'Invalid claim')
        lab.require(claim['support_level'] in ['explicit','contextual_inference'],'Invalid inference level')
        lab.require(isinstance(claim['evidence'],list) and len(claim['evidence'])<=3,'Invalid claim evidence')
        for e in claim['evidence']:
            lab.require(set(e)=={'input_id','exact_quote'} and e['input_id'] in ['COMMENT','TITLE','REPLY','EVENT01','EVENT02','EVENT03'] and isinstance(e['exact_quote'],str) and 0<len(e['exact_quote'])<=100,'Invalid citation')

def evidence_blocks(payload):
    blocks={'COMMENT':payload['comment']['text']}
    local=payload['source_context']
    if local:
        blocks['TITLE']=local['thread_title']['text']
        if local['quoted_reply']:blocks['REPLY']=local['quoted_reply']['text']
    blocks.update({f['id']:f['text'] for f in payload['event_background']})
    return blocks

def checks(pred,payload):
    blocks=evidence_blocks(payload);citations=[e for c in pred['supported_claims'] for e in c['evidence']]
    failures=[{'claim_index':i,'input_id':e['input_id'],'exact_quote':e['exact_quote']} for i,c in enumerate(pred['supported_claims']) for e in c['evidence'] if e['input_id'] not in blocks or e['exact_quote'] not in blocks[e['input_id']]]
    bg=[b for b in pred['background_use'] if b not in blocks]
    issues=[]
    if pred['supported_claims'] and not any(e['input_id']=='COMMENT' for e in citations):issues.append('no_comment_evidence_for_supported_reading')
    if any(not c['evidence'] for c in pred['supported_claims']):issues.append('claim_without_evidence')
    if pred['evidence_sufficiency']=='insufficient' and not pred['unresolved_information']:issues.append('insufficient_without_specific_gap')
    if pred['social_action']=='undetermined' and not pred['unresolved_information']:issues.append('undetermined_without_specific_gap')
    return {'quote_match':not failures,'quote_mismatches':failures,'background_ids_present':not bg,'missing_background_ids':bg,'contract_issues':issues,'citation_count':len(citations),'cited_input_ids':sorted({e['input_id'] for e in citations}),'semantic_review':'pending'}

def run_one(job,packet,cmd,config):
    target=PRIVATE/'results'/(key(job)+'.json')
    previous=load(target) if target.exists() else None
    if previous and previous['execution_status']=='completed':
        lab.require(previous['input_sha256']==packet['input_sha256'],'Refuse reuse after input changed')
        validate_shape(previous['prediction']);return previous
    attempts=previous.get('attempts',[]).copy() if previous else []
    if len(attempts)>=3:return previous
    for attempt in range(len(attempts)+1,4):
        stem=PRIVATE/'attempts'/f'{key(job)}__a{attempt}'
        answer=stem.with_suffix('.answer.json');args=cmd+['--output-last-message',str(answer),'-']
        request=json.dumps(packet['model_input'],ensure_ascii=False,separators=(',',':'))
        start=now();tick=time.monotonic()
        try:
            response=subprocess.run(args,input=request,text=True,capture_output=True,cwd=PRIVATE/'isolated',timeout=240)
            for suffix,body in [('.events.jsonl',response.stdout),('.stderr.txt',response.stderr)]:
                f=stem.with_suffix(suffix);f.write_text(body);os.chmod(f,0o600)
            if answer.exists():os.chmod(answer,0o600)
            events=[json.loads(s) for s in response.stdout.splitlines() if s.startswith('{')]
            activity=[e for e in events if e.get('type')=='item.completed' and e.get('item',{}).get('type') not in ['agent_message','reasoning']]
            if activity:
                raise RuntimeError('Unexpected tool activity; requires execution audit')
            lab.require(response.returncode==0 and any(e.get('type')=='turn.completed' for e in events),'Model transport did not complete')
            pred=load(answer);validate_shape(pred)
            usage=next((e.get('usage') for e in events if e.get('type')=='turn.completed'),None)
            thread=next((e.get('thread_id') for e in events if e.get('type')=='thread.started'),None)
            attempts.append({'attempt':attempt,'started_at':start,'completed_at':now(),'duration_seconds':round(time.monotonic()-tick,2),'status':'completed','tool_calls':0,'thread_id':thread,'usage':usage})
            row={'execution_status':'completed','sample_id':job['sample_id'],'condition':job['condition'],'repetition':job['repetition'],'model_requested':MODEL,'model_snapshot':None,'input_sha256':packet['input_sha256'],'request_sha256':sha(request.encode()),'runtime_config_sha256':lab.file_digest(EXP/'run_config.v1.3.json'),'prediction':pred,'checks':checks(pred,packet['model_input']),'attempts':attempts}
            private_write(target,row);return row
        except Exception as exc:
            # Preserve transport failures; never retry an interpretation or citation disagreement.
            attempts.append({'attempt':attempt,'started_at':start,'completed_at':now(),'duration_seconds':round(time.monotonic()-tick,2),'status':'failed','error_type':type(exc).__name__,'error':str(exc)[:250]})
            row={'execution_status':'failed','sample_id':job['sample_id'],'condition':job['condition'],'repetition':job['repetition'],'input_sha256':packet['input_sha256'],'prediction':None,'attempts':attempts}
            private_write(target,row)
            if 'Unexpected tool activity' in str(exc):raise
    return row

def results():
    return {p.stem:load(p) for p in (PRIVATE/'results').glob('*.json')} if (PRIVATE/'results').exists() else {}

def summarize(found,prepared):
    done=[r for r in found.values() if r['execution_status']=='completed']
    main=[r for r in done if r['repetition']==1]
    usage=Counter()
    for r in found.values():
        for attempt in r['attempts']:
            for k,v in (attempt.get('usage') or {}).items():
                if isinstance(v,(int,float)):usage[k]+=v
    by_case={}
    for r in main:by_case.setdefault(r['sample_id'],{})[r['condition']]=r
    complete={k:v for k,v in by_case.items() if len(v)==3}
    repeated_ids={s['sample_id'] for s in prepared['researcher_mapping_not_model_input'] if s['replication_selected']}
    repeat_complete=0;unstable_pairs=0;repeat_pairs=0
    for sid in repeated_ids:
        case_complete=True
        for condition in lab.CONDITIONS:
            rows=[found.get(key({'sample_id':sid,'condition':condition,'repetition':i})) for i in (1,2,3)]
            if all(r and r['execution_status']=='completed' for r in rows):
                repeat_pairs+=1;unstable_pairs+=len({r['prediction']['social_action'] for r in rows})>1
            else:case_complete=False
        repeat_complete+=case_complete
    s={'planned_jobs':len(prepared['run_plan']),'completed_jobs':len(done),'failed_jobs':sum(r['execution_status']=='failed' for r in found.values()),'completed_main_jobs':len(main),'completed_additional_repetitions':len(done)-len(main),'complete_three_condition_samples':len(complete),'action_changed_samples':sum(len({r['prediction']['social_action'] for r in v.values()})>1 for v in complete.values()),'evidence_sufficiency_changed_samples':sum(len({r['prediction']['evidence_sufficiency'] for r in v.values()})>1 for v in complete.values()),'quote_match_pass_jobs':sum(r['checks']['quote_match'] for r in done),'quote_match_fail_jobs':sum(not r['checks']['quote_match'] for r in done),'background_id_fail_jobs':sum(not r['checks']['background_ids_present'] for r in done),'contract_issue_jobs':sum(bool(r['checks']['contract_issues']) for r in done),'citation_count':sum(r['checks']['citation_count'] for r in done),'completed_repetition_samples':repeat_complete,'complete_sample_condition_repetition_groups':repeat_pairs,'action_unstable_repetition_groups':unstable_pairs,'actual_attempts':sum(len(r['attempts']) for r in found.values()),'failed_attempts':sum(a['status']=='failed' for r in found.values() for a in r['attempts']),'recorded_usage':dict(usage),'semantic_review_status':'pending','updated_at':now()}
    pilot=[r for r in main if r['sample_id'] in PILOT_IDS]
    gate={'prespecified_sample_ids':PILOT_IDS,'planned_main_jobs':15,'completed':len(pilot),'shape_check_pass':len(pilot)==15,'quote_check_pass':len(pilot)==15 and all(r['checks']['quote_match'] for r in pilot),'background_check_pass':len(pilot)==15 and all(r['checks']['background_ids_present'] for r in pilot),'contract_check_pass':len(pilot)==15 and all(not r['checks']['contract_issues'] for r in pilot),'semantic_correctness_claimed':False}
    gate['technical_gate_passed']=all(gate[k] for k in ['shape_check_pass','quote_check_pass','background_check_pass','contract_check_pass'])
    s['pilot_gate']=gate
    return s

def save_summary(found,prepared):
    s=summarize(found,prepared)
    status='completed' if s['completed_jobs']==s['planned_jobs'] else 'incomplete'
    public={'version':'context-v1.3','status':status,'summary':s,'note':'Aggregate counts only. No independent gold labels or accuracy estimate. Exact citation matching is not semantic validity. Full source text and outputs remain private.'}
    (EXP/'execution_summary.v1.3.json').write_text(json.dumps(public,ensure_ascii=False,indent=2)+'\n')
    private_write(PRIVATE/'execution_summary.json',public)
    return s

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',action='store_true');parser.add_argument('--pilot',action='store_true')
    args=parser.parse_args()
    prepared=load(lab.PRIVATE/'prepared_inputs.json')
    found=results()
    if not args.run:
        print(json.dumps(summarize(found,prepared),ensure_ascii=False,indent=2));return
    prepared,cmd,config=setup()
    frozen={(p['sample_id'],p['condition']):p for p in prepared['inputs']}
    if not args.pilot:
        lab.require(summarize(found,prepared)['pilot_gate']['technical_gate_passed'],'Complete and audit the 15-job pilot before full execution')
    jobs=[j for j in prepared['run_plan'] if not args.pilot or (j['sample_id'] in PILOT_IDS and j['repetition']==1)]
    pending=[j for j in jobs if found.get(key(j),{}).get('execution_status')!='completed']
    print(f'Executing {len(pending)} missing jobs; 4 workers; fixed inputs; fresh contexts; no tools.',flush=True)
    save_summary(found,prepared)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures={pool.submit(run_one,j,frozen[(j['sample_id'],j['condition'])],cmd,config):j for j in pending}
        for future in concurrent.futures.as_completed(futures):
            row=future.result();found[key(row)]=row;s=save_summary(found,prepared)
            if s['completed_jobs']%5==0 or row['execution_status']=='failed':
                print(json.dumps({k:s[k] for k in ['completed_jobs','completed_main_jobs','completed_additional_repetitions','failed_jobs','quote_match_fail_jobs','contract_issue_jobs']},ensure_ascii=False),flush=True)
    print(json.dumps({'final':save_summary(found,prepared)},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
