import { describe, it, expect } from 'vitest'
import { cn } from './utils'

describe('cn utility', () => {
  it('merges class names correctly', () => {
    expect(cn('px-2 py-1', 'px-4')).toBe('py-1 px-4')
  })

  it('handles conditional classes', () => {
    expect(cn('base', true && 'true-class', false && 'false-class')).toBe('base true-class')
  })

  it('handles arrays', () => {
    expect(cn(['base', 'array'])).toBe('base array')
  })

  it('handles objects', () => {
    expect(cn({
      base: true,
      hidden: false,
      'text-red-500': true,
    })).toBe('base text-red-500')
  })

  it('removes duplicate Tailwind classes', () => {
    expect(cn('text-gray-500', 'text-blue-500')).toBe('text-blue-500')
    expect(cn('p-4', 'p-2')).toBe('p-2')
  })

  it('handles undefined and null values', () => {
    expect(cn('base', undefined, null, 'end')).toBe('base end')
  })

  it('merges responsive variants correctly', () => {
    expect(cn('sm:p-2 md:p-4', 'sm:p-4')).toBe('md:p-4 sm:p-4')
  })

  it('handles empty inputs', () => {
    expect(cn()).toBe('')
    expect(cn('')).toBe('')
  })

  it('preserves important modifiers', () => {
    expect(cn('!p-4', 'p-2')).toBe('!p-4 p-2')
  })

  it('works with complex combinations', () => {
    const result = cn(
      'base-class',
      ['array-class-1', 'array-class-2'],
      {
        'object-true': true,
        'object-false': false,
      },
      true && 'conditional-true',
      false && 'conditional-false',
      undefined,
      null,
      'text-sm text-lg' // Should keep only text-lg
    )
    
    expect(result).toBe('base-class array-class-1 array-class-2 object-true conditional-true text-lg')
  })
})