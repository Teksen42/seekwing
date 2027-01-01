import { chance, isPerson, personAt, type Answer, type Find, type Kind } from './flight'
import type { Recording } from './reader'
import { A_BAG, clock, number, percent, secondLook } from './words'

type Props = {
  recording: Recording
  start: number
  finds: Find[] // the ones so far
  answers: (Answer | undefined)[] // from the second look at each find
  kinds: Kind[] // what the drone takes each find for
  final: boolean // no more can come
  showPeople: boolean
  onFind: (number: number) => void
}

/** The list of what the drone has found so far. */
export function Finds({ recording, start, finds, answers, kinds, final, showPeople, onFind }: Props) {
  const { run, frames, persons, left } = recording

  /** What the drone knew about a find at the time. */
  function said(find: Find, answer: Answer | undefined) {
    if (answer) return secondLook(answer, find.kind)
    if (find.kind === 'bag') return A_BAG
    const share = chance(run, find.score)
    return share !== null && `Chance of a person: ${percent(share)}`
  }

  function right(find: Find) {
    const taken = frames.find((frame) => frame.file === find.file)?.time ?? 0
    return isPerson(
      find,
      persons.map((person) => personAt(person, taken)),
      left,
    )
  }

  return (
    <>
      <h2>Finds</h2>
      {finds.length === 0 ? (
        <p className="none">{final ? 'None' : 'None yet'}</p>
      ) : (
        <ol className="finds">
          {finds.map((find, i) => {
            const words = said(find, answers[i])
            return (
              <li key={i} className={kinds[i]}>
                <button type="button" onClick={() => onFind(i)}>
                  <b>{i + 1}</b>
                  <span>
                    {number(find.north)} m north, {number(find.east)} m east
                    {words && <small>{words}</small>}
                    {showPeople && kinds[i] !== 'bag' && <small>{right(find) ? 'Person' : 'False alarm'}</small>}
                  </span>
                  <span>{clock(find.time - start)}</span>
                </button>
              </li>
            )
          })}
        </ol>
      )}
    </>
  )
}
