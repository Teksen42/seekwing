import { useEffect, useRef } from 'react'
import { chance, type Answer, type Find, type Run } from './flight'
import { A_BAG, clock, number, percent, secondLook } from './words'

type Props = {
  run: Run
  start: number
  finds: Find[]
  chosen: number | null
  answer: Answer | undefined
  onChoose: (number: number | null) => void
}

/** A find in one picture beside the same place in all the pictures of it. */
export function FindDialog({ run, start, finds, chosen, answer, onChoose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const find = chosen === null ? undefined : finds[chosen]
  const share = find && find.kind !== 'bag' ? chance(run, find.score) : null
  const sure =
    share !== null
      ? `Chance of a person: ${percent(share)}`
      : `Strength: ${number(find?.score ?? 0, run.detector === 'trained' ? 2 : 0)}`

  useEffect(() => {
    if (find) dialog.current?.showModal()
    else dialog.current?.close()
  }, [find])

  const pictures = `/api/runs/${run.name}/finds/${chosen}`
  return (
    <dialog ref={dialog} onClose={() => onChoose(null)} aria-labelledby="find-title">
      {find && chosen !== null && (
        <>
          <header>
            <h2 id="find-title">
              Find {chosen + 1} of {finds.length}
            </h2>
            <button type="button" onClick={() => onChoose(null)}>
              Close
            </button>
          </header>
          <div className="pair">
            <figure>
              <img src={`${pictures}/one.png`} width={267} height={267} alt="The place in one picture" />
              <figcaption>One picture</figcaption>
            </figure>
            <figure>
              <img
                src={`${pictures}/all.png`}
                width={267}
                height={267}
                alt="The place in all pictures laid on top of each other"
              />
              <figcaption>All pictures of the place laid on top of each other</figcaption>
            </figure>
          </div>
          {answer && (
            <figure className="clear">
              <img
                key={pictures}
                src={`${pictures}/clear.png`}
                width={320}
                height={320}
                alt="The place from the second look, without leaves"
              />
              <figcaption>
                From the second look, without leaves: 4 × 4 m. Each point shows the colour that most of the pictures
                agree on. It takes up to ten seconds to work out.
              </figcaption>
            </figure>
          )}
          <p>
            {number(find.north)} m north and {number(find.east)} m east of the start. Found after{' '}
            {clock(find.time - start)}
            {answer ? `. ${secondLook(answer, find.kind)}` : find.kind === 'bag' ? `. ${A_BAG}` : `. ${sure}`}. The two
            top pictures are 8 × 8 m, and north is up.
          </p>
          <footer>
            <button type="button" disabled={chosen === 0} onClick={() => onChoose(chosen - 1)}>
              Previous
            </button>
            <button type="button" disabled={chosen === finds.length - 1} onClick={() => onChoose(chosen + 1)}>
              Next
            </button>
          </footer>
        </>
      )}
    </dialog>
  )
}
