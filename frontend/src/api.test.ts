import { describe, it, expect } from 'vitest'
import { percent, initials, emptyCandidate } from './api'
describe('display helpers',()=>{
  it('shows missing scores distinctly from zero',()=>{expect(percent(null)).toBe('—');expect(percent(0)).toBe('0%');expect(percent(.856)).toBe('86%')})
  it('builds initials and independent candidate forms',()=>{expect(initials('  Avery Lee  ')).toBe('AL');const a=emptyCandidate();a.skills.push('Python');expect(emptyCandidate().skills).toEqual([])})
})
