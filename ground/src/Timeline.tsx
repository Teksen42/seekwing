import { useEffect, useState, type Dispatch, type SetStateAction } from 'react'
import type { Find } from './flight'
import { clock } from './words'

const SPEEDS = [1, 5, 20]

type Props = {
  start: number
  end: number
  now: number
  flying: boolean
  following: boolean // the newest moment is shown
  finds: Find[]
  onTime: Dispatch<SetStateAction<number | null>> // null follows the newest moment
}

/** Plays the flight and moves about in it. The space bar plays and pauses. */
export function Timeline({ start, end, now, flying, following, finds, onTime }: Props) {
  const [playing, setPlaying] = useState(false)
  const [times, setTimes] = useState(5)

  useEffect(() => {
    if (!playing) return
    let last = performance.now()
    let request = requestAnimationFrame(function step(moment) {
      const passed = ((moment - last) / 1000) * times
      last = moment
      onTime((before) => Math.min((before ?? start) + passed, end))
      request = requestAnimationFrame(step)
    })
    return () => cancelAnimationFrame(request)
  }, [playing, times, start, end, onTime])

  useEffect(() => {
    if (playing && !flying && now >= end) setPlaying(false)
  }, [playing, flying, now, end])

  function play() {
    if (!playing && now >= end) onTime(start)
    else if (following) onTime(now)
    setPlaying(!playing)
  }

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const busy =
        event.target instanceof HTMLElement && event.target.closest('button, select, dialog, input:not([type=range])')
      if (event.key === ' ' && !busy) {
        event.preventDefault()
        play()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  return (
    <section className="when" aria-label="Time">
      <button type="button" className="play" onClick={play}>
        {playing ? 'Pause' : 'Play'}
      </button>
      <div className="line">
        <input
          type="range"
          min={start}
          max={end}
          step={1}
          value={now}
          aria-label="Time in the flight"
          aria-valuetext={clock(now - start)}
          onChange={(event) => onTime(+event.target.value)}
        />
        <div className="ticks" aria-hidden="true">
          {finds.map((find, i) => (
            <i key={i} style={{ left: `${((find.time - start) / Math.max(end - start, 1)) * 100}%` }} />
          ))}
        </div>
      </div>
      <output>
        {clock(now - start)} / {clock(end - start)}
      </output>
      <fieldset>
        <legend>Playback speed</legend>
        {SPEEDS.map((value) => (
          <label key={value}>
            <input type="radio" name="speed" checked={times === value} onChange={() => setTimes(value)} />
            <span>{value}×</span>
          </label>
        ))}
      </fieldset>
      {flying && !following && (
        <button
          type="button"
          onClick={() => {
            setPlaying(false)
            onTime(null)
          }}
        >
          Follow live
        </button>
      )}
    </section>
  )
}
