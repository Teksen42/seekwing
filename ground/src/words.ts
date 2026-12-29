import type { Answer, Find, Run } from './flight'

const WORLDS: Record<Run['world'], string> = { empty: 'Tom verden', markers: 'Øvemærker', field: 'Mark', forest: 'Skov' }

const worldName = (world: Run['world']) => WORLDS[world] ?? world

const PROBLEMS: Record<string, string> = {
  wind: 'vind', 'dim light': 'svagt lys', 'low battery': 'lavt batteri', 'lost connection': 'forbindelsen forsvinder',
}

const DOES: Record<string, string> = { standing: 'der står', sitting: 'der sidder', walking: 'der går' }

/** What was flown over, as in "skov med 300 træer pr. hektar, 2 personer, vind, seed 7". */
export function what(run: Run): string {
  return [
    worldName(run.world).toLowerCase() + (run.world === 'forest' ? ` med ${run.density} træer pr. hektar` : ''),
    run.persons > 1 && `${run.persons} personer`,
    DOES[run.who] && `en person, ${DOES[run.who]}`,
    PROBLEMS[run.problem],
    run.detector === 'trained' && 'trænet model',
    `seed ${run.seed}`,
  ].filter(Boolean).join(', ')
}

// Adding 0 turns -0 into 0.
export const number = (value: number, decimals = 1) =>
  (+value.toFixed(decimals) + 0).toLocaleString('da-DK', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })

export const percent = (share: number) => (share < 0.01 ? 'under 1 %' : `${Math.round(share * 100)} %`)

const DIRECTIONS = ['nord', 'nordøst', 'øst', 'sydøst', 'syd', 'sydvest', 'vest', 'nordvest']

/** From degrees clockwise from north to the nearest of eight directions. */
export const towards = (degrees: number) => DIRECTIONS[Math.round(degrees / 45) % 8]!

export const A_BAG = 'Ligner en taske, som nogen har lagt'

/** kind is what the search took it for. */
export function secondLook({ person, bag, walked }: Answer, kind?: Find['kind']): string {
  if (walked) return `Gik mod ${towards(walked.heading)} med ${number(walked.speed)} m/s og var væk, da dronen kom igen`
  if (bag) return 'Set igen: en taske. Ejeren er måske i nærheden'
  return person ? 'Set igen: et menneske' : kind === 'bag' ? 'Set igen: ingenting' : 'Set igen: ikke et menneske'
}

/** Minutes and seconds on the simulator's clock. */
export function clock(seconds: number): string {
  const whole = Math.max(0, Math.round(seconds))
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`
}

/** 2026-12-27_051751 becomes 27. dec. 05:17. */
export function started(text: string): string {
  const [, year, month, day, hour, minute] = /^(\d{4})-(\d\d)-(\d\d)_(\d\d)(\d\d)/.exec(text) ?? []
  if (!year) return text
  const date = new Date(+year, +month! - 1, +day!, +hour!, +minute!)
  return date.toLocaleString('da-DK', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

export function outcome(run: Run): string {
  if (run.flying) return 'flyver nu'
  if (!run.closed) return 'bliver målt'
  if (run.passed === null) return 'ikke målt'
  return run.passed ? 'gennemført' : 'ikke godkendt'
}
