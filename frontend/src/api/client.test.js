import { describe, expect, it } from 'vitest'
import { resolveApiUrl } from './client'

describe('resolveApiUrl', () => {
  it('returns empty string for explicit relative proxy values', () => {
    expect(resolveApiUrl('relative', false, { protocol: 'http:', hostname: '192.168.1.42' })).toBe('')
    expect(resolveApiUrl('/', false, { protocol: 'http:', hostname: '192.168.1.42' })).toBe('')
    expect(resolveApiUrl('', false, { protocol: 'http:', hostname: '192.168.1.42' })).toBe('')
  })

  it('strips trailing slashes from explicit API URLs', () => {
    expect(resolveApiUrl('https://cloud.example.com///', false)).toBe('https://cloud.example.com')
  })

  it('uses relative proxy in dev mode when unset', () => {
    expect(resolveApiUrl(undefined, true, { protocol: 'http:', hostname: 'localhost' })).toBe('')
  })

  it('falls back to same hostname port 8000 in non-dev preview mode', () => {
    expect(resolveApiUrl(undefined, false, { protocol: 'http:', hostname: '192.168.1.42' })).toBe(
      'http://192.168.1.42:8000',
    )
  })
})
