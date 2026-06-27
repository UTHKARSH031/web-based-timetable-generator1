import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { dashboard, timetables } from '../api/client'

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [recent, setRecent] = useState([])

  useEffect(() => {
    dashboard.stats().then(({ data }) => setStats(data.stats)).catch(() => {})
    timetables.list().then(({ data }) => setRecent((data.timetables || []).slice(0, 5))).catch(() => {})
  }, [])

  const cards = stats ? [
    { label: 'Departments', value: stats.departments || 0 },
    { label: 'Faculty', value: stats.faculty || 0 },
    { label: 'Classrooms', value: stats.classrooms || 0 },
    { label: 'Timetables', value: stats.timetables?.total || 0 },
  ] : []

  return (
    <div>
      <h1 style={{ marginBottom: '0.5rem' }}>Dashboard</h1>
      <p style={{ color: 'var(--muted)', marginBottom: '2rem' }}>Overview of your scheduling system</p>

      <div className="grid-4" style={{ marginBottom: '2rem' }}>
        {cards.map((c) => (
          <div key={c.label} className="card">
            <div style={{ fontSize: '2rem', fontWeight: 700 }}>{c.value}</div>
            <div style={{ color: 'var(--muted)', fontSize: '0.85rem' }}>{c.label}</div>
          </div>
        ))}
      </div>

      <div className="grid-2">
        <div className="card">
          <h2 style={{ marginBottom: '1rem', fontSize: '1.1rem' }}>Quick Actions</h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            <Link to="/generate" className="btn btn-primary">Generate Timetable</Link>
            <Link to="/faculty" className="btn btn-secondary">Manage Faculty</Link>
            <Link to="/subjects" className="btn btn-secondary">Manage Subjects</Link>
          </div>
        </div>
        <div className="card">
          <h2 style={{ marginBottom: '1rem', fontSize: '1.1rem' }}>Recent Timetables</h2>
          {recent.length === 0 ? (
            <p style={{ color: 'var(--muted)' }}>No timetables yet. Generate one to get started.</p>
          ) : (
            <table>
              <thead><tr><th>Name</th><th>Status</th><th>Fitness</th></tr></thead>
              <tbody>
                {recent.map((t) => (
                  <tr key={t.id}>
                    <td><Link to={`/timetables/${t.id}`}>{t.name}</Link></td>
                    <td><span className={`badge badge-${t.status}`}>{t.status}</span></td>
                    <td>{t.fitness_score?.toFixed?.(1) ?? t.fitness_score}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  )
}
