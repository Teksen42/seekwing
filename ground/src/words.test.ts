import { expect, test } from 'vitest'
import type { Run } from './flight'
import { clock, number, percent, what } from './words'

test('two forests with the same seed can be told apart', () => {
  const run = { world: 'forest', density: 300, persons: 1, problem: 'none', seed: 7 } as Run
  expect(what(run)).toBe('skov med 300 træer pr. hektar, seed 7')
  expect(what({ ...run, persons: 2, problem: 'wind' })).toBe('skov med 300 træer pr. hektar, 2 personer, vind, seed 7')
  expect(what({ ...run, world: 'field' })).toBe('mark, seed 7')
  expect(what({ ...run, detector: 'trained' })).toBe('skov med 300 træer pr. hektar, trænet model, seed 7')
})

test('Danish numbers, and never minus nothing', () => {
  expect(number(1234.56)).toBe('1.234,6')
  expect(number(-0.01)).toBe('0,0')
  expect(number(-0.06)).toBe('-0,1')
})

test('a small chance is not no chance', () => {
  expect([0.0012, 0.0149, 0.073, 0.82].map(percent)).toEqual(['under 1 %', '1 %', '7 %', '82 %'])
})

test('minutes and seconds', () => {
  expect([0, 59.6, 437, 3601].map(clock)).toEqual(['0:00', '1:00', '7:17', '60:01'])
})
