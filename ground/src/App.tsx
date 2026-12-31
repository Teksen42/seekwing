import { useEffect, useMemo, useState } from 'react'
import { LIST, RUNS } from './address'
import { FindDialog } from './FindDialog'
import { believed, chance, inPicture, isPerson, lastBefore, personAt, phase, speed, type Run } from './flight'
import { Map } from './Map'
import { useRun } from './useRun'
import { A_BAG, clock, number, outcome, percent, secondLook, started, what } from './words'

const SPEEDS = [1, 5, 20]

export function App() {
  const [runs, setRuns] = useState<Run[] | null>(null)
  const [name, setName] = useState<string | null>(null)
  const [answer, setAnswer] = useState(false) // stays when another flight is chosen

  useEffect(() => {
    let stopped = false
    async function ask() {
      try {
        const list: Run[] = await (await fetch(LIST)).json()
        if (stopped) return
        setRuns(list)
        setName((now) => now ?? list[0]?.name ?? null)
      } catch {
        // The server is not there. The next question comes in a moment.
      }
    }
    void ask()
    const timer = window.setInterval(ask, 5000)
    return () => {
      stopped = true
      clearInterval(timer)
    }
  }, [])

  return (
    <>
      <header className="top">
        <h1>Ground station</h1>
        <label>
          <span>Flight</span>
          <select value={name ?? ''} onChange={(event) => setName(event.target.value)}>
            {runs?.map((run) => (
              <option key={run.name} value={run.name}>
                {started(run.started)}, {what(run)}, {outcome(run)}
              </option>
            ))}
          </select>
        </label>
      </header>
      {runs?.length === 0 && <p className="empty">There are no flights yet. Fly one with <code>bash scripts/run --world field --mission search --seed 1</code>.</p>}
      {name && <Flight key={name} name={name} answer={answer} onAnswer={setAnswer} />}
    </>
  )
}

type Props = { name: string; answer: boolean; onAnswer: (show: boolean) => void }

