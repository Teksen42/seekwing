import { useEffect, useMemo, useState } from 'react'
import { Camera } from './Camera'
import { FindDialog } from './FindDialog'
import { Finds } from './Finds'
import { believed, lastBefore, personAt, phase, speed, type Run } from './flight'
import { FlightMap } from './FlightMap'
import { Timeline } from './Timeline'
import { useRun } from './useRun'
import { number, outcome, started, what } from './words'

export function App() {
  const [runs, setRuns] = useState<Run[] | null>(null)
  const [name, setName] = useState<string | null>(null)
  const [showPeople, setShowPeople] = useState(false) // stays when another flight is chosen

  useEffect(() => {
    let stopped = false
    async function ask() {
      try {
        const list: Run[] = await (await fetch('/api/runs')).json()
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
      {runs?.length === 0 && (
        <p className="empty">
          There are no flights yet. Fly one with <code>bash scripts/run --world field --mission search --seed 1</code>.
        </p>
      )}
      {name && <Flight key={name} name={name} showPeople={showPeople} onShowPeople={setShowPeople} />}
    </>
  )
}

type Props = { name: string; showPeople: boolean; onShowPeople: (show: boolean) => void }

/** One flight at one moment: everything on the page shows what was known then. */
function Flight({ name, showPeople, onShowPeople }: Props) {
  const { recording, trouble } = useRun(name)
  const [time, setTime] = useState<number | null>(null) // null follows the newest moment
  const [chosen, setChosen] = useState<number | null>(null)

  const moments = recording?.flight.moments ?? []
  const start = recording?.flight.armed ?? moments[0]?.time ?? 0
  const end = moments.at(-1)?.time ?? 0
  const flying = recording?.run.flying ?? false
  const now = Math.min(time ?? (flying ? end : start), end)

  const at = useMemo(() => lastBefore(moments, now), [moments, now])
  if (!recording) {
    return <p className="empty">{trouble ? 'The flight cannot be read. Trying again.' : 'Loading the flight'}</p>
  }
  const { run, flight, persons } = recording
  const finds = recording.finds.filter((find) => find.time <= now)
  const answers = finds.map((_, i) => recording.answers.find((one) => one.find === i && one.time <= now))
  const kinds = finds.map((find, i) => believed(find, answers[i]))
  const moment = moments[at]

  return (
    <main>
      <section className="where" aria-label="Map">
        <FlightMap
          run={run}
          moments={moments}
          at={at}
          finds={finds}
          kinds={kinds}
          persons={showPeople ? persons.map((person) => personAt(person, now)) : []}
          onFind={setChosen}
        />
      </section>

      <section className="what" aria-label="Camera and finds">
        <p className="phase" role="status">
          {phase(run, flight, at)}
        </p>
        {flight.failed && (
          <p className="none">
            The program wrote: <span lang="en">{flight.failed.text}</span>
          </p>
        )}
        {trouble && <p className="none">No contact with the server. Trying again.</p>}
        {run.closed && moments.length === 0 && <p className="none">There are no positions from the flight.</p>}
        <dl>
          <div>
            <dt>Height</dt>
            <dd>{number(moment?.altitude ?? 0)} m</dd>
          </div>
          <div>
            <dt>Speed</dt>
            <dd>{number(speed(moments, at))} m/s</dd>
          </div>
          <div>
            <dt>North</dt>
            <dd>{number(moment?.north ?? 0)} m</dd>
          </div>
          <div>
            <dt>East</dt>
            <dd>{number(moment?.east ?? 0)} m</dd>
          </div>
        </dl>
        <Camera recording={recording} now={now} live={flying && time === null} showPeople={showPeople} />
        {persons.length > 0 && (
          <label className="answer">
            <input type="checkbox" checked={showPeople} onChange={(event) => onShowPeople(event.target.checked)} />
            Show where the {persons.length === 1 ? 'person is' : 'people are'}. The drone does not know.
          </label>
        )}
        <Finds
          recording={recording}
          start={start}
          finds={finds}
          answers={answers}
          kinds={kinds}
          final={run.closed && now >= end}
          showPeople={showPeople}
          onFind={setChosen}
        />
      </section>

      <Timeline
        start={start}
        end={end}
        now={now}
        flying={flying}
        following={time === null}
        finds={recording.finds}
        onTime={setTime}
      />

      <FindDialog
        run={run}
        start={start}
        finds={finds}
        chosen={chosen}
        answer={chosen === null ? undefined : answers[chosen]}
        onChoose={setChosen}
      />
    </main>
  )
}
