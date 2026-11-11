"""Source-grounded context lab v1.3. Standard-library only; never calls a model.

Run from anywhere: python3 scripts/context_lab.py summary|validate|prepare|inspect.
Raw inputs stay in ignored local storage. `inspect --private` explicitly prints
one private source record. The public ledger never carries commenter text/URLs.
"""
import argparse
import hashlib
import json
import os
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / 'data/restricted/context-collection-20261010-v1.3'
EXP = ROOT / 'experiments/context-v1.3'
CONDITIONS = ('text_only', 'source_context', 'source_context_and_event_background')

def load(path):
    return json.loads(path.read_text(encoding='utf-8'))

def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()

def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def normalize(text):
    return ''.join(text.split())

def gates(record, parents):
    result = []
    if not record['retained']:
        result.append('not_retained_in_main_material_bank')
    if record['unit_type'] != 'thread_reply':
        result.append('supplementary_post_not_comment')
    if not record['comment_text']:
        result.append('no_visible_comment_text')
    quote = record['quoted_visible_text']
    if record.get('quote_deleted_or_hidden') or (quote and '引用内容由于违规已被删除' in quote):
        result.append('quoted_source_deleted_or_hidden')
    if record['comment_images'] or record['quote_images'] or any(p['comment_images'] for p in parents):
        result.append('image_role_not_reviewed')
    if record['quote_may_be_collapsed'] and not parents:
        result.append('quote_completeness_not_verified')
    if record['unit_type'] == 'thread_reply' and not record['thread_title']:
        result.append('thread_title_not_captured')
    return result

