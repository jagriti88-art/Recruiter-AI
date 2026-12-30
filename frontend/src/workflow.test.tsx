import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { Directory, Screening, Pipeline, Comparison } from './workflow'
import { JobForm } from './forms'

describe('recruiting workspace screens', () => {
  it('hides candidate creation for viewers', () => {
    const html=renderToStaticMarkup(<Directory jobs={[]} open={()=>{}} create={()=>{}} upload={()=>{}} canWrite={false}/>)
    expect(html).toContain('Candidates')
    expect(html).not.toContain('Add profile')
  })
  it('provides multi-file intake and empty pipeline states', () => {
    expect(renderToStaticMarkup(<Screening done={async()=>{}}/>)).toContain('multiple=""')
    expect(renderToStaticMarkup(<Pipeline jobs={[]} canWrite={false} open={()=>{}}/>)).toContain('No jobs yet')
  })
  it('provides comparison and editable job requirements', () => {
    expect(renderToStaticMarkup(<Comparison jobs={[]} canWrite/>)).toContain('Candidate comparison')
    expect(renderToStaticMarkup(<JobForm save={async()=>{}} cancel={()=>{}}/>)).toContain('Structured requirements')
  })
})
