import { useState } from 'react'
import { type CandidateInput, type JobInput, type Candidate, emptyCandidate, api } from './api'
import { ErrorBanner } from './components'
import { FileUp, Save } from 'lucide-react'
export function JobForm({initial, save, cancel}:{initial?:JobInput;save:(v:JobInput)=>Promise<void>;cancel:()=>void}) {
 const [value,set]=useState<JobInput>(initial||{title:'',description:'',location:'',status:'open'})
 const [busy,B]=useState(false),[error,E]=useState('')
 async function submit(e:React.FormEvent){e.preventDefault();B(true);E('');try{await save(value)}catch(e){E((e as Error).message)}finally{B(false)}}
 return <form onSubmit={submit} className="space-y-4"><ErrorBanner message={error}/>
  <label className="field">Job title<input className="input" required maxLength={160} value={value.title} onChange={e=>set({...value,title:e.target.value})}/></label>
  <label className="field">Work location<input className="input" placeholder="e.g. Remote or Toronto" maxLength={120} value={value.location} onChange={e=>set({...value,location:e.target.value})}/><span className="muted">Use Remote to omit location from matching.</span></label>
  <label className="field">Description<textarea className="input min-h-40" required minLength={10} maxLength={30000} placeholder="Responsibilities, skills and experience requirements…" value={value.description} onChange={e=>set({...value,description:e.target.value})}/></label>
  <label className="field">Status<select className="input" value={value.status} onChange={e=>set({...value,status:e.target.value})}>{['open','draft','closed'].map(s=><option key={s}>{s}</option>)}</select></label>
  <div className="flex justify-end gap-2"><button type="button" className="btn secondary" onClick={cancel}>Cancel</button><button disabled={busy} className="btn primary"><Save size={16}/> {busy?'Saving…':'Save job'}</button></div>
 </form>
}
export function CandidateForm({initial, save, cancel, upload=false}:{initial?:CandidateInput;save:(v:CandidateInput,file?:File)=>Promise<void>;cancel:()=>void;upload?:boolean}) {
 const [value,set]=useState<CandidateInput>(initial||emptyCandidate())
 const [skills,S]=useState((initial?.skills||[]).join(', '))
 const [file,F]=useState<File>(),[parsed,P]=useState(!upload),[confidence,C]=useState<number>()
 const [busy,B]=useState(false),[error,E]=useState('')
 async function preview(f?:File){if(!f)return;F(f);P(false);B(true);E('');try{
  const form=new FormData();form.append('file',f)
  const result=await api<{candidate:CandidateInput;confidence:number}>('/resumes/preview','POST',form)
  set(result.candidate);S(result.candidate.skills.join(', '));C(result.confidence);P(true)
 }catch(e){E((e as Error).message)}finally{B(false)}}
 async function submit(e:React.FormEvent){e.preventDefault();B(true);E('');try{await save({...value,skills:skills.split(',').map(s=>s.trim()).filter(Boolean)},file)}catch(e){E((e as Error).message)}finally{B(false)}}
 return <form onSubmit={submit} className="space-y-4"><ErrorBanner message={error}/>
 {upload&&<div className="rounded-xl border border-dashed border-teal-300 bg-teal-50 p-4"><label className="field"><span className="flex items-center gap-2 text-teal-800"><FileUp size={18}/> Select PDF or DOCX</span><input type="file" accept=".pdf,.docx" disabled={busy} onChange={e=>void preview(e.target.files?.[0])} className="text-sm"/></label><p className="mt-2 text-xs text-teal-800">Maximum 5 MB. Review extracted fields before saving.</p>{file&&<p className="mt-2 text-sm">{file.name}{confidence!=null&&' · Extraction completeness '+Math.round(confidence*100)+'%'}</p>}</div>}
 {parsed&&<><div className="grid gap-4 sm:grid-cols-2">
  <label className="field">Name<input className="input" required maxLength={160} value={value.name} onChange={e=>set({...value,name:e.target.value})}/></label>
  <label className="field">Email<input className="input" type="email" value={value.email} onChange={e=>set({...value,email:e.target.value})}/></label>
  <label className="field">Headline<input className="input" maxLength={160} value={value.headline} onChange={e=>set({...value,headline:e.target.value})}/></label>
  <label className="field">Location<input className="input" maxLength={120} value={value.location} onChange={e=>set({...value,location:e.target.value})}/></label>
  <label className="field">Experience (years)<input className="input" type="number" min={0} max={80} step="0.1" value={value.experience??''} onChange={e=>set({...value,experience:e.target.value===''?null:Number(e.target.value)})}/></label>
 </div><label className="field">Skills<input className="input" value={skills} onChange={e=>S(e.target.value)}/><span className="muted">Separate skills with commas.</span></label>
 <label className="field">Profile summary<textarea className="input min-h-28" maxLength={30000} value={value.summary} onChange={e=>set({...value,summary:e.target.value})}/></label></>}
 <div className="flex justify-end gap-2"><button type="button" className="btn secondary" onClick={cancel}>Cancel</button><button className="btn primary" disabled={busy||!parsed}><Save size={16}/> {busy?'Working…':'Save candidate'}</button></div>
 </form>
}
export function candidateFields(c:Candidate):CandidateInput {return {name:c.name,headline:c.headline,email:c.email,location:c.location,experience:c.experience,summary:c.summary,skills:c.skills}}
