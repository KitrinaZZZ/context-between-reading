"""Editable context-graph inference. Separate from the frozen formal experiment.
Only source material is editable. The interpretation rules and model stay fixed.
"""
import copy,json,os,re,signal,subprocess,time
from pathlib import Path
import factor_lab as lab
from exploratory_adapter import validate_node,validate_runtime,visitor_contract
PROTOCOL='context-patch-v1'
SYSTEM=Path(__file__).with_name('context_patch_system.md')
ROLES={'title':'Discussion title; attributed framing, not verified event fact.','reply':'Quoted message; attributed speech, not a verified event.','background':'Attributed background; may postdate the comment.','note':'Additional context material; not independently verified.'}

def make_packet(data):
    if not isinstance(data,dict) or set(data)!={'comment','contexts','branch_id','revision'}:raise ValueError('Use comment, contexts, branch_id and revision only.')
    text=data['comment'];contexts=data['contexts']
    if not isinstance(text,str) or not text.strip() or len(text)>4000:raise ValueError('Comment must contain 1–4,000 characters.')
    if not isinstance(contexts,list) or len(contexts)>20:raise ValueError('At most 20 context blocks per run.')
    if not isinstance(data['branch_id'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',data['branch_id']):raise ValueError('Invalid branch ID.')
    if not isinstance(data['revision'],str) or not re.fullmatch(r'[a-f0-9]{64}',data['revision']):raise ValueError('Invalid input revision.')
    source={};total=len(text)
    for ctx in contexts:
        if not isinstance(ctx,dict) or set(ctx)!={'id','text','kind'}:raise ValueError('Each context needs id, text and kind.')
        key=ctx['id'];value=ctx['text'];kind=ctx['kind']
        if not isinstance(key,str) or not re.fullmatch(r'[A-Z][A-Z0-9_]{0,47}',key) or key=='COMMENT' or key in source:raise ValueError('Context IDs must be unique.')
        if not isinstance(value,str) or not value.strip() or len(value)>4000:raise ValueError('Connected context must contain 1–4,000 characters.')
        if not isinstance(kind,str) or kind not in ROLES:raise ValueError('Invalid context kind.')
        total+=len(value);source[key]={'id':key,'text':value,'role':ROLES[kind]}
    if total>20000:raise ValueError('The connected input exceeds 20,000 characters.')
    contract=visitor_contract();contract['version']=PROTOCOL;contract['required_fields']['background_use']='Array of supplied context block IDs actually used; [] if none';contract['semantic_review_status']='New exploratory response; not independently reviewed.'
    payload={'sample_id':'EXPLORATORY_PATCH','comment':{'id':'COMMENT','text':text},'source_context':source or None,'event_background':[],'output_contract':contract,'instruction':lab.INSTRUCTION.replace('in Chinese','in English')}
    schema=copy.deepcopy(lab.load(lab.EXP/'visitor_output.schema.json'))
    evidence=schema['properties']['supported_claims']['items']['properties']['evidence']['items']['properties']['input_id']
    evidence['enum']=['COMMENT',*source]
    schema['properties']['background_use']['items']['enum']=list(source) or ['COMMENT']
    schema['properties']['background_use']['maxItems']=min(20,len(source))
    return {'scope':'exploratory_not_formal','protocol':PROTOCOL,'branch_id':data['branch_id'],'client_revision':data['revision'],'model_input':payload,'input_sha256':lab.source.digest(payload),'schema':schema}

def check_response(pred,payload,schema):
    validate_node(pred,schema);available=lab.blocks(payload)
    citations=[e for c in pred['supported_claims'] for e in c['evidence']]
    mismatches=[e for e in citations if e['input_id'] not in available or e['exact_quote'] not in available[e['input_id']]]
    issues=[]
    if pred['supported_claims'] and not any(e['input_id']=='COMMENT' for e in citations):issues.append('No comment citation for supported interpretation')
    if any(not c['evidence'] for c in pred['supported_claims']):issues.append('Claim without evidence')
    return {'quote_match':not mismatches,'quote_mismatches':mismatches,'citation_count':len(citations),'cited_input_ids':sorted({e['input_id'] for e in citations}),'context_use_valid':all(k in available and k!='COMMENT' for k in pred['background_use']),'contract_issues':issues,'semantic_review':'pending'}

def execute(packet,area):
    validate_runtime();area.mkdir(parents=True,exist_ok=True);area.chmod(0o700)
    schema_file=area/'output.schema.json';lab.write(schema_file,packet['schema'],True)
    cmd,config=lab.command()
    for i,a in enumerate(cmd):
        if a.startswith('model_instructions_file='):cmd[i]='model_instructions_file="'+str(SYSTEM)+'"'
    cmd[cmd.index('--output-schema')+1]=str(schema_file)
    answer=area/'answer.json';eventfile=area/'events.jsonl';errorfile=area/'stderr.txt'
    started=lab.now();tick=time.monotonic();process=None;error=None;pred=None
    lab.write(area/'input.json',{k:v for k,v in packet.items() if k!='schema'},True)
    try:
        with eventfile.open('wb') as out,errorfile.open('wb') as err:
            eventfile.chmod(0o600);errorfile.chmod(0o600)
            process=subprocess.Popen(cmd+['--output-last-message',str(answer),'-'],stdin=subprocess.PIPE,stdout=out,stderr=err,cwd=area,start_new_session=True)
            process.communicate(json.dumps(packet['model_input'],ensure_ascii=False,separators=(',',':')).encode(),timeout=config['timeout_seconds'])
        if process.returncode:raise RuntimeError('Model transport did not complete')
        pred=lab.load(answer);answer.chmod(0o600);validate_node(pred,packet['schema'])
    except subprocess.TimeoutExpired:
        if process:os.killpg(process.pid,signal.SIGKILL);process.wait()
        error='Model timeout; attempt retained.'
    except Exception as exc:error=type(exc).__name__+': '+str(exc)[:180]
    finally:
        if process and process.poll() is None:os.killpg(process.pid,signal.SIGKILL);process.wait()
    events=[]
    if eventfile.exists():
        for line in eventfile.read_text(errors='replace').splitlines():
            try:events.append(json.loads(line))
            except json.JSONDecodeError:pass
    activity=[e for e in events if e.get('type') in ('item.started','item.completed') and e.get('item',{}).get('type') not in ('agent_message','reasoning')]
    completed=next((e for e in events if e.get('type')=='turn.completed'),None)
    if activity or not completed:error='Unexpected tool activity' if activity else error or 'Missing model completion event'
    row={'scope':'exploratory_not_formal','protocol':PROTOCOL,'language':'English','branch_id':packet['branch_id'],'client_revision':packet['client_revision'],'input_sha256':packet['input_sha256'],'execution_status':'failed' if error else 'completed','model_requested':config['model_requested'],'system_sha256':lab.source.file_digest(SYSTEM),'schema_sha256':lab.source.file_digest(schema_file),'prediction':None if error else pred,'checks':None if error else check_response(pred,packet['model_input'],packet['schema']),'attempts':[{'started_at':started,'completed_at':lab.now(),'duration_seconds':round(time.monotonic()-tick,2),'error':error,'tool_activity_count':len(activity),'usage':completed.get('usage') if completed else None,'event_log_sha256':lab.source.file_digest(eventfile) if eventfile.exists() else None}]}
    lab.write(area/'result.json',row,True);return row
