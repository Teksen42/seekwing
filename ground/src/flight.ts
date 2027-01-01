// What a run is, and what it looked like at any moment. Nothing here knows about the page.

export type Place = [north: number, east: number]

export type Run = {
  name: string
  world: 'empty' | 'markers' | 'field' | 'forest'
  mission: string
  seed: number
  density: number // trees per hectare
  persons: number
  who: string // what the person does: 'lying', 'standing', 'sitting' or 'walking'
  problem: string // 'none' or what was made difficult
  detector: string // 'rx' or 'trained'
  model: string | null // which trained one, if the flight says so
  altitude: number
  started: string // 2026-12-27_051751
  route: Place[]
  flying: boolean
  closed: boolean // nothing more is written
  passed: boolean | null // null until it has been measured
}

export type Turn = [w: number, x: number, y: number, z: number] // from the drone's own axes to north, east and down
export type Moment = { time: number; north: number; east: number; altitude: number; heading: number; q: Turn }
export type Frame = { time: number; file: string }
/** kind is what the search took it for. The first flights only looked for people, and do not say. */
export type Find = { time: number; north: number; east: number; score: number; file: string; kind?: 'person' | 'bag' }
/** From the second look. find counts from 0, bag is a clue that somebody may be near, and walked is there if they had
 *  been seen to walk and were gone. */
export type Answer = {
  time: number
  find: number
  person: boolean
  bag?: boolean
  walked?: { speed: number; heading: number; north: number; east: number }
}
/** What the drone itself took for a person in a picture: left, top, width and height in shares of it, and how sure it
 *  was. */
export type Seen = { time: number; file: string; boxes: [number, number, number, number, number][] }
/** Where something is: a person, a find, or what somebody has left behind. */
export type Thing = { north: number; east: number }
export type Person = Thing & { walks?: { speed: number; radius: number; heading: number; turn: number } }

export type Flight = {
  moments: Moment[]
  armed: number | null
  lookingAgain: number | null // when it turned back to its finds
  searchingAgain: { from: number; to: number | null } | null // when it had found nobody
  landed: number | null
  failed: { time: number; text: string } | null // why the program that watched the flight stopped
}

type Line = {
  time: number
  event?: string
  text?: string
  north?: number
  east?: number
  altitude?: number
  q?: Turn
}

/** The lines of a file so far. The last one may be missing its end. */
export function parse<T>(text: string): T[] {
  return text
    .split('\n')
    .filter(Boolean)
    .map((line) => JSON.parse(line) as T)
}

/** Degrees clockwise from north. */
export function heading([w, x, y, z]: Turn): number {
  const degrees = (Math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)) * 180) / Math.PI
  return (degrees + 360) % 360
}

const APART = 0.1 // seconds between two moments. The log has three times as many.

export function addLines(flight: Flight, lines: Line[]): Flight {
  const moments = [...flight.moments]
  let { armed, lookingAgain, searchingAgain, landed, failed } = flight
  for (const line of lines) {
    if (line.q) {
      const last = moments.at(-1)
      if (last && line.time - last.time < APART) continue
      moments.push({
        time: line.time,
        north: line.north ?? 0,
        east: line.east ?? 0,
        altitude: line.altitude ?? 0,
        heading: heading(line.q),
        q: line.q,
      })
    }
    if (line.event === 'armed') armed = line.time
    // At each find it is first above the trees and then lower down. The oldest flights went straight down.
    if (line.event === 'looking from above' || line.event === 'looking again') lookingAgain ??= line.time
    if (line.event === 'searching again') searchingAgain = { from: line.time, to: null }
    if (line.event === 'searched again' && searchingAgain) searchingAgain = { ...searchingAgain, to: line.time }
    if (line.event === 'landed') landed = line.time
    if (line.event === 'failed') failed = { time: line.time, text: line.text ?? '' }
  }
  return { moments, armed, lookingAgain, searchingAgain, landed, failed }
}

/** The number of the last thing that had happened at this time, or -1. The list is in order. */
export function lastBefore(list: { time: number }[], time: number): number {
  let low = 0
  let high = list.length
  while (low < high) {
    const middle = (low + high) >> 1
    if (list[middle]!.time <= time) low = middle + 1
    else high = middle
  }
  return low - 1
}

/** Metres per second, measured over the last second. */
export function speed(moments: Moment[], at: number): number {
  const now = moments[at]
  const before = moments[Math.max(at - 10, 0)]
  if (!now || !before || now.time === before.time) return 0
  return Math.hypot(now.north - before.north, now.east - before.east) / (now.time - before.time)
}

export type Phase =
  | 'Stopped'
  | 'Getting ready'
  | 'Climbing'
  | 'Searching'
  | 'Flying the route'
  | 'Looking at the finds again'
  | 'Nobody found yet: searching again'
  | 'Landing'
  | 'Landed'

const BELOW_THE_TREETOPS = 20 // metres. The second look is above them.
const NEARLY_UP = 3 // metres below the planned height. The drone dips a little when it turns.

