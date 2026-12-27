import { expect, test } from 'vitest'
import { addLines, corners, heading, lastBefore, parse, phase, speed, type Flight, type Run } from './flight'

const RUN: Run = {
  name: 'a', world: 'field', mission: 'search', seed: 1, density: 0, persons: 1, problem: 'none', altitude: 40, started: '', route: [],
  flying: false, closed: true, passed: true,
}
const EMPTY: Flight = { moments: [], armed: null, landed: null, failed: null }
const NORTH: [number, number, number, number] = [1, 0, 0, 0]

test('a quarter turn to the right is east', () => {
  expect(heading(NORTH)).toBeCloseTo(0)
  expect(heading([Math.SQRT1_2, 0, 0, Math.SQRT1_2])).toBeCloseTo(90)
  expect(heading([Math.SQRT1_2, 0, 0, -Math.SQRT1_2])).toBeCloseTo(270)
})

test('events and places are read from the same file, and close moments are skipped', () => {
  const lines = parse<never>(
    [
      { time: 1, event: 'armed' },
      { time: 2, north: 0, east: 0, altitude: 10, q: NORTH },
      { time: 2.03, north: 0.1, east: 0, altitude: 10, q: NORTH },
      { time: 3, north: 4, east: 0, altitude: 40, q: NORTH },
      { time: 9, event: 'landed' },
    ].map((line) => JSON.stringify(line)).join('\n') + '\n',
  )
  const flight = addLines(EMPTY, lines)
  expect(flight.moments.map((moment) => moment.time)).toEqual([2, 3])
  expect([flight.armed, flight.landed]).toEqual([1, 9])
  expect(speed(flight.moments, 1)).toBeCloseTo(4)
})

test('the last thing before a time', () => {
  const list = [{ time: 1 }, { time: 2 }, { time: 4 }]
  expect([0, 1, 3, 9].map((time) => lastBefore(list, time))).toEqual([-1, 0, 1, 2])
})

test('up, along the route and down', () => {
  const flight = {
    armed: 1, landed: 50, failed: null,
    moments: [0, 5, 10, 30, 40, 45, 50].map((time, i) => ({ time, north: 0, east: 0, heading: 0, altitude: [0, 20, 40, 38, 40, 20, 0][i]! })),
  }
  expect(flight.moments.map((_, i) => phase(RUN, flight, i)))
    .toEqual(['Gør klar', 'Stiger', 'Søger', 'Søger', 'Søger', 'Lander', 'Landet'])
})

test('a flight that stopped says so, also when there is no place to show', () => {
  expect(phase(RUN, addLines(EMPTY, [{ time: 0, event: 'failed', text: 'no drone' }]), -1)).toBe('Afbrudt')
  const lost = addLines(EMPTY, [
    { time: 1, event: 'armed' }, { time: 9, altitude: 40, q: NORTH }, { time: 20, altitude: 40, q: NORTH },
    { time: 20, event: 'failed', text: 'lost the connection' },
  ])
  expect([0, 1].map((at) => phase(RUN, lost, at))).toEqual(['Søger', 'Afbrudt'])
})

test('from 40 m the camera sees 37.3 by 28 m, and the wide side turns with the drone', () => {
  const [ahead] = corners({ time: 0, north: 100, east: 50, altitude: 40, heading: 0 })
  expect(ahead![0]).toBeCloseTo(113.99, 2)
  expect(ahead![1]).toBeCloseTo(31.35, 2)
  const [turned] = corners({ time: 0, north: 100, east: 50, altitude: 40, heading: 90 })
  expect(turned![0]).toBeCloseTo(118.65, 2)
  expect(turned![1]).toBeCloseTo(63.99, 2)
})
