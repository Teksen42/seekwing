import { expect, test } from 'vitest'
import {
  believed,
  addLines,
  chance,
  corners,
  heading,
  inPicture,
  isPerson,
  personAt,
  lastBefore,
  parse,
  phase,
  speed,
  type Find,
  type Flight,
  type Run,
} from './flight'

const RUN: Run = {
  name: 'a',
  world: 'field',
  mission: 'search',
  seed: 1,
  density: 0,
  persons: 1,
  who: 'lying',
  problem: 'none',
  detector: 'rx',
  model: null,
  altitude: 40,
  started: '',
  route: [],
  flying: false,
  closed: true,
  passed: true,
}
const EMPTY: Flight = { moments: [], armed: null, lookingAgain: null, searchingAgain: null, landed: null, failed: null }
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
    ]
      .map((line) => JSON.stringify(line))
      .join('\n') + '\n',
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
    armed: 1,
    lookingAgain: null,
    searchingAgain: null,
    landed: 50,
    failed: null,
    moments: [0, 5, 10, 30, 40, 45, 50].map((time, i) => ({
      time,
      north: 0,
      east: 0,
      heading: 0,
      q: NORTH,
      altitude: [0, 20, 40, 38, 40, 20, 0][i]!,
    })),
  }
  expect(flight.moments.map((_, i) => phase(RUN, flight, i))).toEqual([
    'Getting ready',
    'Climbing',
    'Searching',
    'Searching',
    'Searching',
    'Landing',
    'Landed',
  ])
})

test('back to the finds, lower down', () => {
  const flight = addLines(EMPTY, [
    { time: 1, event: 'armed' },
    { time: 9, altitude: 40, q: NORTH },
    { time: 10, event: 'looking from above' },
    { time: 15, altitude: 40, q: NORTH },
    { time: 19, event: 'looking again' },
    { time: 20, altitude: 25, q: NORTH },
    { time: 90, altitude: 12, q: NORTH },
  ])
  expect([0, 1, 2, 3].map((at) => phase(RUN, flight, at))).toEqual([
    'Searching',
    'Looking at the finds again',
    'Looking at the finds again',
    'Landing',
  ])
})

test('it searches again when nobody was found', () => {
  const flight = addLines(EMPTY, [
    { time: 1, event: 'armed' },
    { time: 9, altitude: 40, q: NORTH },
    { time: 10, event: 'looking from above' },
    { time: 15, altitude: 25, q: NORTH },
    { time: 19, event: 'searching again' },
    { time: 20, altitude: 40, q: NORTH },
    { time: 30, event: 'searched again' },
    { time: 31, altitude: 40, q: NORTH },
  ])
  expect([0, 1, 2, 3].map((at) => phase(RUN, flight, at))).toEqual([
    'Searching',
    'Looking at the finds again',
    'Nobody found yet: searching again',
    'Looking at the finds again',
  ])
})

test('a flight that stopped says so, also when there is no place to show', () => {
  expect(phase(RUN, addLines(EMPTY, [{ time: 0, event: 'failed', text: 'no drone' }]), -1)).toBe('Stopped')
  const lost = addLines(EMPTY, [
    { time: 1, event: 'armed' },
    { time: 9, altitude: 40, q: NORTH },
    { time: 20, altitude: 40, q: NORTH },
    { time: 20, event: 'failed', text: 'lost the connection' },
  ])
  expect([0, 1].map((at) => phase(RUN, lost, at))).toEqual(['Searching', 'Stopped'])
})

test('from 40 m the camera sees 37.3 by 28 m, and the wide side turns with the drone', () => {
  const [ahead] = corners({ time: 0, north: 100, east: 50, altitude: 40, heading: 0, q: NORTH })
  expect(ahead![0]).toBeCloseTo(113.99, 2)
  expect(ahead![1]).toBeCloseTo(31.35, 2)
  const [turned] = corners({ time: 0, north: 100, east: 50, altitude: 40, heading: 90, q: NORTH })
  expect(turned![0]).toBeCloseTo(118.65, 2)
  expect(turned![1]).toBeCloseTo(63.99, 2)
})

test('where in the picture a place is, as a share of its width and height', () => {
  const half = Math.tan((25 * Math.PI) / 180)
  const level = { time: 0, north: 100, east: 50, altitude: 40, heading: 0, q: NORTH }
  expect(inPicture(level, { north: 100, east: 50 })).toEqual([0.5, 0.5])
  const [x, y] = inPicture(level, { north: 110, east: 55 })! // 5 m of 18.65 m to the right, 10 m of 13.99 m up
  expect(x).toBeCloseTo(0.5 + 5 / 40 / half / 2, 6)
  expect(y).toBeCloseTo(0.5 - 10 / 40 / half / 0.75 / 2, 6)
  expect(inPicture(level, { north: 115, east: 50 })).toBeNull()
})

