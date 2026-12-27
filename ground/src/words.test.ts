import { expect, test } from 'vitest'
import { clock, number } from './words'

test('Danish numbers, and never minus nothing', () => {
  expect(number(1234.56)).toBe('1.234,6')
  expect(number(-0.01)).toBe('0,0')
  expect(number(-0.06)).toBe('-0,1')
})

test('minutes and seconds', () => {
  expect([0, 59.6, 437, 3601].map(clock)).toEqual(['0:00', '1:00', '7:17', '60:01'])
})
