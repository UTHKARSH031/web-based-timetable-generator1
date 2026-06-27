import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { timetables } from '../api/client'

export default function TimetablesList() {
  const [items, setItems] = useState([])

  useEffect(() => {
    timetables.list().then(({ data }) => setItems(data.timetables || []))
  }, [])

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <h1>Timetables</h1>
        <Link to="/generate" className="btn btn-primary">Generate New</Link>
      </div>
      <div className="card">
        <table>
          <thead>
            <tr><th>Name</th><th>Status</th><th>Fitness</th><th>Classes</th><th>Conflicts</th><th></th></tr>
          </thead>
          <tbody>
            {items.map((t) => (
              <tr key={t.id}>
                <td>{t.name}</td>
                <td><span className={`badge badge-${t.status}`}>{t.status}</span></td>
                <td>{t.fitness_score?.toFixed?.(1)}</td>
                <td>{t.total_classes_scheduled}</td>
                <td>{t.conflict_count}</td>
                <td><Link to={`/timetables/${t.id}`}>View</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