test('the nose is up in the picture, and a drone that leans to the right looks to the left', () => {
  const half = Math.tan((25 * Math.PI) / 180)
  const east = {
    time: 0,
    north: 0,
    east: 0,
    altitude: 40,
    heading: 90,
    q: [Math.SQRT1_2, 0, 0, Math.SQRT1_2] as typeof NORTH,
  }
  const [x, y] = inPicture(east, { north: 0, east: 10 })!
  expect(x).toBeCloseTo(0.5, 6)
  expect(y).toBeCloseTo(0.5 - 10 / 40 / half / 0.75 / 2, 6)
  const lean = (10 * Math.PI) / 180
  const right = { ...east, heading: 0, q: [Math.cos(lean / 2), Math.sin(lean / 2), 0, 0] as typeof NORTH }
  expect(inPicture(right, { north: 0, east: 0 })![0]).toBeCloseTo(0.5 + Math.tan(lean) / half / 2, 6)
})

test('a score of 0.73 is a stone far more often than a person', () => {
  // 1 / (1 + exp(16.7 - 19.4 x 0.73)) = 1 / (1 + exp(2.538))
  // 1 / (1 + exp(16.7 - 19.4 x 0.94)) = 1 / (1 + exp(-1.536))
  const flown = { ...RUN, detector: 'trained', model: 'trained-things' }
  expect(chance(flown, 0.73)).toBeCloseTo(0.0732, 4)
  expect(chance(flown, 0.94)).toBeCloseTo(0.8229, 4)
})

test('the model in the drone has a curve of its own', () => {
  // 1 / (1 + exp(19.9 - 24 x 0.73)) = 1 / (1 + exp(2.38))
  // 1 / (1 + exp(19.9 - 24 x 0.94)) = 1 / (1 + exp(-2.66))
  const flown = { ...RUN, detector: 'trained', model: 'trained-bags' }
  expect(chance(flown, 0.73)).toBeCloseTo(0.0847, 4)
  expect(chance(flown, 0.94)).toBeCloseTo(0.9346, 4)
  expect(chance(flown, 0.55)).toBeNull() // so weak a find is only there because somebody was seen to walk
})

test('there is no chance for a detector that it was not measured for', () => {
  expect(chance(RUN, 80)).toBeNull()
  expect(chance({ ...RUN, detector: 'trained', model: null }, 0.94)).toBeNull() // the model before this one
})

test('a find is right within 3 metres of a person', () => {
  const persons = [
    { north: 100, east: 100 },
    { north: 10, east: 20 },
  ]
  const right = (north: number, east: number) => isPerson({ north, east }, persons, [])
  expect([right(12, 22), right(10, 23), right(10, 23.1), right(50, 50)]).toEqual([true, true, false, false])
})

// The same case as in vision/tests/test_measure.py: a rucksack lies 2 m from the person.
test('a find is not of a person when something that was left behind is closer', () => {
  const [person, rucksack] = [
    { north: 50, east: 50 },
    { north: 52, east: 50 },
  ]
  const right = (north: number) => isPerson({ north, east: 50 }, [person], [rucksack])
  expect([50.4, 51.9].map(right)).toEqual([true, false])
  expect(right(51)).toBe(true) // as close to both
})

test('someone who walks in a circle, in the same places as walking_at in things.py', () => {
  const walks = { speed: 1.3, radius: 15, heading: Math.PI / 2, turn: 1 } // to the north first, and around to the left
  const person = { north: 50, east: 50, walks }
  expect(personAt(person, 0)).toEqual({ north: 50, east: 50 })
  const half = personAt(person, (Math.PI * 15) / 1.3)
  expect(half.north).toBeCloseTo(50, 6)
  expect(half.east).toBeCloseTo(20, 6)
  expect(personAt({ north: 1, east: 2 }, 99)).toEqual({ north: 1, east: 2 })
})

test('what the drone takes a find for, before and after it has looked again', () => {
  const [seen, bag] = [
    { north: 1, east: 2 },
    { north: 1, east: 2, kind: 'bag' },
  ] as Find[]
  const answer = { time: 9, find: 0, person: false }
  expect([believed(seen!, undefined), believed(bag!, undefined)]).toEqual(['person', 'bag'])
  expect([
    believed(seen!, answer),
    believed(seen!, { ...answer, bag: true }),
    believed(bag!, { ...answer, person: true }),
  ]).toEqual(['nothing', 'bag', 'person'])
})
