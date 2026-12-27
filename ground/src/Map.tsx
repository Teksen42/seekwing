import { useMemo } from 'react'
import { corners, type Find, type Moment, type Person, type Run } from './flight'

type Props = {
  run: Run
  moments: Moment[]
  at: number // the moment that is shown
  finds: Find[]
  second: (boolean | undefined)[] // for each find, if it still looked like a person when it was looked at again
  persons: Person[]
  onFind: (number: number) => void
}

const AROUND = 24 // metres outside the route
const HIGH_ENOUGH = 5 // metres. Below this the camera sees almost nothing.

/** Seen from above. One unit in the drawing is a metre, and north is up. */
export function Map({ run, moments, at, finds, second, persons, onFind }: Props) {
  const norths = run.route.map(([north]) => north)
  const easts = run.route.map(([, east]) => east)
  const [south, west] = [Math.min(...norths) - AROUND, Math.min(...easts) - AROUND]
  const height = Math.max(...norths) + AROUND - south
  const width = Math.max(...easts) + AROUND - west
  const size = Math.max(width, height) / 100 // for lines and letters, so they look the same on every map
  const lines = Array.from({ length: Math.floor((west + width) / 50) - Math.ceil(west / 50) + 1 }, (_, i) => (Math.ceil(west / 50) + i) * 50)
  const rows = Array.from({ length: Math.floor((south + height) / 50) - Math.ceil(south / 50) + 1 }, (_, i) => (Math.ceil(south / 50) + i) * 50)

  // A place is about ten moments long, so every tenth is enough to see where the camera has been.
  const seen = useMemo(
    () =>
      moments
        .filter((moment, i) => i % 10 === 0 && i <= at && moment.altitude > HIGH_ENOUGH)
        .map((moment) => `M${corners(moment).map(([north, east]) => `${east.toFixed(1)} ${(-north).toFixed(1)}`).join('L')}Z`)
        .join(''),
    [moments, at],
  )
  const flown = useMemo(
    () => moments.slice(0, at + 1).map((moment) => `${moment.east.toFixed(1)},${(-moment.north).toFixed(1)}`).join(' '),
    [moments, at],
  )
  const drone = moments[at]

  return (
    <svg className="map" viewBox={`${west} ${-(south + height)} ${width} ${height}`} role="group" aria-label="Kort over turen, set oppefra med nord op">
      {seen && <path d={seen} className="seen" />}
      <g className="grid" strokeWidth={size * 0.12} fontSize={size * 1.9}>
        {lines.map((east) => (
          <g key={east}>
            <line x1={east} x2={east} y1={-south} y2={-(south + height)} />
            <text x={east + size * 0.6} y={-south - size}>{east} m</text>
          </g>
        ))}
        {rows.map((north) => (
          <g key={north}>
            <line x1={west} x2={west + width} y1={-north} y2={-north} />
            {north !== 0 && <text x={west + size * 0.6} y={-north - size * 0.6}>{north} m</text>}
          </g>
        ))}
      </g>
      <polyline className="planned" strokeWidth={size * 0.25} strokeDasharray={size} points={run.route.map(([north, east]) => `${east},${-north}`).join(' ')} />
      <polyline className="flown" strokeWidth={size * 0.45} points={flown} />
      {persons.map((person) => (
        <g key={`${person.north} ${person.east}`} className="person" strokeWidth={size * 0.4}>
          <circle cx={person.east} cy={-person.north} r={size * 2.6} />
          <text x={person.east} y={-person.north + size * 5.4} fontSize={size * 2} textAnchor="middle">person</text>
        </g>
      ))}
      {drone && (
        <path className="drone" strokeWidth={0.35} transform={`translate(${drone.east} ${-drone.north}) rotate(${drone.heading}) scale(${size})`} d="M0 -2.2L1.7 1.8L0 0.9L-1.7 1.8Z" />
      )}
      {finds.map((find, i) => (
        <g key={i} className={second[i] === false ? 'find not' : 'find'} tabIndex={0} role="button" aria-label={`Vis fund ${i + 1}`}
          onClick={() => onFind(i)}
          onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); event.stopPropagation(); onFind(i) } }}>
          <circle cx={find.east} cy={-find.north} r={size * 1.7} strokeWidth={size * 0.3} />
          <text x={find.east} y={-find.north + size * 0.75} fontSize={size * 2.1} textAnchor="middle">{i + 1}</text>
        </g>
      ))}
    </svg>
  )
}
