import { Fragment } from 'react'

const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
const DAY_NUM = { Monday: 1, Tuesday: 2, Wednesday: 3, Thursday: 4, Friday: 5 }
const SLOTS = ['09:00', '10:00', '11:00', '14:00', '15:00', '16:00', '17:00']

export default function TimetableGrid({ entries = [] }) {
  const byDaySlot = {}
  entries.forEach((e) => {
    const day = typeof e.day_of_week === 'number'
      ? Object.keys(DAY_NUM).find((d) => DAY_NUM[d] === e.day_of_week)
      : e.day
    const start = e.start_time?.slice?.(0, 5) || e.start_time
    const key = `${day}-${start}`
    if (!byDaySlot[key]) byDaySlot[key] = []
    byDaySlot[key].push(e)
  })

  return (
    <div className="tt-grid">
      <div className="tt-cell tt-header">Time</div>
      {DAYS.map((d) => <div key={d} className="tt-cell tt-header">{d.slice(0, 3)}</div>)}
      {SLOTS.map((slot) => (
        <Fragment key={slot}>
          <div className="tt-cell tt-slot">{slot}</div>
          {DAYS.map((day) => {
            const items = byDaySlot[`${day}-${slot}`] || []
            return (
              <div key={`${day}-${slot}`} className="tt-cell">
                {items.map((e, i) => (
                  <div key={i} className="tt-entry" title={e.subject_name || e.subject_code}>
                    <strong>{e.subject_code || e.subject_name}</strong>
                    <div>{e.batch_name}</div>
                    <div style={{ color: 'var(--muted)' }}>{e.faculty_name}</div>
                  </div>
                ))}
              </div>
            )
          })}
        </Fragment>
      ))}
    </div>
  )
}
