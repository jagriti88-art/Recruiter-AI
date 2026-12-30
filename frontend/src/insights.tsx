import { useEffect, useState } from 'react'
import { ScanSearch, Bookmark, GitCompareArrows, RefreshCw } from 'lucide-react'
import { api, percent, type Job, type Candidate, type Pair, type Match, type Criterion } from './api'
import { Avatar, Criteria, Empty, ErrorBanner, Loading, Modal, Tags } from './components'
type Compare = {candidate:Candidate;match:{score:number;criteria:Record<string,Criterion>}|null}
export function MatchesPage({jobs,candidates,saved,initialJob,toggle,open,canWrite,navigate}:{jobs:Job[];candidates:Candidate[];saved:Pair[];initialJob?:string;toggle:(j:string,c:string)=>Promise<void>;open:(id:string)=>void;canWrite:boolean;navigate:(p:string)=>void}){
 const [job,J]=useState(initialJob||jobs[0]?.id||''),[matches,M]=useState<Match[]>([]),[busy,B]=useState(false),[error,E]=useState('')
 const [selected,S]=useState<string[]>([]),[comparison,C]=useState<Compare[]|null>(null),[expanded,X]=useState<string[]>([])
 useEffect(()=>{J(initialJob||jobs[0]?.id||'')},[initialJob,jobs])
 useEffect(()=>{let live=true;M([]);S([]);X([]);E('');if(!job)return;B(true);api<Match[]>('/jobs/'+job+'/matches').then(r=>{if(live)M(r)}).catch(e=>{if(live)E(e.message)}).finally(()=>{if(live)B(false)});return()=>{live=false}},[job])
 async function run(){B(true);E('');try{M(await api<Match[]>('/jobs/'+job+'/match','POST'))}catch(e){E((e as Error).message)}finally{B(false)}}
 async function compare(){B(true);E('');try{C(await api<Compare[]>('/jobs/'+job+'/compare?candidates='+selected.join(',')))}catch(e){E((e as Error).message)}finally{B(false)}}
 function select(id:string){S(old=>old.includes(id)?old.filter(x=>x!==id):old.length<4?[...old,id]:old)}
 return <><div className="mb-7"><p className="kicker mb-2">Decision support</p><h1 className="page-title">Match insights</h1><p className="muted mt-2">Review job-related evidence and missing information for each candidate.</p></div>
 {!jobs.length?<Empty title="Create a job first" text="Matching uses the requirements in a job description." action={<button className="btn primary" onClick={()=>navigate('jobs')}>Go to jobs</button>}/>:<>
 <div className="card mb-5 flex flex-wrap items-end gap-3 p-4"><label className="field min-w-48 flex-1">Job description<select className="input" value={job} onChange={e=>{J(e.target.value);navigate('matches/'+e.target.value)}}>{jobs.map(j=><option key={j.id} value={j.id}>{j.title}</option>)}</select></label>
 {canWrite&&<button className="btn primary" onClick={()=>void run()} disabled={busy||!candidates.length}><RefreshCw size={16}/> Compute matches</button>}
 <button className="btn secondary" disabled={busy||selected.length<2} onClick={()=>void compare()}><GitCompareArrows size={16}/> Compare ({selected.length})</button></div>
 <div className="mb-4 rounded-xl border border-teal-200 bg-teal-50 p-3 text-sm text-teal-900">Scores combine applicable criteria. Missing information is shown explicitly. Review the source profile before making a decision.</div>
 <ErrorBanner message={error}/>{busy?<Loading/>:!matches.length?<Empty title="No match results yet" text="Compute matches for this role after adding candidate profiles."/>:
 <div className="space-y-3">{matches.map((m,i)=>{const isSaved=saved.some(s=>s.job_id===job&&s.candidate_id===m.candidate_id);return <article className="card p-5" key={m.candidate_id}>
 <div className="flex flex-wrap items-center gap-3"><label className="flex items-center gap-2 text-xs text-slate-500"><input type="checkbox" checked={selected.includes(m.candidate_id)} disabled={!selected.includes(m.candidate_id)&&selected.length>=4} onChange={()=>select(m.candidate_id)}/>{i+1}</label><Avatar name={m.candidate.name}/><button className="min-w-0 flex-1 text-left" onClick={()=>open(m.candidate_id)}><span className="block font-bold hover:text-teal-700">{m.candidate.name}</span><span className="muted">{m.candidate.headline||'Candidate profile'}</span></button>
 <span className="pill bg-teal-50 text-teal-800">{percent(m.score)} match</span>{canWrite&&<button className={'btn '+(isSaved?'primary':'secondary')} onClick={()=>void toggle(job,m.candidate_id)}><Bookmark size={16}/>{isSaved?'Shortlisted':'Shortlist'}</button>}</div>
 <div className="mt-3 flex flex-wrap items-center justify-between gap-2"><Tags items={m.candidate.skills.slice(0,5)}/><button className="btn ghost" onClick={()=>X(old=>old.includes(m.candidate_id)?old.filter(x=>x!==m.candidate_id):[...old,m.candidate_id])}>{expanded.includes(m.candidate_id)?'Hide evidence':'View evidence'}</button></div>
 {expanded.includes(m.candidate_id)&&<div className="mt-4 border-t border-slate-100 pt-4"><Criteria criteria={m.criteria}/></div>}</article>})}</div>}</>}
 {comparison&&<Modal title="Candidate comparison" close={()=>C(null)}><div className="grid gap-4 sm:grid-cols-2">{comparison.map(({candidate:c,match})=><div key={c.id} className="rounded-xl border border-slate-200 p-4"><Avatar name={c.name}/><h3 className="mt-2 font-bold">{c.name}</h3><p className="muted mb-3">{c.headline}</p><p className="mb-3 text-sm font-semibold">{match?percent(match.score)+' match':'No computed match'}</p>{match&&<Criteria criteria={match.criteria}/>}</div>)}</div></Modal>}
 </>
}
