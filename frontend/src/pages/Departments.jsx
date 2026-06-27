import { useEffect, useState } from 'react'
import { departments as deptApi } from '../api/client'

export default function Departments() {
  const [items, setItems] = useState([])
  const [form, setForm] = useState({ name: '', code: '', shift_preference: 'both' })
  const [msg, setMsg] = useState('')

  const load = () => deptApi.list().then(({ data }) => setItems(data.departments || []))

  useEffect(() => { load() }, [])

  const submit = async (e) => {
    e.preventDefault()
    try {
      await deptApi.create(form)
      setMsg('Department created')
      setForm({ name: '', code: '', shift_preference: 'both' })
      load()
    } catch (err) {
      setMsg(err.response?.data?.message || 'Error')
    }
  }

  return (
    <div>
      <h1 style={{ marginBottom: '1.5rem' }}>Departments</h1>
      {msg && <div className="alert alert-success">{typeof msg === 'string' ? msg : JSON.stringify(msg)}</div>}
      <div className="grid-2">
        <div className="card">
          <h2 style={{ marginBottom: '1rem', fontSize: '1rem' }}>Add Department</h2>
          <form onSubmit={submit}>
            <div className="form-group">
              <label className="label">Name</label>
              <input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="label">Code</label>
              <input className="input" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} required />
            </div>
            <button className="btn btn-primary" type="submit">Create</button>
          </form>
        </div>
        <div className="card">
          <table>
            <thead><tr><th>Code</th><th>Name</th><th>Shift</th></tr></thead>
            <tbody>
              {items.map((d) => (
                <tr key={d.id}><td>{d.code}</td><td>{d.name}</td><td>{d.shift_preference}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
