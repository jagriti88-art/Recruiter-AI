import { useEffect, useState } from 'react'
import { api } from './api'
import { ErrorBanner, Loading, Modal } from './components'
type Prefs={scoring_weights:Record<string,number>;effective_weights:Record<string,number>;retention_days:number|null;stage_order:string[];email_notifications:boolean;plans:string[];billing_active:boolean}
export function WorkspacePreferences({owner,organization,onDeleted}:{owner:boolean;organization:string;onDeleted:()=>void}){
 const [p,P]=useState<Prefs|null>(null),[error,E]=useState(''),[message,M]=useState(''),[del,D]=useState(false),[confirm,C]=useState('')
 const [audit,A]=useState<{action:string;resource_id:string;created_at:string}[]|null>(null)
 async function loadAudit(){try{A(await api('/workspace/audit'))}catch(e){E((e as Error).message)}}
 useEffect(()=>{api<Prefs>('/workspace/preferences').then(P).catch(e=>E(e.message))},[])
 async function save(){if(!p)return;E('');M('');try{const next=await api<Prefs>('/workspace/preferences','PUT',{scoring_weights:p.effective_weights,retention_days:p.retention_days,stage_order:p.stage_order,email_notifications:false});P(next);M('Workspace preferences saved.')}catch(e){E((e as Error).message)}}
 async function remove(){E('');try{await api('/workspace','DELETE',{confirmation:confirm});onDeleted()}catch(e){E((e as Error).message)}}
 function move(i:number,delta:number){if(!p)return;const order=[...p.stage_order];[order[i],order[i+delta]]=[order[i+delta],order[i]];P({...p,stage_order:order})}
 return <section className="card mt-5 space-y-4 p-5"><h2 className="text-lg font-bold">Recruitment preferences</h2><ErrorBanner message={error}/>{message&&<p role="status" className="text-sm text-teal-700">{message}</p>}
 {!p?(!error&&<Loading/>):<><p className="muted">Scoring weights are normalized across available criteria. Changes apply when matches are recomputed.</p>
 <div className="grid gap-3 sm:grid-cols-2">{Object.entries(p.effective_weights).map(([k,v])=><label key={k} className="field capitalize">{k}<input className="input" disabled={!owner} type="number" min="0" max="100" step="0.01" value={v} onChange={e=>P({...p,effective_weights:{...p.effective_weights,[k]:Number(e.target.value)}})}/></label>)}</div>
 <label className="field">Retention period in days<input className="input" disabled={!owner} type="number" min="1" max="36500" value={p.retention_days??''} onChange={e=>P({...p,retention_days:e.target.value?Number(e.target.value):null})}/><span className="muted">An administrator runs the retention preview and deletion script after review.</span></label>
 <h3 className="font-semibold">Pipeline stage order</h3>{p.stage_order.map((s,i)=><div key={s} className="flex items-center gap-2"><span className="flex-1 capitalize">{s}</span><button className="btn secondary" disabled={!owner||i===0} onClick={()=>move(i,-1)}>Up</button><button className="btn secondary" disabled={!owner||i===p.stage_order.length-1} onClick={()=>move(i,1)}>Down</button></div>)}
 {owner&&<button className="btn primary" onClick={()=>void save()}>Save preferences</button>}
 <p className="muted">Plan catalog: {p.plans.join(', ')}. Billing is not connected.</p>
 {owner&&<div className="border-t pt-4"><button className="btn secondary mr-2" onClick={()=>void loadAudit()}>View audit log</button><button className="btn danger" onClick={()=>D(true)}>Delete workspace</button>
 {audit&&<div className="mt-3 max-h-72 overflow-auto">{audit.map((a,i)=><p key={i} className="muted border-t py-2">{new Date(a.created_at).toLocaleString()} · {a.action} · {a.resource_id}</p>)}</div>}</div>}</>}
 {del&&<Modal title="Delete workspace permanently" close={()=>D(false)}><p className="muted mb-3">All organization data and accounts will be deleted. Enter {organization} to confirm.</p><input className="input" value={confirm} onChange={e=>C(e.target.value)}/><button className="btn danger mt-3" disabled={confirm!==organization} onClick={()=>void remove()}>Delete workspace</button></Modal>}</section>
}

