import { useEffect, useState } from 'react'
import { subjects as subjApi, semesters, faculty as facultyApi } from '../api/client'

export default function Subjects() {
  const [items, setItems] = useState([])
  const [sems, setSems] = useState([])
  const [facList, setFacList] = useState([])
  const [semesterId, setSemesterId] = useState('')
  const [form, setForm] = useState({ name: '', code: '', semester_id: '', theory_hours_per_week: 3, faculty_id: '' })

  useEffect(() => {
    semesters.list().then(({ data }) => {
      setSems(data.semesters || [])
      if (data.semesters?.[0]) setSemesterId(String(data.semesters[0].id))
    })
    facultyApi.list().then(({ data }) => setFacList(data.faculty || []))
  }, [])

  useEffect(() => {
    if (semesterId) subjApi.list(semesterId).then(({ data }) => setItems(data.subjects || []))
  }, [semesterId])

  const submit = async (e) => {
    e.preventDefault()
    await subjApi.create({
      ...form,
      semester_id: Number(form.semester_id || semesterId),
      faculty_id: form.faculty_id ? Number(form.faculty_id) : null,
      theory_hours_per_week: Number(form.theory_hours_per_week),
    })
    subjApi.list(semesterId).then(({ data }) => setItems(data.subjects || []))
  }

  return (
    <div>
      <h1 style={{ marginBottom: '1.5rem' }}>Subjects</h1>
      <div style={{ marginBottom: '1rem' }}>
        <label className="label">Semester</label>
        <select className="input" style={{ maxWidth: 300 }} value={semesterId} onChange={(e) => setSemesterId(e.target.value)}>
          {sems.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
      </div>
      <div className="grid-2">
        <div className="card">
          <form onSubmit={submit}>
            <div className="form-group">
              <label className="label">Name</label>
              <input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="label">Code</label>
              <input className="input" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} required />
            </div>
            <div className="form-group">
              <label className="label">Theory hrs/week</label>
              <input className="input" type="number" value={form.theory_hours_per_week} onChange={(e) => setForm({ ...form, theory_hours_per_week: e.target.value })} />
            </div>
            <div className="form-group">
              <label className="label">Faculty</label>
              <select className="input" value={form.faculty_id} onChange={(e) => setForm({ ...form, faculty_id: e.target.value })}>
                <option value="">—</option>
                {facList.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
              </select>
            </div>
            <button className="btn btn-primary" type="submit">Add Subject</button>
          </form>
        </div>
        <div className="card">
          <table>
            <thead><tr><th>Code</th><th>Name</th><th>Hrs</th><th>Faculty</th></tr></thead>
            <tbody>
              {items.map((s) => (
                <tr key={s.id}><td>{s.code}</td><td>{s.name}</td><td>{s.theory_hours_per_week}</td><td>{s.faculty_name}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