function Flight({ name, answer, onAnswer }: Props) {
  const { recording, trouble } = useRun(name)
  const [time, setTime] = useState<number | null>(null) // null follows the newest moment
  const [playing, setPlaying] = useState(false)
  const [times, setTimes] = useState(5)
  const [chosen, setChosen] = useState<number | null>(null)
  const [deleted, setDeleted] = useState('') // the newest picture that is no longer there

  const moments = recording?.flight.moments ?? []
  const start = recording?.flight.armed ?? moments[0]?.time ?? 0
  const end = moments.at(-1)?.time ?? 0
  const flying = recording?.run.flying ?? false
  const now = Math.min(time ?? (flying ? end : start), end)

  useEffect(() => {
    if (!playing) return
    let last = performance.now()
    let request = requestAnimationFrame(function step(moment) {
      const passed = ((moment - last) / 1000) * times
      last = moment
      setTime((before) => Math.min((before ?? start) + passed, end))
      request = requestAnimationFrame(step)
    })
    return () => cancelAnimationFrame(request)
  }, [playing, times, start, end])

  useEffect(() => {
    if (playing && !flying && now >= end) setPlaying(false)
  }, [playing, flying, now, end])

  function play() {
    if (!playing && now >= end) setTime(start)
    else if (time === null) setTime(now)
    setPlaying(!playing)
  }

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const busy = event.target instanceof HTMLElement && event.target.closest('button, select, dialog, input:not([type=range])')
      if (event.key === ' ' && !busy) {
        event.preventDefault()
        play()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  const at = useMemo(() => lastBefore(moments, now), [moments, now])
  if (!recording) return <p className="empty">{trouble ? 'The flight cannot be read. Trying again.' : 'Loading the flight'}</p>
  const { run, flight, frames, finds } = recording
  const persons = answer ? recording.persons.map((person) => personAt(person, now)) : []
  const known = finds.filter((find) => find.time <= now)
  const answers = known.map((_, i) => recording.answers.find((one) => one.find === i && one.time <= now))
  const kinds = known.map((find, i) => believed(find, answers[i]))
  // While it flies the drone needs a moment for each picture. The newest one that it has looked at is shown, so that its boxes fit.
  const { seen } = recording
  const frame = frames[lastBefore(frames, flying && time === null && seen.length ? seen.at(-1)!.time : now)]
  const looked = frame && seen[lastBefore(seen, frame.time)]
  const takenAt = (file: string) => frames.find((one) => one.file === file)?.time ?? 0
  const moment = moments[at]
  const doing = phase(run, flight, at)
  const taken = frame && moments[lastBefore(moments, frame.time)] // where the drone was when the picture was taken

  return (
    <main>
      <section className="where" aria-label="Map">
        <Map run={run} moments={moments} at={at} finds={known} kinds={kinds} persons={persons} onFind={setChosen} />
      </section>

      <section className="what" aria-label="Camera and finds">
        <p className="phase" role="status">{doing}</p>
        {flight.failed && <p className="none">The program wrote: <span lang="en">{flight.failed.text}</span></p>}
        {trouble && <p className="none">No contact with the server. Trying again.</p>}
        {run.closed && moments.length === 0 && <p className="none">There are no positions from the flight.</p>}
        <dl>
          <div><dt>Height</dt><dd>{number(moment?.altitude ?? 0)} m</dd></div>
          <div><dt>Speed</dt><dd>{number(speed(moments, at))} m/s</dd></div>
          <div><dt>North</dt><dd>{number(moment?.north ?? 0)} m</dd></div>
          <div><dt>East</dt><dd>{number(moment?.east ?? 0)} m</dd></div>
        </dl>
        <figure className="camera">
          {frame && frame.file !== deleted ? (
            <img src={`${RUNS}/${name}/files/${frame.file}`} alt="What the camera sees right now" onError={() => setDeleted(frame.file)} />
          ) : (
            <div>{frame && 'The picture has been deleted'}</div>
          )}
          {looked?.file === frame?.file && looked?.boxes.map(([left, top, width, height], i) => (
            // The words stay inside the picture: under a box at the top, and to the left of one at the right.
            <b key={i} className={`${top < 0.12 ? 'low' : ''} ${left > 0.6 ? 'left' : ''}`} style={{ left: `${left * 100}%`, top: `${top * 100}%`, width: `${width * 100}%`, height: `${height * 100}%` }}>
              <small>Person?</small>
            </b>
          ))}
          {taken && answer && recording.persons.map((person, i) => {
            const place = inPicture(taken, personAt(person, frame.time))
            return place && <span key={i} style={{ left: `${place[0] * 100}%`, top: `${place[1] * 100}%` }}>person</span>
          })}
        </figure>
        {seen.length > 0 && <p className="none">The orange box is the drone's own guess at where there is a person, in this one picture. It can be wrong. When the place is out of the picture, it goes on the list below.</p>}
        {recording.persons.length > 0 && (
          <label className="answer">
            <input type="checkbox" checked={answer} onChange={(event) => onAnswer(event.target.checked)} />
            Show where the {recording.persons.length === 1 ? 'person is' : 'people are'}. The drone does not know.
          </label>
        )}
        <h2>Finds</h2>
        {known.length === 0 ? (
          <p className="none">{now < end || !run.closed ? 'None yet' : 'None'}</p>
        ) : (
          <ol className="finds">
            {known.map((find, i) => {
              const share = find.kind === 'bag' ? null : chance(run, find.score)
              return <li key={i} className={kinds[i]}>
                <button type="button" onClick={() => setChosen(i)}>
                  <b>{i + 1}</b>
                  <span>
                    {number(find.north)} m north, {number(find.east)} m east
                    {share !== null && !answers[i] && <small>Chance of a person: {percent(share)}</small>}
                    {find.kind === 'bag' && !answers[i] && <small>{A_BAG}</small>}
                    {answers[i] && <small>{secondLook(answers[i]!, find.kind)}</small>}
                    {answer && kinds[i] !== 'bag' && <small>{isPerson(find, recording.persons.map((person) => personAt(person, takenAt(find.file)))) ? 'Person' : 'False alarm'}</small>}
                  </span>
                  <span>{clock(find.time - start)}</span>
                </button>
              </li>
            })}
          </ol>
        )}
      </section>

      <section className="when" aria-label="Time">
        <button type="button" className="play" onClick={play}>{playing ? 'Pause' : 'Play'}</button>
        <div className="line">
          <input type="range" min={start} max={end} step={1} value={now} aria-label="Time in the flight"
            aria-valuetext={clock(now - start)} onChange={(event) => { setTime(+event.target.value) }} />
          <div className="ticks" aria-hidden="true">
            {finds.map((find, i) => <i key={i} style={{ left: `${((find.time - start) / Math.max(end - start, 1)) * 100}%` }} />)}
          </div>
        </div>
        <output>{clock(now - start)} / {clock(end - start)}</output>
        <fieldset>
          <legend>Playback speed</legend>
          {SPEEDS.map((value) => (
            <label key={value}>
              <input type="radio" name="speed" checked={times === value} onChange={() => setTimes(value)} />
              <span>{value}×</span>
            </label>
          ))}
        </fieldset>
        {flying && time !== null && (
          <button type="button" onClick={() => { setPlaying(false); setTime(null) }}>Follow live</button>
        )}
      </section>

      <FindDialog run={run} start={start} finds={known} chosen={chosen} answer={chosen === null ? undefined : answers[chosen]} onChoose={setChosen} />
    </main>
  )
}
