import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { timetables } from '../api/client'
import TimetableGrid from '../components/TimetableGrid'

export default function TimetableView() {
  const { id } = useParams()
  const [tt, setTt] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    timetables.get(id).then(({ data }) => setTt(data.timetable)).finally(() => setLoading(false))
  }, [id])

  const approve = async () => {
    await timetables.update(id, { status: 'approved' })
    const { data } = await timetables.get(id)
    setTt(data.timetable)
  }

  const download = async (type) => {
    const fn = type === 'pdf' ? timetables.exportPdf : timetables.exportCsv
    const { data } = await fn(id)
    const url = URL.createObjectURL(data)
    const a = document.createElement('a')
    a.href = url
    a.download = `timetable_${id}.${type === 'pdf' ? 'pdf' : 'csv'}`
    a.click()
  }

  if (loading) return <p>Loading…</p>
  if (!tt) return <p>Not found</p>

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1>{tt.name}</h1>
          <p style={{ color: 'var(--muted)' }}>
            Fitness {tt.fitness_score?.toFixed?.(1)} · {tt.total_classes_scheduled} classes · {tt.conflict_count} conflicts
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          {tt.status !== 'approved' && (
            <button className="btn btn-primary" onClick={approve}>Approve</button>
          )}
          <button className="btn btn-secondary" onClick={() => download('pdf')}>Export PDF</button>
          <button className="btn btn-secondary" onClick={() => download('csv')}>Export CSV</button>
        </div>
      </div>

      <div className="card" style={{ marginBottom: '1.5rem', overflowX: 'auto' }}>
        <TimetableGrid entries={tt.schedule_entries || []} />
      </div>

      {tt.conflicts?.length > 0 && (
        <div className="card">
          <h2 style={{ marginBottom: '1rem', fontSize: '1rem' }}>Conflicts ({tt.conflicts.length})</h2>
          <table>
            <thead><tr><th>Type</th><th>Severity</th><th>Description</th></tr></thead>
            <tbody>
              {tt.conflicts.map((c) => (
                <tr key={c.id}><td>{c.conflict_type}</td><td>{c.severity}</td><td>{c.description}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
