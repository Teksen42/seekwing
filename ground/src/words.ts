import type { Answer, Find, Run } from './flight'

const WORLDS: Record<Run['world'], string> = {
  empty: 'Empty world',
  markers: 'Practice markers',
  field: 'Field',
  forest: 'Forest',
}

const worldName = (world: Run['world']) => WORLDS[world] ?? world

const PROBLEMS: Record<string, string> = {
  wind: 'wind',
  'dim light': 'dim light',
  'low battery': 'low battery',
  'lost connection': 'lost connection',
}

const DOES: Record<string, string> = { standing: 'who stands', sitting: 'who sits', walking: 'who walks' }

/** What was flown over, as in "forest with 300 trees per hectare, 2 people, wind, seed 7". */
export function what(run: Run): string {
  return [
    worldName(run.world).toLowerCase() + (run.world === 'forest' ? ` with ${run.density} trees per hectare` : ''),
    run.persons > 1 && `${run.persons} people`,
    DOES[run.who] && `someone ${DOES[run.who]}`,
    PROBLEMS[run.problem],
    run.detector === 'trained' && 'trained model',
    `seed ${run.seed}`,
  ]
    .filter(Boolean)
    .join(', ')
}

// Adding 0 turns -0 into 0.
export const number = (value: number, decimals = 1) =>
  (+value.toFixed(decimals) + 0).toLocaleString('en-GB', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })

export const percent = (share: number) => (share < 0.01 ? 'under 1 %' : `${Math.round(share * 100)} %`)

const DIRECTIONS = ['north', 'north-east', 'east', 'south-east', 'south', 'south-west', 'west', 'north-west']

/** From degrees clockwise from north to the nearest of eight directions. */
export const towards = (degrees: number) => DIRECTIONS[Math.round(degrees / 45) % 8]!

export const A_BAG = 'Looks like a bag that somebody has left'

/** kind is what the search took it for. */
export function secondLook({ person, bag, walked }: Answer, kind?: Find['kind']): string {
  if (walked) {
    return `Walked ${towards(walked.heading)} at ${number(walked.speed)} m/s and was gone when the drone came back`
  }
  if (bag) return 'Second look: a bag. Whoever carried it may be near'
  return person ? 'Second look: a person' : kind === 'bag' ? 'Second look: nothing' : 'Second look: not a person'
}

/** Minutes and seconds on the simulator's clock. */
export function clock(seconds: number): string {
  const whole = Math.max(0, Math.round(seconds))
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`
}

/** 2026-12-27_051751 becomes 27 Dec, 05:17. */
export function started(text: string): string {
  const [, year, month, day, hour, minute] = /^(\d{4})-(\d\d)-(\d\d)_(\d\d)(\d\d)/.exec(text) ?? []
  if (!year) return text
  const date = new Date(+year, +month! - 1, +day!, +hour!, +minute!)
  return date.toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

export function outcome(run: Run): string {
  if (run.flying) return 'flying now'
  if (!run.closed) return 'being measured'
  if (run.passed === null) return 'not measured'
  return run.passed ? 'completed' : 'did not pass'
}
