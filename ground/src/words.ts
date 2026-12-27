import type { Run } from './flight'

const WORLDS: Record<Run['world'], string> = { empty: 'Tom verden', markers: 'Øvemærker', field: 'Mark', forest: 'Skov' }

export const worldName = (world: Run['world']) => WORLDS[world] ?? world

// Adding 0 turns -0 into 0.
export const number = (value: number, decimals = 1) =>
  (+value.toFixed(decimals) + 0).toLocaleString('da-DK', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })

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
  if (run.passed === null) return 'ikke målt'
  return run.passed ? 'gennemført' : 'ikke godkendt'
}
