import { useState } from 'react'
import { type CandidateInput, type JobInput, type Candidate, type Requirements, type Details, emptyCandidate, api } from './api'
import { ErrorBanner } from './components'
import { FileUp, Save, Sparkles, Plus, Trash2 } from 'lucide-react'
const split=(s:string)=>s.split(',').map(x=>x.trim()).filter(Boolean)
const emptyRequirements=():Requirements=>({required_skills:[],preferred_skills:[],min_experience:null,qualifications:[],arrangement:'unspecified',employment_type:'unspecified'})
function Lines({label,items,change}:{label:string;items:string[];change:(v:string[])=>void}){
 const [value,V]=useState(items.join('\n'))
 return <label className="field">{label}<textarea className="input" value={value} onChange={e=>{V(e.target.value);change(e.target.value.split('\n').map(x=>x.trim()).filter(Boolean))}}/><span className="muted">One entry per line.</span></label>
}
function DetailsEditor({value,change}:{value:Partial<Details>;change:(v:Partial<Details>)=>void}){
 const work=value.work||[]
 function edit(i:number,patch:Partial<Details['work'][number]>){change({...value,work:work.map((w,n)=>n===i?{...w,...patch}:w)})}
 return <details className="rounded-xl border border-slate-200 p-4"><summary className="cursor-pointer font-semibold">Experience, education and projects</summary><div className="mt-4 space-y-4">
 {work.map((w,i)=><div key={i} className="space-y-2 rounded-lg bg-slate-50 p-3"><div className="flex justify-between"><strong>Work entry {i+1}</strong><button type="button" className="btn danger" onClick={()=>change({...value,work:work.filter((_,n)=>n!==i)})}><Trash2 size={15}/> Remove</button></div>
 {(['title','company','dates','responsibilities'] as const).map(k=><label key={k} className="field capitalize">{k}<input className="input" value={w[k]||''} onChange={e=>edit(i,{[k]:e.target.value})}/></label>)}</div>)}
 <button type="button" className="btn secondary" onClick={()=>change({...value,work:[...work,{title:'',company:'',dates:'',responsibilities:''}]})}><Plus size={15}/> Add work entry</button>
 {(['education','qualifications','projects'] as const).map(k=><Lines key={k} label={k[0].toUpperCase()+k.slice(1)} items={value[k]||[]} change={v=>change({...value,[k]:v})}/>)}
 </div></details>
}
export function JobForm({initial, save, cancel}:{initial?:JobInput;save:(v:JobInput)=>Promise<void>;cancel:()=>void}) {
 const [value,set]=useState<JobInput>(initial||{title:'',description:'',location:'',status:'open'})
 const [busy,B]=useState(false),[error,E]=useState('')
 const [requirements,R]=useState<Requirements>({...emptyRequirements(),...initial?.requirements})
 const [structured,T]=useState(!!initial?.requirements && Object.keys(initial.requirements).length>0)
 const [generator,G]=useState(false),[responsibilities,V]=useState('')
 function req(v:Partial<Requirements>){R(old=>({...old,...v}));T(true)}
 async function generate(){B(true);E('');try{const draft=await api<JobInput>('/jobs/draft','POST',{title:value.title,location:value.location,requirements,responsibilities});set(draft);T(true);G(false)}catch(e){E((e as Error).message)}finally{B(false)}}
 async function submit(e:React.FormEvent){e.preventDefault();B(true);E('');try{await save({...value,requirements:structured?requirements:undefined})}catch(e){E((e as Error).message)}finally{B(false)}}
 return <form onSubmit={submit} className="space-y-4"><ErrorBanner message={error}/>
  <label className="field">Job title<input className="input" required maxLength={160} value={value.title} onChange={e=>set({...value,title:e.target.value})}/></label>
  <button type="button" className="btn secondary" onClick={()=>G(!generator)}><Sparkles size={16}/> Draft assistant</button>
  {generator&&<div className="rounded-xl border border-teal-200 bg-teal-50 p-4"><p className="muted mb-2">Generate an editable suggestion from the title, requirements and responsibilities.</p><label className="field">Responsibilities<textarea className="input" value={responsibilities} onChange={e=>V(e.target.value)}/></label><button type="button" className="btn primary mt-2" disabled={busy||!value.title||!responsibilities} onClick={()=>void generate()}>Generate draft</button></div>}
  <label className="field">Work location<input className="input" placeholder="e.g. Remote or Toronto" maxLength={120} value={value.location} onChange={e=>set({...value,location:e.target.value})}/><span className="muted">Use Remote to omit location from matching.</span></label>
  <label className="field">Description<textarea className="input min-h-40" required minLength={10} maxLength={30000} placeholder="Responsibilities, skills and experience requirements…" value={value.description} onChange={e=>set({...value,description:e.target.value})}/></label>
  <details className="rounded-xl border border-slate-200 p-4" open={structured||undefined}><summary className="cursor-pointer font-semibold">Structured requirements</summary><div className="mt-4 space-y-3">
   <label className="field">Required skills<input className="input" defaultValue={requirements.required_skills.join(', ')} onChange={e=>req({required_skills:split(e.target.value)})}/></label>
   <label className="field">Preferred skills<input className="input" defaultValue={requirements.preferred_skills.join(', ')} onChange={e=>req({preferred_skills:split(e.target.value)})}/></label>
   <label className="field">Minimum years of experience<input className="input" type="number" min="0" max="80" step="0.1" value={requirements.min_experience??''} onChange={e=>req({min_experience:e.target.value===''?null:Number(e.target.value)})}/></label>
   <label className="field">Job-relevant qualifications<input className="input" placeholder="Comma-separated" defaultValue={requirements.qualifications.join(', ')} onChange={e=>req({qualifications:split(e.target.value)})}/></label>
   <label className="field">Work arrangement<select className="input" value={requirements.arrangement} onChange={e=>req({arrangement:e.target.value as Requirements['arrangement']})}>{['unspecified','remote','hybrid','onsite'].map(x=><option key={x}>{x}</option>)}</select></label>
   <label className="field">Employment type<select className="input" value={requirements.employment_type} onChange={e=>req({employment_type:e.target.value as Requirements['employment_type']})}>{['unspecified','full-time','part-time','contract','internship'].map(x=><option key={x}>{x}</option>)}</select></label>
   {!structured&&<p className="muted">Until edited, matching uses the description.</p>}
  </div></details>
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
 {upload&&<div className="rounded-xl border border-dashed border-teal-300 bg-teal-50 p-4"><label className="field"><span className="flex items-center gap-2 text-teal-800"><FileUp size={18}/> Select PDF, DOCX or TXT</span><input type="file" accept=".pdf,.docx,.txt" disabled={busy} onChange={e=>void preview(e.target.files?.[0])} className="text-sm"/></label><p className="mt-2 text-xs text-teal-800">Maximum 5 MB. Review extracted fields before saving.</p>{file&&<p className="mt-2 text-sm">{file.name}{confidence!=null&&' · Extraction completeness '+Math.round(confidence*100)+'%'}</p>}</div>}
 {parsed&&<><div className="grid gap-4 sm:grid-cols-2">
  <label className="field">Name<input className="input" required maxLength={160} value={value.name} onChange={e=>set({...value,name:e.target.value})}/></label>
  <label className="field">Email<input className="input" type="email" value={value.email} onChange={e=>set({...value,email:e.target.value})}/></label>
  <label className="field">Headline<input className="input" maxLength={160} value={value.headline} onChange={e=>set({...value,headline:e.target.value})}/></label>
  <label className="field">Location<input className="input" maxLength={120} value={value.location} onChange={e=>set({...value,location:e.target.value})}/></label>
  <label className="field">Experience (years)<input className="input" type="number" min={0} max={80} step="0.1" value={value.experience??''} onChange={e=>set({...value,experience:e.target.value===''?null:Number(e.target.value)})}/></label>
 </div><label className="field">Skills<input className="input" value={skills} onChange={e=>S(e.target.value)}/><span className="muted">Separate skills with commas.</span></label>
 <label className="field">Profile summary<textarea className="input min-h-28" maxLength={30000} value={value.summary} onChange={e=>set({...value,summary:e.target.value})}/></label>
 <DetailsEditor key={file?.name||'profile'} value={value.details||{}} change={details=>set({...value,details})}/></>}
 <div className="flex justify-end gap-2"><button type="button" className="btn secondary" onClick={cancel}>Cancel</button><button className="btn primary" disabled={busy||!parsed}><Save size={16}/> {busy?'Working…':'Save candidate'}</button></div>
 </form>
}
export function candidateFields(c:Candidate):CandidateInput {return {name:c.name,headline:c.headline,email:c.email,location:c.location,experience:c.experience,summary:c.summary,skills:c.skills,details:c.details}}
