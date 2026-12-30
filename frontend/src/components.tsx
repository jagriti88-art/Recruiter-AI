import { useEffect, type ReactNode } from 'react'
import { Sparkles, X, Loader2, AlertCircle, Inbox } from 'lucide-react'
import { initials, percent, type Criterion } from './api'
export function Brand({dark=false}:{dark?:boolean}) {
  return <div className="flex items-center gap-3"><span className="logo-mark"><Sparkles size={22}/></span><div className={'font-bold leading-tight tracking-tight '+(dark?'text-white':'text-slate-900')}><span className="text-xl">Promptly</span><span className={'block text-[11px] font-semibold tracking-[.12em] uppercase '+(dark?'text-slate-400':'text-slate-500')}>Recruiter AI</span></div></div>
}
export function Avatar({name, size=42}:{name:string;size?:number}) {
  return <span className="avatar" style={{width:size,height:size,fontSize:size*.32}}>{initials(name)}</span>
}
export function Modal({title, children, close}:{title:string;children:ReactNode;close:()=>void}) {
  useEffect(()=>{const listener=(e:KeyboardEvent)=>{if(e.key==='Escape')close()}; window.addEventListener('keydown',listener);return()=>window.removeEventListener('keydown',listener)},[close])
  return <div className="overlay" onMouseDown={e=>{if(e.target===e.currentTarget)close()}}><section role="dialog" aria-modal="true" aria-label={title} className="modal"><header className="flex items-center justify-between border-b border-slate-200 px-6 py-4"><h2 className="text-xl font-bold">{title}</h2><button className="btn ghost" aria-label="Close dialog" onClick={close}><X size={19}/></button></header><div className="p-6">{children}</div></section></div>
}
export function Loading(){return <div className="flex items-center gap-3 py-12 text-slate-500"><Loader2 className="animate-spin" size={20}/> Loading workspace…</div>}
export function ErrorBanner({message}:{message:string}){return message?<div role="alert" className="mb-4 flex gap-2 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800"><AlertCircle size={18} className="shrink-0"/>{message}</div>:null}
export function Empty({title, text, action}:{title:string;text:string;action?:ReactNode}){return <div className="card flex flex-col items-center gap-3 p-10 text-center"><span className="rounded-2xl bg-teal-50 p-3 text-teal-700"><Inbox/></span><h3 className="font-bold">{title}</h3><p className="muted max-w-sm">{text}</p>{action}</div>}
export function Criteria({criteria}:{criteria:Record<string,Criterion>}) {
 return <div className="space-y-3">{Object.entries(criteria).map(([key,c])=><div key={key}><div className="mb-1 flex justify-between text-sm font-semibold capitalize"><span>{key}</span><span>{percent(c.score)}</span></div><div className="bar-track"><div className="bar-fill" style={{width:percent(c.score)==='—'?'0%':percent(c.score)}}/></div><p className="mt-1 text-xs text-slate-500">{Array.isArray(c.evidence)?c.evidence.join(', ')||'No listed evidence':c.evidence}</p>{!!c.missing?.length&&<p className="mt-1 text-xs text-amber-700">Missing from profile: {c.missing.join(', ')}</p>}</div>)}</div>
}
export function Tags({items}:{items:string[]}){return <div className="flex flex-wrap gap-1.5">{items.map(s=><span key={s} className="pill bg-slate-100 text-slate-700">{s}</span>)}</div>}
