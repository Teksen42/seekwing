import { useEffect, useRef } from 'react'
import { chance, type Find, type Run } from './flight'
import { clock, number, percent } from './words'

type Props = { run: Run; start: number; finds: Find[]; chosen: number | null; onChoose: (number: number | null) => void }

/** A find in one picture beside the same place in all the pictures of it. */
export function FindDialog({ run, start, finds, chosen, onChoose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const find = chosen === null ? undefined : finds[chosen]
  const share = find ? chance(run, find.score) : null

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
            <h2 id="find-title">Fund {chosen + 1} af {finds.length}</h2>
            <button type="button" onClick={() => onChoose(null)}>Luk</button>
          </header>
          <div className="pair">
            <figure>
              <img src={`${pictures}/one.png`} width={267} height={267} alt="Stedet i ét billede" />
              <figcaption>Ét billede</figcaption>
            </figure>
            <figure>
              <img src={`${pictures}/all.png`} width={267} height={267} alt="Stedet i alle billeder lagt sammen" />
              <figcaption>Alle billeder af stedet lagt sammen</figcaption>
            </figure>
          </div>
          <p>
            {number(find.north)} m nord og {number(find.east)} m øst for start. Fundet efter {clock(find.time - start)}{share !== null ? ` med ${percent(share)} chance for, at det er et menneske` : ` med styrken ${number(find.score, run.detector === 'trained' ? 2 : 0)}`}.
            Hvert billede er 8 × 8 m, og nord er op.
          </p>
          <footer>
            <button type="button" disabled={chosen === 0} onClick={() => onChoose(chosen - 1)}>Forrige</button>
            <button type="button" disabled={chosen === finds.length - 1} onClick={() => onChoose(chosen + 1)}>Næste</button>
          </footer>
        </>
      )}
    </dialog>
  )
}
