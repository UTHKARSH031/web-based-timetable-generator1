import { useEffect, useState } from 'react'
import { faculty as facultyApi, departments as deptApi } from '../api/client'

export default function FacultyPage() {
  const [items, setItems] = useState([])
  const [depts, setDepts] = useState([])
  const [form, setForm] = useState({ name: '', email: '', department_id: '', max_hours_per_day: 6 })

  useEffect(() => {
    facultyApi.list().then(({ data }) => setItems(data.faculty || []))
    deptApi.list().then(({ data }) => setDepts(data.departments || []))
  }, [])

  const submit = async (e) => {
    e.preventDefault()
    await facultyApi.create({ ...form, department_id: form.department_id ? Number(form.department_id) : null })
    const { data } = await facultyApi.list()
    setItems(data.faculty || [])
    setForm({ name: '', email: '', department_id: '', max_hours_per_day: 6 })
  }

  return (
    <div>
      <h1 style={{ marginBottom: '1.5rem' }}>Faculty</h1>
      <div className="grid-2">
        <div className="card">
          <h2 style={{ marginBottom: '1rem', fontSize: '1rem' }}>Add Faculty</h2>
          <form onSubmit={submit}>
            <div className="form-group">
              <label className="label">Name</label>
              <input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="label">Email</label>
              <input className="input" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div className="form-group">
              <label className="label">Department</label>
              <select className="input" value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })}>
                <option value="">—</option>
                {depts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
              </select>
            </div>
            <button className="btn btn-primary" type="submit">Create</button>
          </form>
        </div>
        <div className="card">
          <table>
            <thead><tr><th>Name</th><th>Email</th><th>Dept</th><th>Max hrs/day</th></tr></thead>
            <tbody>
              {items.map((f) => (
                <tr key={f.id}>
                  <td>{f.name}</td><td>{f.email}</td><td>{f.department}</td><td>{f.max_hours_per_day}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
