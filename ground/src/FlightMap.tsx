import { useMemo } from 'react'
import { corners, type Find, type Kind, type Moment, type Person, type Run } from './flight'

type Props = {
  run: Run
  moments: Moment[]
  at: number // the moment that is shown
  finds: Find[]
  kinds: Kind[] // what the drone takes each find for
  persons: Person[]
  onFind: (number: number) => void
}

const AROUND = 24 // metres outside the route
const HIGH_ENOUGH = 5 // metres. Below this the camera sees almost nothing.
const GRID = 50 // metres between the lines

/** The numbers on a line of this length that the grid passes through. */
function gridLines(from: number, length: number): number[] {
  const [first, last] = [Math.ceil(from / GRID), Math.floor((from + length) / GRID)]
  return Array.from({ length: last - first + 1 }, (_, i) => (first + i) * GRID)
}

/** What the camera saw of the ground at a moment, as a closed path. */
function outline(moment: Moment): string {
  const places = corners(moment).map(([north, east]) => `${east.toFixed(1)} ${(-north).toFixed(1)}`)
  return `M${places.join('L')}Z`
}

/** Seen from above. One unit in the drawing is a metre, and north is up. */
export function FlightMap({ run, moments, at, finds, kinds, persons, onFind }: Props) {
  const norths = run.route.map(([north]) => north)
  const easts = run.route.map(([, east]) => east)
  const [south, west] = [Math.min(...norths) - AROUND, Math.min(...easts) - AROUND]
  const height = Math.max(...norths) + AROUND - south
  const width = Math.max(...easts) + AROUND - west
  const size = Math.max(width, height) / 100 // for lines and letters, so they look the same on every map

  // A place is about ten moments long, so every tenth is enough to see where the camera has been.
  const seen = useMemo(() => {
    const some = moments.filter((moment, i) => i % 10 === 0 && i <= at && moment.altitude > HIGH_ENOUGH)
    return some.map(outline).join('')
  }, [moments, at])
  const flown = useMemo(() => {
    const points = moments.slice(0, at + 1)
    return points.map(({ north, east }) => `${east.toFixed(1)},${(-north).toFixed(1)}`).join(' ')
  }, [moments, at])
  const drone = moments[at]

  return (
    <svg
      className="map"
      viewBox={`${west} ${-(south + height)} ${width} ${height}`}
      role="group"
      aria-label="Map of the flight, seen from above with north up"
    >
      {seen && <path d={seen} className="seen" />}
      <g className="grid" strokeWidth={size * 0.12} fontSize={size * 1.9}>
        {gridLines(west, width).map((east) => (
          <g key={east}>
            <line x1={east} x2={east} y1={-south} y2={-(south + height)} />
            <text x={east + size * 0.6} y={-south - size}>
              {east} m
            </text>
          </g>
        ))}
        {gridLines(south, height).map((north) => (
          <g key={north}>
            <line x1={west} x2={west + width} y1={-north} y2={-north} />
            {north !== 0 && (
              <text x={west + size * 0.6} y={-north - size * 0.6}>
                {north} m
              </text>
            )}
          </g>
        ))}
      </g>
      <polyline
        className="planned"
        strokeWidth={size * 0.25}
        strokeDasharray={size}
        points={run.route.map(([north, east]) => `${east},${-north}`).join(' ')}
      />
      <polyline className="flown" strokeWidth={size * 0.45} points={flown} />
      {persons.map((person) => (
        <g key={`${person.north} ${person.east}`} className="person" strokeWidth={size * 0.4}>
          <circle cx={person.east} cy={-person.north} r={size * 2.6} />
          <text x={person.east} y={-person.north + size * 5.4} fontSize={size * 2} textAnchor="middle">
            person
          </text>
        </g>
      ))}
      {drone && (
        <path
          className="drone"
          strokeWidth={0.35}
          transform={`translate(${drone.east} ${-drone.north}) rotate(${drone.heading}) scale(${size})`}
          d="M0 -2.2L1.7 1.8L0 0.9L-1.7 1.8Z"
        />
      )}
      {finds.map((find, i) => (
        <g
          key={i}
          className={`find ${kinds[i]}`}
          tabIndex={0}
          role="button"
          aria-label={`Show find ${i + 1}`}
          onClick={() => onFind(i)}
          onKeyDown={(event) => {
            if (event.key !== 'Enter' && event.key !== ' ') return
            event.preventDefault()
            event.stopPropagation() // the space bar also plays the flight
            onFind(i)
          }}
        >
          <circle cx={find.east} cy={-find.north} r={size * 1.7} strokeWidth={size * 0.3} />
          <text x={find.east} y={-find.north + size * 0.75} fontSize={size * 2.1} textAnchor="middle">
            {i + 1}
          </text>
        </g>
      ))}
    </svg>
  )
}
