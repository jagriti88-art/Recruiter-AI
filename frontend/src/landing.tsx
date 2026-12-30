import { ArrowRight, Check, ChevronRight, CircleCheck, FileSearch, Layers3, ScanSearch, ShieldCheck, Sparkles, Users } from 'lucide-react'
import { Brand } from './components'
export function Landing({auth}:{auth:(mode:'login'|'register')=>void}) {
 return <div className="min-h-screen bg-[#f8fafb]">
  <header className="mx-auto flex max-w-7xl items-center justify-between px-5 py-5 md:px-10"><Brand/><div className="flex gap-2"><button className="btn ghost" onClick={()=>auth('login')}>Log in</button><button className="btn primary" onClick={()=>auth('register')}>Get started <ArrowRight size={16}/></button></div></header>
  <main className="mx-auto max-w-7xl px-5 pb-12 pt-8 md:px-10 md:pt-16">
   <div className="grid items-center gap-12 lg:grid-cols-[1fr_1.05fr]">
    <section><div className="mb-6 inline-flex items-center gap-2 rounded-full border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-bold tracking-wide text-teal-800"><Sparkles size={14}/> RECRUITMENT WORKSPACE</div>
     <h1 className="max-w-xl text-5xl font-extrabold leading-[1.08] tracking-[-.045em] text-slate-900 md:text-7xl">Smarter hiring.<br/><span className="text-teal-700">Better matches.</span></h1>
     <p className="mt-6 max-w-lg text-lg leading-relaxed text-slate-600">Bring job descriptions, resumes, and candidate insights together in one thoughtful workspace for your recruiting team.</p>
     <div className="mt-8 flex flex-wrap gap-3"><button className="btn primary px-6 py-3" onClick={()=>auth('register')}>Create workspace <ArrowRight size={17}/></button><button className="btn secondary px-6 py-3" onClick={()=>auth('login')}>Open workspace</button></div>
     <div className="mt-6 flex items-center gap-2 text-sm text-slate-500"><ShieldCheck size={17} className="text-teal-700"/> Human-led decisions, with explainable insights</div>
    </section>
    <section className="hero-art rounded-[28px] p-5 shadow-2xl md:p-8" aria-label="Illustration of the matching workspace">
     <div className="relative"><div className="mb-6 flex items-center justify-between text-white"><div className="flex items-center gap-2 text-sm font-semibold"><span className="rounded-lg bg-teal-400/20 p-2 text-teal-300"><Layers3 size={18}/></span> Matching workspace</div><span className="rounded-full border border-white/20 px-3 py-1 text-xs text-slate-300">Preview</span></div>
     <div className="rounded-2xl border border-white/10 bg-white/10 p-4 text-white"><div className="flex gap-3"><span className="rounded-xl bg-teal-400/20 p-2 text-teal-200"><FileSearch size={22}/></span><div><p className="text-xs text-slate-300">ACTIVE ROLE</p><p className="font-bold">Backend Engineer</p><p className="text-xs text-slate-300">Python · PostgreSQL · Docker</p></div></div></div>
     <div className="my-5 flex items-center justify-between"><span className="text-sm font-semibold text-slate-200">Candidate insights</span><span className="text-xs text-teal-300">Illustrative data</span></div>
     {[['Candidate 014','Python · PostgreSQL','92%'],['Candidate 028','FastAPI · Docker','86%'],['Candidate 036','Python · SQL','79%']].map(([name,skills,score],i)=><div key={name} className="mb-3 flex items-center gap-3 rounded-xl bg-white p-4 shadow-lg"><span className="avatar h-10 w-10 text-sm">{['C1','C2','C3'][i]}</span><div className="min-w-0 flex-1"><p className="font-bold text-slate-800">{name}</p><p className="truncate text-xs text-slate-500">{skills}</p></div><span className="rounded-lg bg-teal-50 px-2.5 py-1.5 text-sm font-bold text-teal-700">{score}</span></div>)}
     <div className="mt-4 flex items-center gap-2 text-xs text-slate-300"><CircleCheck size={15} className="text-teal-300"/> Review evidence before shortlisting</div></div>
    </section>
   </div>
   <section className="mt-20 border-t border-slate-200 pt-9"><p className="kicker mb-4">Designed for recruiting teams</p><div className="grid gap-4 md:grid-cols-3">
    {[[ScanSearch,'Discover relevant profiles','Search skills and review structured resume information.'],[Sparkles,'Understand each match','See job-related criteria, evidence and missing information.'],[Users,'Build your shortlist','Compare candidates and keep decisions with your team.']].map(([Icon,title,desc])=>{const I=Icon as typeof Users;return <article key={String(title)} className="card p-5"><I className="mb-4 text-teal-700"/><h2 className="font-bold">{String(title)}</h2><p className="muted mt-2">{String(desc)}</p></article>})}
   </div></section>
   <section className="mt-14"><p className="kicker mb-3">How it works</p><div className="grid gap-4 md:grid-cols-3">{[['1','Set up a role','Describe the job and review its requirements.'],['2','Review resumes','Upload files and verify extracted information.'],['3','Manage the pipeline','Compare evidence, record notes and advance applications.']].map(([n,title,desc])=><article className="card p-5" key={n}><span className="pill bg-teal-50 text-teal-800">Step {n}</span><h2 className="mt-3 font-bold">{title}</h2><p className="muted mt-1">{desc}</p></article>)}</div></section>
   <section className="mt-14 max-w-3xl"><p className="kicker">Frequently asked questions</p><h2 className="mb-4 text-2xl font-bold">Before you start</h2>{[['Does Promptly make hiring decisions?','Recruiters review evidence and make all decisions. Scores are decision-support signals.'],['Which resume formats are supported?','PDF, DOCX and UTF-8 TXT files up to 5 MB. Scanned PDFs need text extraction first.'],['Can I try the workspace with sample data?','Create a workspace and select Load synthetic demo on the dashboard.']].map(([q,a])=><details className="card mb-2 p-4" key={q}><summary className="cursor-pointer font-semibold">{q}</summary><p className="muted mt-2">{a}</p></details>)}
    <button className="btn primary mt-4" onClick={()=>auth('register')}>Explore the demo workspace <ArrowRight size={16}/></button></section>
  </main>
 </div>
}
export function AuthForm({mode, switchMode, submit, busy}:{mode:'login'|'register';switchMode:()=>void;submit:(data:Record<string,string>)=>void;busy:boolean}) {
 return <form className="space-y-4" onSubmit={e=>{e.preventDefault();submit(Object.fromEntries(new FormData(e.currentTarget)) as Record<string,string>)}}>
  {mode==='register'&&<><label className="field">Your name<input className="input" name="name" required maxLength={120}/></label><label className="field">Organization<input className="input" name="organization" required maxLength={160}/></label></>}
  <label className="field">Email<input className="input" name="email" type="email" autoComplete="email" required/></label>
  <label className="field">Password<input className="input" name="password" type="password" minLength={12} maxLength={128} autoComplete={mode==='login'?'current-password':'new-password'} required/><span className="muted">At least 12 characters.</span></label>
  <button className="btn primary w-full" disabled={busy}>{busy?'Please wait…':mode==='login'?'Log in':'Create workspace'} <ArrowRight size={16}/></button>
  <button type="button" className="btn ghost w-full" onClick={switchMode}>{mode==='login'?'Create a new workspace':'Already have an account? Log in'} <ChevronRight size={16}/></button>
 </form>
}