def validate(check_private=False):
    ledger = load(ROOT / 'data/public/context_collection.v1.3.json')
    selected = load(ROOT / 'data/public/context_selection.v1.3.json')
    manifest = load(EXP / 'collection_manifest.v1.3.json')
    rows = ledger['records']; ids = [r['record_id'] for r in rows]
    require(len(set(ids)) == len(ids), 'Duplicate record IDs')
    require(file_digest(ROOT / 'data/public/context_collection.v1.3.json') == manifest['collection_metadata_sha256'], 'Collection digest changed')
    require(file_digest(ROOT / 'data/public/context_selection.v1.3.json') == manifest['selection_metadata_sha256'], 'Selection digest changed')
    require(ledger['summary'] == manifest['summary'], 'Summary mismatch')
    for path, sha in manifest['baseline_sha256'].items():
        require(file_digest(ROOT / path) == sha, 'Executed baseline changed: ' + path)
    forbidden = {'comment_text', 'quoted_visible_text', 'thread_title', 'source_url', 'author', 'username', 'avatar', 'outputs', 'prediction'}
    for r in rows:
        require(not forbidden.intersection(r), 'Restricted field in public ledger')
        require('https://' not in json.dumps(r) and 'http://' not in json.dumps(r), 'Direct comment URL in public ledger')
        require(r['model_run_status'] == 'not_run', 'New model result incorrectly claimed')
        require(r['formal_sample_selected'] == (not r['selection_gate']), 'Eligibility mismatch')
        require(not r['formal_sample_selected'] or r['retained'], 'Selected excluded row')
    retained = [r for r in rows if r['retained']]
    eligible = [r for r in rows if r['formal_sample_selected']]
    actual = {'viewed_records': len(rows), 'retained_material_records': len(retained),
              'held_out_records': len(rows)-len(retained),
              'retained_thread_replies': sum(r['unit_type']=='thread_reply' for r in retained),
              'retained_supplementary_posts': sum(r['unit_type']=='reaction_post' for r in retained),
              'retained_discussion_threads': len({r['cluster_id'] for r in retained if r['unit_type']=='thread_reply'}),
              'selected_comment_samples': len(eligible),
              'selected_context_kinds': dict(Counter(r['context_kind'] for r in eligible)),
              'selected_by_thread': dict(Counter(r['cluster_id'] for r in eligible)),
              'selected_visible_profile_groups': len({r['anonymous_author_group'] for r in eligible if r['anonymous_author_group']}),
              'retained_visible_profile_groups': len({r['anonymous_author_group'] for r in retained if r['anonymous_author_group']}),
              'selected_missing_author_group': sum(not r['anonymous_author_group'] for r in eligible),
              'unique_input_packets': len(eligible)*3, 'planned_main_runs': len(eligible)*3,
              'replication_subset_samples':sum(r['replication_selected'] for r in selected['samples']),
              'planned_additional_replication_runs':sum(r['replication_selected'] for r in selected['samples'])*6,
              'planned_total_runs':len(eligible)*3+sum(r['replication_selected'] for r in selected['samples'])*6}
    require(all(ledger['summary'][k]==v for k,v in actual.items()), 'Count mismatch')
    require(ledger['summary']['new_model_calls']==0, 'Preparation cannot claim model calls')
    require({r['record_id'] for r in selected['samples']}=={r['record_id'] for r in eligible}, 'Selected IDs mismatch')
    require(len(selected['samples'])==len(eligible), 'Duplicate selected samples')
    if check_private:
        raw = load(PRIVATE / 'records.json')['records']
        by_id = {r['record_id']:r for r in raw}
        require(set(by_id)==set(ids), 'Private/public ID mismatch')
        parents = {}
        for r in raw:
            if r['comment_text']:
                parents.setdefault((r['cluster_id'], normalize(r['comment_text'])), []).append(r)
        for row in rows:
            r=by_id[row['record_id']]; q=r['quoted_visible_text']
            matches=parents.get((r['cluster_id'], normalize(q)), []) if q else []
            require(hashlib.sha256(r['comment_text'].encode()).hexdigest()==row['comment_sha256'], 'Body digest mismatch')
            require((hashlib.sha256(q.encode()).hexdigest() if q else None)==row['quote_sha256'], 'Quote digest mismatch')
            require(len(r['comment_text'])==row['comment_character_count'], 'Body length mismatch')
            require((matches[0]['record_id'] if matches else None)==row['captured_parent_match_id'], 'Parent match mismatch')
            require(gates(r,matches)==row['selection_gate'], 'Source-completeness gates mismatch')
        captures=load(PRIVATE/'captured_pages.json')
        captured=[r for p in captures['previous_pages']+captures['additional_pages'] for r in p['records']]
        captured_by_url={r['source_url']:r for r in captured}
        require(len(captured_by_url)==208, 'Unexpected reply capture count')
        for r in raw:
            if r['unit_type']=='thread_reply':
                original=captured_by_url[r['source_url']]
                for field in ('comment_text','quoted_visible_text','floor','published_visible','comment_images','quote_images','quote_may_be_collapsed'):
                    require(original[field]==r[field], 'Capture modified: '+field)
        duplicates=Counter(normalize(r['comment_text']) for r in raw if r['comment_text'])
        require(sum(n>1 for n in duplicates.values())==ledger['summary']['exact_nonempty_normalized_duplicate_groups_viewed'], 'Duplicate count mismatch')
        evidence=load(PRIVATE/'evidence/index.json')
        require(len(evidence)==ledger['summary']['source_screenshots_preserved'], 'Screenshot count mismatch')
        for entry in evidence:
            require(file_digest(PRIVATE/'evidence'/entry['file'])==entry['sha256'], 'Screenshot digest mismatch')
    prepared=PRIVATE/'prepared_inputs.json'
    if check_private and prepared.exists():
        contents=load(prepared)
        check_inputs(contents, selected, by_id)
        if (EXP/'preparation_manifest.v1.3.json').exists():
            frozen=load(EXP/'preparation_manifest.v1.3.json')
            require(file_digest(prepared)==frozen['private_input_pack_sha256'], 'Prepared pack changed after freezing')
            require(digest(contents['run_plan'])==frozen['run_plan_sha256'], 'Run order changed')
            require([{'sample_id':p['sample_id'],'condition':p['condition'],'input_sha256':p['input_sha256']} for p in contents['inputs']]==frozen['packet_fingerprints'], 'Public/private packet fingerprints differ')
    if (EXP/'preparation_manifest.v1.3.json').exists():
        frozen=load(EXP/'preparation_manifest.v1.3.json')
        require(file_digest(EXP/'event_background.v1.3.json')==frozen['background_file_sha256'], 'Event background changed after freezing')
        require(file_digest(EXP/'output_contract.v1.3.json')==frozen['output_contract_file_sha256'], 'Output contract changed after freezing')
    return ledger, selected

