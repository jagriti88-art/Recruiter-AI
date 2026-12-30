import { useEffect, useState } from 'react'
import { api, type Candidate, type Job, type User } from './api'
import { ErrorBanner, Loading } from './components'
import { ProfilePage } from './pages'
import { ProfileWorkflow } from './workflow'
export function LoadedProfile({id,revision,jobs,user,canWrite,refresh,back,edit,remove}:{id:string;revision:Candidate[];jobs:Job[];user:User;canWrite:boolean;refresh:()=>Promise<void>;back:()=>void;edit:(c:Candidate)=>void;remove:(c:Candidate)=>void}){
 const [candidate,C]=useState<Candidate|null>(null),[error,E]=useState('')
 useEffect(()=>{let live=true;C(null);E('');api<Candidate>('/candidates/'+id).then(c=>{if(live)C(c)}).catch(e=>{if(live)E(e.message)});return()=>{live=false}},[id,revision])
 if(error)return <><ErrorBanner message={error}/><button className="btn secondary" onClick={back}>Back to candidates</button></>
 if(!candidate)return <Loading/>
 return <><ProfilePage candidate={candidate} back={back} edit={edit} remove={remove} canWrite={canWrite}/><ProfileWorkflow candidate={candidate} jobs={jobs} canWrite={canWrite} userId={user.id} owner={user.role==='owner'} refresh={refresh}/></>
}

