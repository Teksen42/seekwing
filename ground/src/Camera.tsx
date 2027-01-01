import { useState } from 'react'
import { inPicture, lastBefore, personAt } from './flight'
import type { Recording } from './reader'

type Props = {
  recording: Recording
  now: number
  live: boolean // the drone is flying and the page follows it
  showPeople: boolean
}

const share = (value: number) => `${value * 100}%`

/** The newest picture at a time, with what the drone took for a person in it. */
export function Camera({ recording, now, live, showPeople }: Props) {
  const [deleted, setDeleted] = useState('') // the newest picture that is no longer there
  const { run, flight, frames, seen, persons } = recording
  // While it flies the drone needs a moment for each picture. The newest one that it has looked at is shown, so that
  // its boxes fit.
  const frame = frames[lastBefore(frames, live && seen.length ? seen.at(-1)!.time : now)]
  const looked = frame && seen[lastBefore(seen, frame.time)]
  const taken = frame && flight.moments[lastBefore(flight.moments, frame.time)] // where the drone was at the time

  return (
    <>
      <figure className="camera">
        {frame && frame.file !== deleted ? (
          <img
            src={`/api/runs/${run.name}/files/${frame.file}`}
            alt="What the camera sees right now"
            onError={() => setDeleted(frame.file)}
          />
        ) : (
          <div>{frame && 'The picture has been deleted'}</div>
        )}
        {looked?.file === frame?.file &&
          looked?.boxes.map(([left, top, width, height], i) => (
            // The words stay inside the picture: under a box at the top, and to the left of one at the right.
            <b
              key={i}
              className={`${top < 0.12 ? 'low' : ''} ${left > 0.6 ? 'left' : ''}`}
              style={{ left: share(left), top: share(top), width: share(width), height: share(height) }}
            >
              <small>Person?</small>
            </b>
          ))}
        {taken &&
          showPeople &&
          persons.map((person, i) => {
            const place = inPicture(taken, personAt(person, frame.time))
            return (
              place && (
                <span key={i} style={{ left: share(place[0]), top: share(place[1]) }}>
                  person
                </span>
              )
            )
          })}
      </figure>
      {seen.length > 0 && (
        <p className="none">
          The orange box is the drone's own guess at where there is a person, in this one picture. It can be wrong. When
          the place is out of the picture, it goes on the list below.
        </p>
      )}
    </>
  )
}
