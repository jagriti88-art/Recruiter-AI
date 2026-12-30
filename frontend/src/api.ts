export type User = { id: string; name: string; email: string; role: string; organization: string; organization_id: string }
export type Requirements = {required_skills:string[]; preferred_skills:string[]; min_experience:number|null; qualifications:string[]; arrangement:'remote'|'hybrid'|'onsite'|'unspecified'; employment_type:'full-time'|'part-time'|'contract'|'internship'|'unspecified'}
export type Details = {work:{title:string;company:string;dates:string;responsibilities:string}[]; education:string[]; qualifications:string[]; projects:string[]}
export type Job = { id: string; title: string; description: string; location: string; status: string; created_at: string; requirements?:Partial<Requirements> }
export type Candidate = { id: string; name: string; headline: string; email: string; location: string; experience: number | null; summary: string; skills: string[]; details?:Partial<Details>; resumes: {id:string; filename:string; confidence:number}[]; created_at: string; applications?:{id:string;job_id:string;stage:string;tags:string[]}[];match_score?:number|null }
export type Criterion = { score: number | null; evidence: string | string[]; missing?: string[] }
export type Match = { candidate_id: string; score: number; criteria: Record<string, Criterion>; candidate: Candidate; score_available?:boolean; scoring_version?:string; override?:{decision:string;reason:string} | null }
export type Pair = { job_id: string; candidate_id: string }
export type Analytics = { jobs: number; candidates: number; shortlists: number; matches: number; resumes: number; jobs_breakdown: {id:string; title:string; shortlisted:number}[] }
export type CandidateInput = Omit<Candidate, 'id' | 'created_at' | 'resumes' | 'applications' | 'match_score'>
export type JobInput = Omit<Job, 'id' | 'created_at'>
export type Member = {id:string; name:string; email:string; role:string}
export const base = import.meta.env.VITE_API_URL || 'http://localhost:8000'
export class ApiError extends Error { status: number; constructor(status:number, message:string) { super(message); this.status=status } }
export async function api<T>(path: string, method='GET', body?: unknown): Promise<T> {
  const token = sessionStorage.getItem('promptly_token')
  const headers: Record<string,string> = {}
  if (token) headers.Authorization = 'Bearer ' + token
  if (body && !(body instanceof FormData)) headers['Content-Type']='application/json'
  let response: Response
  try { response = await fetch(base + path, {method, headers, body: body ? body instanceof FormData ? body : JSON.stringify(body) : undefined}) }
  catch { throw new ApiError(0, 'Cannot reach the API. Check that the backend is running.') }
  if (!response.ok) {
    const data = await response.json().catch(()=>({detail:'Request failed'}))
    const detail = typeof data.detail === 'string' ? data.detail : 'Check the fields and try again.'
    if (response.status === 401 && token && !path.startsWith('/auth/')) {
      sessionStorage.removeItem('promptly_token')
      window.dispatchEvent(new Event('promptly-expired'))
    }
    throw new ApiError(response.status, detail)
  }
  return response.status === 204 ? undefined as T : response.json()
}
export const percent = (n:number | null | undefined) => n == null ? '—' : Math.round(n*100) + '%'
export const initials = (name:string) => name.trim().split(/\s+/).slice(0,2).map(s=>s[0]).join('').toUpperCase()
export const emptyCandidate = (): CandidateInput => ({name:'', headline:'', email:'', location:'', experience:null, summary:'', skills:[]})
export async function download(path:string, filename:string) {
  const response=await fetch(base+path,{headers:{Authorization:'Bearer '+(sessionStorage.getItem('promptly_token')||'')}})
  if(!response.ok) throw new ApiError(response.status,'Download failed')
  const url=URL.createObjectURL(await response.blob())
  const link=document.createElement('a');link.href=url;link.download=filename;link.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}