def check_inputs(prepared, selected, raw=None):
    require(prepared['status']=='prepared_not_run' and prepared['model_calls']==0, 'Inputs must be unexecuted')
    require(digest(prepared['event_background'])==prepared['background_sha256'], 'Event background digest mismatch')
    require(digest(prepared['output_contract'])==prepared['output_contract_sha256'], 'Output contract digest mismatch')
    require(prepared['event_background']==load(EXP/'event_background.v1.3.json')['facts'], 'Background differs from source-attributed version')
    require(prepared['output_contract']==load(EXP/'output_contract.v1.3.json'), 'Output contract differs from protocol')
    packets=prepared['inputs']; grouped={}
    require(len(packets)==len(selected['samples'])*3, 'Packet count mismatch')
    for packet in packets:
        require(packet['input_sha256']==digest(packet['model_input']), 'Input digest mismatch')
        require(packet['model_input']['output_contract']==prepared['output_contract'], 'Output contract differs between packets')
        grouped.setdefault(packet['sample_id'],{})[packet['condition']]=packet['model_input']
    require(set(grouped)=={r['sample_id'] for r in selected['samples']}, 'Packet sample mismatch')
    mapping={s['sample_id']:s for s in selected['samples']}
    if raw:
        for sample_id, versions in grouped.items():
            r=raw[mapping[sample_id]['record_id']]
            for condition,payload in versions.items():
                require(payload['comment']=={'id':'COMMENT','text':r['comment_text']}, 'Prepared comment is not the captured source')
                if condition!='text_only':
                    require(payload['source_context']['thread_title']['text']==r['thread_title'], 'Prepared title differs from captured source')
                    expected={'id':'REPLY','text':r['quoted_visible_text'],'role':'Visible quoted statement, not verified fact'} if r['quoted_visible_text'] else None
                    require(payload['source_context']['quoted_reply']==expected, 'Prepared reply differs from visible source quote')
    for versions in grouped.values():
        require(set(versions)==set(CONDITIONS), 'Missing input condition')
        require(len({p['comment']['text'] for p in versions.values()})==1, 'Comment changed across conditions')
        require(versions['text_only']['source_context'] is None and versions['text_only']['event_background']==[], 'Context leaked into text-only input')
        require(versions['source_context']['event_background']==[], 'Event background leaked into local condition')
        require(versions['source_context']['source_context']==versions[CONDITIONS[2]]['source_context'], 'Local context changed between conditions')
        require(versions[CONDITIONS[2]]['event_background']==prepared['event_background'], 'Background differs across samples')
    jobs=prepared['run_plan']
    repeated={s['sample_id'] for s in selected['samples'] if s['replication_selected']}
    expected={(p['sample_id'],p['condition'],rep) for p in packets for rep in ((1,2,3) if p['sample_id'] in repeated else (1,))}
    require({(j['sample_id'],j['condition'],j['repetition']) for j in jobs}==expected and len(jobs)==len(expected), 'Run plan repetition mismatch')

