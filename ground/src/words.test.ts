import { expect, test } from 'vitest'
import type { Run } from './flight'
import { clock, number, percent, secondLook, towards, what } from './words'

test('two forests with the same seed can be told apart', () => {
  const run = { world: 'forest', density: 300, persons: 1, problem: 'none', seed: 7 } as Run
  expect(what(run)).toBe('skov med 300 træer pr. hektar, seed 7')
  expect(what({ ...run, persons: 2, problem: 'wind' })).toBe('skov med 300 træer pr. hektar, 2 personer, vind, seed 7')
  expect(what({ ...run, who: 'walking' })).toBe('skov med 300 træer pr. hektar, en person, der går, seed 7')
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

test('eight directions', () => {
  expect([0, 22, 23, 90, 200, 225, 338, 359].map(towards)).toEqual(['nord', 'nord', 'nordøst', 'øst', 'syd', 'sydvest', 'nord', 'nord'])
})

test('what the second look said', () => {
  const answer = { time: 9, find: 0, person: true }
  expect(secondLook(answer)).toBe('Set igen: et menneske')
  expect(secondLook({ ...answer, person: false })).toBe('Set igen: ikke et menneske')
  expect(secondLook({ ...answer, person: false }, 'bag')).toBe('Set igen: ingenting')
  expect(secondLook({ ...answer, person: false, bag: true })).toBe('Set igen: en taske. Ejeren er måske i nærheden')
  expect(secondLook({ ...answer, walked: { speed: 1.32, heading: 88, north: 1, east: 2 } })).toBe('Gik mod øst med 1,3 m/s og var væk, da dronen kom igen')
})
