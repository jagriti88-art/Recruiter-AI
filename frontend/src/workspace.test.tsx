import { describe, it, expect, vi, afterEach } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { Landing, AuthForm } from './landing'
import { Criteria } from './components'
import { api, ApiError } from './api'

afterEach(() => vi.unstubAllGlobals())

describe('workspace presentation', () => {
  it('renders the landing and registration entry points', () => {
    const landing = renderToStaticMarkup(<Landing auth={() => {}}/>)
    expect(landing).toContain('Create workspace')
    expect(landing).toContain('Better matches.')
    const registration = renderToStaticMarkup(<AuthForm mode="register" switchMode={() => {}} submit={() => {}} busy={false}/>)
    expect(registration).toContain('Organization')
    expect(registration).toContain('type="password"')
  })

  it('shows missing criterion evidence', () => {
    const html = renderToStaticMarkup(<Criteria criteria={{experience:{score:null,evidence:'Not provided'}}}/>)
    expect(html).toContain('Not provided')
    expect(html).toContain('—')
  })
})

describe('API client', () => {
  it('sends the session token and surfaces server errors', async () => {
    vi.stubGlobal('sessionStorage', {getItem: () => 'test-token'})
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({detail:'Record not found'}), {status:404}))
    vi.stubGlobal('fetch', fetcher)
    await expect(api('/jobs/missing')).rejects.toBeInstanceOf(ApiError)
    expect(fetcher.mock.calls[0][1].headers.Authorization).toBe('Bearer test-token')
  })
})
