import {useEffect,useState} from 'react';
import {collect,signature,resolve} from './patch_graph';
import {actions} from './types';
import type {Patch,Study,RunRecord,Resolved,ResearchNote} from './patch_types';
import './comparison.css';

type Input=ReturnType<typeof collect>;
function inputFor(patch:Patch,id:string):Input|null{try{return collect(patch,id)}catch{return null}}
function sourceDiff(a:Input|null,b:Input|null){
 const left=new Map((a?.contexts||[]).map(c=>[c.id,c]));
 const right=new Map((b?.contexts||[]).map(c=>[c.id,c]));
 return [...new Set([...left.keys(),...right.keys()])].map(id=>{
  const x=left.get(id),y=right.get(id);
  return {id,left:x,right:y,state:!x?'added':!y?'removed':x.text!==y.text||x.kind!==y.kind?'edited':'same'};
 });
}
function Reading({result,label}:{result:Resolved;label:string}){
 const pred=result.prediction;
 return <section className="comparison-reading" data-testid={'comparison-'+label}>
  <span className="comparison-state">{result.kind==='recorded'?'Recorded / analyst English copy':result.kind==='completed'?'Exploratory response':result.kind==='draft'?'Not run':result.kind}</span>
  <p className="comparison-primary">{result.summary||'—'}</p>
  {result.summary&&<dl><div><dt>Action</dt><dd>{actions[pred?.social_action||result.reading?.action||'']}</dd></div><div><dt>Evidence rating</dt><dd>{pred?.evidence_sufficiency||result.reading?.support}</dd></div></dl>}
  {pred&&<><h3>Alternative</h3><p>{pred.alternative_reading||'—'}</p><h3>Unresolved</h3><ul>{pred.unresolved_information.map((s,i)=><li key={i}>{s}</li>)}</ul>
  <details><summary>Claims & citations ({pred.supported_claims.length})</summary>{pred.supported_claims.map((c,i)=><div className="comparison-claim" key={i}><p>{c.claim}</p>{c.evidence.map((e,j)=><blockquote key={j}><small>{e.input_id}</small>{e.exact_quote}</blockquote>)}</div>)}</details></>}
  {result.record?.result?.checks&&<p className="comparison-check">Quote membership: {result.record.result.checks.quote_match?'matched':'check required'} / semantic review pending</p>}
 </section>
}
export default function Comparison({patch,study,history,active,onNote,onClose}:{patch:Patch;study:Study;history:RunRecord[];active:string;onNote:(note:ResearchNote)=>void;onClose:()=>void}){
 const initial=patch.branches.some(b=>b.id===active)?active:patch.branches[0].id;
 const [a,setA]=useState(patch.branches.find(b=>b.id!==initial)?.id||initial),[b,setB]=useState(initial);
 useEffect(()=>{const key=(e:KeyboardEvent)=>{if(e.key==='Escape')onClose()};window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key)},[onClose]);
 const ai=inputFor(patch,a),bi=inputFor(patch,b),as=signature(patch,a),bs=signature(patch,b);
 const ar=resolve(patch,a,study,history),br=resolve(patch,b,study,history),diff=sourceDiff(ai,bi);
 const note=patch.researchNotes?.find(n=>n.branches[0]===a&&n.branches[1]===b&&n.signatures[0]===as&&n.signatures[1]===bs);
 const changed=diff.filter(d=>d.state!=='same').length+(ai?.comment!==bi?.comment?1:0);
 const exportPair=()=>{
  const value={version:'context-comparison-v1',exported_at:new Date().toISOString(),scope:'Research record; input differences are not causal-strength measurements',case_id:patch.caseId,
   branches:[{id:a,input:ai,signature:as,response:ar},{id:b,input:bi,signature:bs,response:br}],source_differences:diff,research_note:note||null};
  const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'})),link=document.createElement('a');
  link.href=url;link.download='comparison-'+patch.caseId+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),500);
 };
 return <div className="comparison-backdrop"><section role="dialog" aria-modal="true" aria-label="Branch comparison" className="comparison-panel">
  <header><span>Compare</span><div><button onClick={exportPair}>Export pair ↓</button><button aria-label="Close comparison" onClick={onClose}>×</button></div></header>
  <div className="comparison-scroll"><div className="comparison-selectors">{([a,b] as const).map((id,i)=><label key={i}>{i===0?'A':'B'}<select aria-label={i===0?'Comparison A':'Comparison B'} value={id} onChange={e=>(i===0?setA:setB)(e.target.value)}>{patch.branches.map(r=><option value={r.id} key={r.id}>{r.label}</option>)}</select></label>)}</div>
  <p className="comparison-diff-count" data-testid="source-difference-count">{ai&&bi?(changed===0?'Identical input':changed===1?'1 input block differs':`${changed} input blocks differ`):'Input incomplete'}</p>
  {ai?.comment===bi?.comment&&<details className="comparison-comment"><summary>Shared comment</summary><p>{ai?.comment||'—'}</p></details>}
  <div className="comparison-columns"><Reading label="a" result={ar}/><Reading label="b" result={br}/></div>
  <h3>Supplied context</h3><table className="comparison-sources"><thead><tr><th>Source</th><th>A</th><th>B</th></tr></thead><tbody>{diff.map(d=><tr key={d.id} data-change={d.state}><th>{patch.materials.find(m=>m.blockId===d.id)?.label||d.id}<small>{d.state==='same'?'shared':d.state==='added'?'B only':d.state==='removed'?'A only':'edited'}</small></th><td>{d.left?.text||'—'}</td><td>{d.right?.text||'—'}</td></tr>)}</tbody></table>
  {!diff.length&&<p className="comparison-empty">—</p>}
  <label className="comparison-note">Research note<textarea aria-label="Comparison research note" disabled={!ai||!bi} rows={3} maxLength={6000} placeholder="" value={note?.text||''} onChange={e=>onNote({id:note?.id||crypto.randomUUID(),branches:[a,b],signatures:[as,bs],text:e.target.value,updatedAt:new Date().toISOString()})}/></label>
  <p className="comparison-footnote">Notes belong to this exact input pair. Evidence ratings are model self-assessments.</p>
  </div></section></div>
}