export function phase(run: Run, flight: Flight, at: number): Phase {
  const now = flight.moments[at]
  if (flight.failed && (now?.time ?? 0) >= flight.failed.time - 1) return 'Stopped'
  if (!now || flight.armed === null || now.time < flight.armed) return 'Getting ready'
  if (flight.landed !== null && now.time >= flight.landed - 1) return 'Landed'
  const again = flight.searchingAgain
  if (again && now.time >= again.from && now.time < (again.to ?? Infinity)) return 'Nobody found yet: searching again'
  if (flight.lookingAgain !== null && now.time >= flight.lookingAgain) {
    return now.altitude > BELOW_THE_TREETOPS ? 'Looking at the finds again' : 'Landing'
  }
  const up = (moment: Moment) => moment.altitude > run.altitude - NEARLY_UP
  if (up(now)) return run.mission === 'search' ? 'Searching' : 'Flying the route'
  return flight.moments.slice(0, at).some(up) ? 'Landing' : 'Climbing'
}

// The camera: 50 degrees wide, 4:3, looking straight down. The same numbers as in vision/simulator/worlds.py.
const HALF_WIDTH = Math.tan((25 * Math.PI) / 180)

/** The four corners on the ground of what the camera sees when the drone is level. */
export function corners({ north, east, altitude, heading }: Moment): Place[] {
  const across = altitude * HALF_WIDTH
  const ahead = across * 0.75
  const turn = (heading * Math.PI) / 180
  const level: Place[] = [
    [ahead, -across],
    [ahead, across],
    [-ahead, across],
    [-ahead, -across],
  ]
  return level.map(([a, b]) => [
    north + a * Math.cos(turn) - b * Math.sin(turn),
    east + a * Math.sin(turn) + b * Math.cos(turn),
  ])
}

/** Where a person is. The same as walking_at in vision/simulator/things.py: they walk in a circle, and heading is from
 *  east towards north. */
export function personAt({ north, east, walks }: Person, time: number): Person {
  if (!walks) return { north, east }
  const radius = walks.turn * walks.radius
  const now = walks.heading + (walks.speed / radius) * time
  return {
    north: north + radius * (Math.cos(walks.heading) - Math.cos(now)),
    east: east - radius * (Math.sin(walks.heading) - Math.sin(now)),
  }
}

/** Where the camera sees a place on the ground, as shares of the picture from its top left corner. Null outside it. */
export function inPicture(
  { north, east, altitude, q: [w, x, y, z] }: Moment,
  place: Person,
): [across: number, down: number] | null {
  const [n, e] = [place.north - north, place.east - east]
  // The turn backwards: from north, east and down to forward, right and below.
  const forward = (1 - 2 * (y * y + z * z)) * n + 2 * (x * y + w * z) * e + 2 * (x * z - w * y) * altitude
  const right = 2 * (x * y - w * z) * n + (1 - 2 * (x * x + z * z)) * e + 2 * (y * z + w * x) * altitude
  const below = 2 * (x * z + w * y) * n + 2 * (y * z - w * x) * e + (1 - 2 * (x * x + y * y)) * altitude
  if (below <= 0) return null
  const across = 0.5 + right / below / HALF_WIDTH / 2
  const down = 0.5 - forward / below / HALF_WIDTH / 0.75 / 2
  return across >= 0 && across <= 1 && down >= 0 && down <= 1 ? [across, down] : null
}

// From vision/flights/chance.py: the slope and the start of the curve, each from 15 flights over forests with one
// person and four things, and the limit of the search. Under the limit a find is only there because somebody was seen
// to walk.
const CURVES: Record<string, { slope: number; start: number; limit: number }> = {
  'trained-things': { slope: 19.4, start: -16.7, limit: 0.5229 },
  'trained-varied': { slope: 25.5, start: -21.5, limit: 0.61 },
  'trained-bags': { slope: 24.0, start: -19.9, limit: 0.58 },
}

/** How often a find with this score was a person. The score itself is no chance: of 247 finds with 0.6 to 0.8, six
 *  were. It holds for finds, until the drone has looked again and knows better. A box in one picture has a score from
 *  that picture alone. */
export function chance({ model }: Run, score: number): number | null {
  const curve = model ? CURVES[model] : undefined
  return curve && score >= curve.limit ? 1 / (1 + Math.exp(-(curve.slope * score + curve.start))) : null
}

export type Kind = 'person' | 'bag' | 'nothing'

/** What the drone takes a find for now. */
export function believed(find: Find, answer: Answer | undefined): Kind {
  if (!answer) return find.kind ?? 'person'
  return answer.person ? 'person' : answer.bag ? 'bag' : 'nothing'
}

const NEAR = 3 // metres

/** Whether a find is of a person. The same rule as judge_finds in vision/flights/measure.py: one that is closer to a
 *  thing in left than to the person is a find of that thing. */
export function isPerson(find: Thing, persons: Thing[], left: Thing[]): boolean {
  const metresFrom = (one: Thing) => Math.hypot(find.north - one.north, find.east - one.east)
  const toThing = Math.min(...left.map(metresFrom)) // Infinity if there are none
  return persons.some((person) => metresFrom(person) <= Math.min(NEAR, toThing))
}
