import { useEffect, useState } from 'react'
import { classrooms as roomApi } from '../api/client'

export default function Classrooms() {
  const [items, setItems] = useState([])
  const [form, setForm] = useState({ name: '', capacity: 60, room_type: 'lecture' })

  const load = () => roomApi.list().then(({ data }) => setItems(data.classrooms || []))
  useEffect(() => { load() }, [])

  const submit = async (e) => {
    e.preventDefault()
    await roomApi.create({ ...form, capacity: Number(form.capacity) })
    load()
    setForm({ name: '', capacity: 60, room_type: 'lecture' })
  }

  return (
    <div>
      <h1 style={{ marginBottom: '1.5rem' }}>Classrooms</h1>
      <div className="grid-2">
        <div className="card">
          <form onSubmit={submit}>
            <div className="form-group">
              <label className="label">Name</label>
              <input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="label">Capacity</label>
              <input className="input" type="number" value={form.capacity} onChange={(e) => setForm({ ...form, capacity: e.target.value })} required />
            </div>
            <button className="btn btn-primary" type="submit">Add Classroom</button>
          </form>
        </div>
        <div className="card">
          <table>
            <thead><tr><th>Name</th><th>Capacity</th><th>Type</th></tr></thead>
            <tbody>
              {items.map((r) => <tr key={r.id}><td>{r.name}</td><td>{r.capacity}</td><td>{r.room_type}</td></tr>)}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
