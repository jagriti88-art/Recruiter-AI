import { useCallback, useEffect, useState } from 'react'
import { LayoutDashboard, BriefcaseBusiness, Users, ScanSearch, Bookmark, ChartNoAxesCombined, Settings, LogOut, Menu, X, ChevronRight, FlaskConical, Columns3, FileUp, GitCompareArrows } from 'lucide-react'
import { api, type User, type Job, type Candidate, type Pair, type Analytics } from './api'
import { Brand, Avatar, Modal, ErrorBanner, Loading } from './components'
import { Landing, AuthForm } from './landing'
import { MatchesPage, SettingsPage } from './pages'
import { JobsWorkspace } from './jobs'
import { CandidateForm, JobForm, candidateFields } from './forms'
import { Directory, Pipeline, Screening, Comparison } from './workflow'
import { LoadedProfile } from './profile'
import { Reports, Shortlists } from './reports'
import { WorkspacePreferences } from './preferences'

const nav = [
 ['overview','Dashboard',LayoutDashboard],['jobs','Jobs',BriefcaseBusiness],
 ['candidates','Candidates',Users],['screening','Resume screening',FileUp],['pipeline','Pipeline',Columns3],
 ['comparison','Candidate comparison',GitCompareArrows],['matches','Match insights',ScanSearch],
 ['saved','Shortlists',Bookmark],['analytics','Analytics',ChartNoAxesCombined],['settings','Settings',Settings]
] as const
type Dialog = {type:'auth'; mode:'login'|'register'} | {type:'job'; item?:Job} | {type:'candidate'; item?:Candidate; upload?:boolean} | {type:'demo'} | {type:'deleteJob'; item:Job} | {type:'deleteCandidate'; item:Candidate}
function route(){return window.location.hash.replace(/^#\/?/,'')||'overview'}
export function App() {
 const [user,U]=useState<User|null>(null),[initial,I]=useState(true)
 const [jobs,J]=useState<Job[]>([]),[candidates,C]=useState<Candidate[]>([]),[saved,S]=useState<Pair[]>([])
 const [analytics,A]=useState<Analytics|null>(null),[loading,L]=useState(false),[error,E]=useState('')
 const [engine,G]=useState('')
 const [dialog,D]=useState<Dialog|null>(null),[busy,B]=useState(false),[path,P]=useState(route),[menu,M]=useState(false)
 const [notice,N]=useState('')
 const navigate=useCallback((p:string)=>{window.location.hash='/'+p;P(p);M(false);window.scrollTo(0,0)},[])
 useEffect(()=>{api<{match_engine:string}>('/health').then(h=>G(h.match_engine)).catch(()=>{})},[])
 useEffect(()=>{const change=()=>{P(route());M(false)};const expired=()=>{U(null);E('Your session expired. Please log in again.')};window.addEventListener('hashchange',change);window.addEventListener('promptly-expired',expired);return()=>{window.removeEventListener('hashchange',change);window.removeEventListener('promptly-expired',expired)}},[])
 useEffect(()=>{if(!sessionStorage.getItem('promptly_token')){I(false);return} api<User>('/account').then(U).catch(e=>{sessionStorage.removeItem('promptly_token');E(e.message)}).finally(()=>I(false))},[])
 const refresh=useCallback(async()=>{L(true);E('');try{
   const [j,c,s,a]=await Promise.all([api<Job[]>('/jobs'),api<{items:Candidate[]}>('/candidate-page?limit=1'),api<Pair[]>('/shortlists'),api<Analytics>('/analytics')])
   J(j);C(c.items);S(s);A(a)
 }catch(e){E((e as Error).message)}finally{L(false)}},[])
 useEffect(()=>{if(user)void refresh()},[user,refresh])
 useEffect(()=>{if(notice){const id=setTimeout(()=>N(''),3500);return()=>clearTimeout(id)}},[notice])
 async function auth(data:Record<string,string>){if(dialog?.type!=='auth')return;B(true);E('');try{
  const result=await api<{token:string;user:User}>('/auth/'+dialog.mode,'POST',data)
  sessionStorage.setItem('promptly_token',result.token);U(result.user);D(null);navigate('overview')
 }catch(e){E((e as Error).message)}finally{B(false)}}
 function logout(){sessionStorage.removeItem('promptly_token');U(null);J([]);C([]);S([]);A(null);E('');D(null);window.location.hash='';P('overview')}
 async function seed(){B(true);E('');try{await api('/demo/seed','POST');D(null);N('Synthetic workspace loaded');await refresh();navigate('overview')}catch(e){E((e as Error).message)}finally{B(false)}}
 async function saveJob(v:Parameters<typeof api>[2]){const item=dialog?.type==='job'?dialog.item:undefined;await api(item?'/jobs/'+item.id:'/jobs',item?'PUT':'POST',v);D(null);N('Job saved');await refresh()}
 async function saveCandidate(v:unknown,file?:File){const item=dialog?.type==='candidate'?dialog.item:undefined
  if(file){const f=new FormData();f.append('file',file);f.append('profile',JSON.stringify(v));await api('/resumes','POST',f)}
  else await api(item?'/candidates/'+item.id:'/candidates',item?'PUT':'POST',v)
  D(null);N('Candidate saved');await refresh()
 }
 async function remove(){if(dialog?.type!=='deleteJob'&&dialog?.type!=='deleteCandidate')return;B(true);E('');try{
  await api((dialog.type==='deleteJob'?'/jobs/':'/candidates/')+dialog.item.id,'DELETE');D(null);N('Record deleted');navigate(dialog.type==='deleteJob'?'jobs':'candidates');await refresh()
 }catch(e){E((e as Error).message)}finally{B(false)}}
 async function toggle(job:string,candidate:string){E('');try{const exists=saved.some(s=>s.job_id===job&&s.candidate_id===candidate)
  if(exists)await api('/shortlists/'+job+'/'+candidate,'DELETE');else await api('/shortlists','POST',{job_id:job,candidate_id:candidate})
  N(exists?'Removed from shortlist':'Added to shortlist');await refresh()
 }catch(e){E((e as Error).message)}}
 const canWrite=user?.role!=='viewer'
 const page=path.split('/')[0], profileId=path.split('/')[1]
 const active=page==='profile'?'candidates':page
 const jobCreate=()=>D({type:'job'}), candidateCreate=(upload=false)=>D({type:'candidate',upload})
 const close=()=>{D(null);E('')}
 let content
 if(page==='overview')content=<Reports dashboard user={user!} navigate={navigate} createJob={jobCreate} seed={()=>D({type:'demo'})} canWrite={canWrite} revision={analytics}/>
 else if(page==='jobs')content=<JobsWorkspace jobs={jobs} create={jobCreate} edit={item=>D({type:'job',item})} remove={item=>D({type:'deleteJob',item})} match={id=>navigate('matches/'+id)} canWrite={canWrite}/>
 else if(page==='candidates')content=<Directory jobs={jobs} open={id=>navigate('profile/'+id)} create={()=>candidateCreate()} upload={()=>navigate('screening')} canWrite={canWrite}/>
 else if(page==='profile')content=<LoadedProfile id={profileId} revision={candidates} jobs={jobs} user={user!} canWrite={canWrite} refresh={refresh} back={()=>navigate('candidates')} edit={item=>D({type:'candidate',item})} remove={item=>D({type:'deleteCandidate',item})}/>
 else if(page==='screening')content=canWrite?<Screening done={refresh}/>:<p>Recruiter access required.</p>
 else if(page==='pipeline')content=<Pipeline jobs={jobs} canWrite={canWrite} open={id=>navigate('profile/'+id)}/>
 else if(page==='comparison')content=<Comparison jobs={jobs} canWrite={canWrite}/>
 else if(page==='matches')content=<MatchesPage jobs={jobs} candidates={candidates} saved={saved} initialJob={profileId} toggle={toggle} open={id=>navigate('profile/'+id)} canWrite={canWrite} navigate={navigate}/>
 else if(page==='saved')content=<Shortlists jobs={jobs} open={id=>navigate('profile/'+id)} canWrite={canWrite}/>
 else if(page==='analytics')content=<Reports user={user!} navigate={navigate} createJob={jobCreate} seed={()=>D({type:'demo'})} canWrite={canWrite} revision={analytics}/>
 else if(page==='settings')content=<><SettingsPage user={user!} updated={U}/><WorkspacePreferences owner={user!.role==='owner'} organization={user!.organization} onDeleted={logout}/></>
 else content=<div>Page not found. <button className="btn ghost" onClick={()=>navigate('overview')}>Return to overview</button></div>
 return <>{initial?<Loading/>:!user?<><Landing auth={mode=>{E('');D({type:'auth',mode})}}/>{!dialog&&<div className="fixed bottom-4 left-4"><ErrorBanner message={error}/></div>}</>:
 <div className="min-h-screen md:flex">
  {menu&&<div className="fixed inset-0 z-20 bg-black/30 md:hidden" onClick={()=>M(false)}/>}
  <aside className={'sidebar fixed inset-y-0 left-0 z-30 flex w-64 flex-col px-4 py-6 transition-transform md:sticky md:top-0 md:h-screen md:translate-x-0 '+(menu?'translate-x-0':'-translate-x-full')}>
   <div className="mb-10 flex items-center justify-between px-2"><Brand dark/><button className="md:hidden" onClick={()=>M(false)} aria-label="Close navigation"><X/></button></div>
   <p className="mb-3 px-3 text-[10px] font-bold uppercase tracking-[.18em] text-slate-500">Workspace</p>
   <nav className="min-h-0 space-y-1 overflow-y-auto">{nav.filter(([key])=>canWrite||key!=='screening').map(([key,label,Icon])=><button key={key} className={'nav-item '+(active===key?'active':'')} onClick={()=>navigate(key)}><Icon size={19}/>{label}</button>)}</nav>
   <div className="mt-auto border-t border-white/10 pt-4"><div className="flex items-center gap-3 px-2"><Avatar name={user.name}/><div className="min-w-0"><p className="truncate text-sm font-bold text-white">{user.name}</p><p className="truncate text-xs text-slate-400">{user.organization}</p></div></div>
   <button className="nav-item mt-3" onClick={logout}><LogOut size={17}/> Log out</button></div>
  </aside>
  <main className="min-w-0 flex-1"><header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-5 lg:px-9">
   <div className="flex items-center gap-3 text-sm font-semibold text-slate-600"><button className="btn ghost px-2 md:hidden" aria-label="Open navigation" onClick={()=>M(true)}><Menu size={20}/></button><span className="hidden text-slate-400 sm:inline">Workspace</span><ChevronRight size={15} className="hidden text-slate-400 sm:inline"/>{nav.find(n=>n[0]===active)?.[1]||'Profile'}</div>
   <div className="flex items-center gap-2">{engine==='lexical'&&<span className="pill bg-amber-50 text-amber-800">Lexical mode</span>}<span className="pill bg-teal-50 text-teal-800"><span className="mr-2 h-2 w-2 rounded-full bg-teal-500"/> Workspace</span><Avatar name={user.name} size={32}/></div>
  </header><div className="mx-auto max-w-[1500px] p-5 lg:p-9"><ErrorBanner message={!dialog?error:''}/>{loading&&!analytics?<Loading/>:content}</div></main>
 </div>}
 {dialog?.type==='auth'&&<Modal title={dialog.mode==='login'?'Log in to Promptly':'Create your workspace'} close={close}><ErrorBanner message={error}/><AuthForm mode={dialog.mode} busy={busy} submit={v=>void auth(v)} switchMode={()=>{E('');D({type:'auth',mode:dialog.mode==='login'?'register':'login'})}}/></Modal>}
 {user&&dialog?.type==='job'&&<Modal title={dialog.item?'Edit job description':'Create job description'} close={close}><JobForm initial={dialog.item} save={saveJob} cancel={close}/></Modal>}
 {user&&dialog?.type==='candidate'&&<Modal title={dialog.upload?'Upload and review resume':dialog.item?'Edit candidate':'Add candidate'} close={close}><CandidateForm initial={dialog.item?candidateFields(dialog.item):undefined} upload={dialog.upload} save={saveCandidate} cancel={close}/></Modal>}
 {user&&dialog?.type==='demo'&&<Modal title="Load synthetic demo data" close={close}><ErrorBanner message={error}/><p className="mb-5 text-sm text-slate-600">Add 60 fictional candidates and a sample job to this empty workspace.</p><div className="flex justify-end gap-2"><button className="btn secondary" onClick={close}>Cancel</button><button className="btn primary" disabled={busy} onClick={()=>void seed()}><FlaskConical size={16}/> Load demo data</button></div></Modal>}
 {user&&(dialog?.type==='deleteJob'||dialog?.type==='deleteCandidate')&&<Modal title="Delete record?" close={close}><ErrorBanner message={error}/><p className="mb-5 text-sm">This permanently deletes the record and its related matches and shortlists.</p><div className="flex justify-end gap-2"><button className="btn secondary" onClick={close}>Cancel</button><button className="btn bg-red-700 text-white" disabled={busy} onClick={()=>void remove()}>Delete</button></div></Modal>}
 {notice&&<div role="status" className="fixed bottom-5 right-5 z-50 rounded-xl bg-slate-900 px-5 py-3 text-sm text-white shadow-lg">{notice}</div>}
 </>
}
