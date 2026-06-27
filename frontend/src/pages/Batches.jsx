import { useEffect, useState } from 'react'
import { batches as batchApi, semesters, departments as deptApi } from '../api/client'

export default function Batches() {
  const [items, setItems] = useState([])
  const [sems, setSems] = useState([])
  const [depts, setDepts] = useState([])
  const [semesterId, setSemesterId] = useState('')
  const [form, setForm] = useState({ name: '', student_count: 60, shift: 'morning', department_id: '' })

  useEffect(() => {
    semesters.list().then(({ data }) => {
      setSems(data.semesters || [])
      if (data.semesters?.[0]) setSemesterId(String(data.semesters[0].id))
    })
    deptApi.list().then(({ data }) => setDepts(data.departments || []))
  }, [])

  useEffect(() => {
    if (semesterId) batchApi.list(semesterId).then(({ data }) => setItems(data.batches || []))
  }, [semesterId])

  const submit = async (e) => {
    e.preventDefault()
    await batchApi.create({
      ...form,
      semester_id: Number(semesterId),
      student_count: Number(form.student_count),
      department_id: form.department_id ? Number(form.department_id) : null,
    })
    batchApi.list(semesterId).then(({ data }) => setItems(data.batches || []))
  }

  return (
    <div>
      <h1 style={{ marginBottom: '1.5rem' }}>Batches</h1>
      <select className="input" style={{ maxWidth: 300, marginBottom: '1rem' }} value={semesterId} onChange={(e) => setSemesterId(e.target.value)}>
        {sems.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
      </select>
      <div className="grid-2">
        <div className="card">
          <form onSubmit={submit}>
            <div className="form-group">
              <label className="label">Name</label>
              <input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="label">Students</label>
              <input className="input" type="number" value={form.student_count} onChange={(e) => setForm({ ...form, student_count: e.target.value })} />
            </div>
            <div className="form-group">
              <label className="label">Shift</label>
              <select className="input" value={form.shift} onChange={(e) => setForm({ ...form, shift: e.target.value })}>
                <option value="morning">Morning</option>
                <option value="evening">Evening</option>
              </select>
            </div>
            <button className="btn btn-primary" type="submit">Add Batch</button>
          </form>
        </div>
        <div className="card">
          <table>
            <thead><tr><th>Name</th><th>Students</th><th>Shift</th></tr></thead>
            <tbody>
              {items.map((b) => <tr key={b.id}><td>{b.name}</td><td>{b.student_count}</td><td>{b.shift}</td></tr>)}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