def write_private(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    os.chmod(path,0o600)

def prepare():
    ledger, selected=validate(check_private=True)
    raw={r['record_id']:r for r in load(PRIVATE/'records.json')['records']}
    background=load(EXP/'event_background.v1.3.json')
    contract=load(EXP/'output_contract.v1.3.json')
    packets=[]
    for sample in selected['samples']:
        r=raw[sample['record_id']]
        local={'thread_title':{'id':'TITLE','text':r['thread_title'],'role':'Discussion framing, not verified event fact'},
               'quoted_reply':{'id':'REPLY','text':r['quoted_visible_text'],'role':'Visible quoted statement, not verified fact'} if r['quoted_visible_text'] else None,
               'completeness':'Only the captured title and visible quote are supplied; the full thread is not supplied.'}
        for condition in CONDITIONS:
            payload={'sample_id':sample['sample_id'],'comment':{'id':'COMMENT','text':r['comment_text']},
                     'source_context':None if condition=='text_only' else local,
                     'event_background':background['facts'] if condition==CONDITIONS[2] else [],
                     'output_contract':contract,
                     'instruction':'Interpret only the supplied text. Separate explicit meaning from plausible inference. Background statements may postdate the comment: do not attribute later knowledge to the commenter. Treat quoted claims and thread titles as attributed discussion, not established facts. Return the fixed output contract in Chinese; English reading copies will be derived separately.'}
            packets.append({'sample_id':sample['sample_id'],'condition':condition,'model_input':payload,'input_sha256':digest(payload),'status':'prepared_not_run'})
    repeated={s['sample_id'] for s in selected['samples'] if s['replication_selected']}
    jobs=[{'sample_id':p['sample_id'],'condition':p['condition'],'repetition':rep,'input_sha256':p['input_sha256'],'session':'fresh_independent_context','status':'not_run'} for p in packets for rep in ((1,2,3) if p['sample_id'] in repeated else (1,))]
    random.Random(20261010).shuffle(jobs)
    result={'version':'context-v1.3-preparation','status':'prepared_not_run','model_calls':0,'event_background':background['facts'],'background_sha256':digest(background['facts']),'output_contract':contract,'output_contract_sha256':digest(contract),'inputs':packets,'run_plan':jobs,'plan_seed':20261010,'researcher_mapping_not_model_input':selected['samples']}
    check_inputs(result,selected,raw)
    write_private(PRIVATE/'prepared_inputs.json',result)
    frozen={'version':'context-v1.3','status':'prepared_not_run','model_calls':0,
            'sample_count':len(selected['samples']),'input_packets':len(packets),'planned_runs':len(jobs),
            'model_adapter_status':'pending; model and runtime settings will be recorded at execution',
            'private_input_pack_sha256':file_digest(PRIVATE/'prepared_inputs.json'),
            'background_file_sha256':file_digest(EXP/'event_background.v1.3.json'),
            'output_contract_file_sha256':file_digest(EXP/'output_contract.v1.3.json'),
            'run_plan_sha256':digest(jobs),'plan_seed':20261010,
            'packet_fingerprints':[{'sample_id':p['sample_id'],'condition':p['condition'],'input_sha256':p['input_sha256']} for p in packets]}
    (EXP/'preparation_manifest.v1.3.json').write_text(json.dumps(frozen,indent=2)+'\n')
    print(f"Prepared {len(selected['samples'])} comments, {len(packets)} distinct input packets, {len(jobs)} scheduled runs. Model calls: 0.")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('summary')
    v=sub.add_parser('validate');v.add_argument('--check-private',action='store_true')
    sub.add_parser('prepare')
    i=sub.add_parser('inspect');i.add_argument('sample_id');i.add_argument('--private',action='store_true')
    args=parser.parse_args()
    if args.command=='prepare':
        prepare();return
    ledger, selected=validate(check_private=args.command=='validate' and args.check_private)
    if args.command=='summary':
        print(json.dumps(ledger['summary'],ensure_ascii=False,indent=2))
    elif args.command=='validate':
        print(f"PASS: {len(ledger['records'])} screened / {ledger['summary']['retained_material_records']} retained / {len(selected['samples'])} selected; baseline fingerprints unchanged. Private checked: {args.check_private}.")
    else:
        sample=next((r for r in selected['samples'] if r['sample_id']==args.sample_id),None)
        if sample is None:
            parser.error('Sample not found')
        result=sample
        if args.private:
            result=next(r for r in load(PRIVATE/'records.json')['records'] if r['record_id']==sample['record_id'])
        print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
