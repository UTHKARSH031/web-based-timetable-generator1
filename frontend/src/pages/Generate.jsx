import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { semesters, timetables } from '../api/client'

const Generate = () => {
  const [sems, setSems] = useState([])
  const [semesterId, setSemesterId] = useState('')
  const [numAlternatives, setNumAlternatives] = useState(1)
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    semesters.list()
      .then(({ data }) => {
        const semesterList = data.semesters || []
        setSems(semesterList)
        if (semesterList.length > 0) {
          setSemesterId(String(semesterList[0].id))
        }
      })
      .catch((err) => {
        setError('Failed to fetch semesters')
      })
  }, [])

  const handleGenerate = async (e) => {
    e.preventDefault()
    if (!semesterId) {
      setError('Please select a semester')
      return
    }
    setLoading(true)
    setSuccess(false)
    setError('')
    try {
      await timetables.generate({
        semester_id: Number(semesterId),
        num_alternatives: Number(numAlternatives)
      })
      setSuccess(true)
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to generate timetable')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ maxWidth: 600, margin: '0 auto' }}>
      <h1 style={{ marginBottom: '1.5rem' }}>Generate Timetable</h1>
      
      {error && (
        <div className="alert alert-error" style={{ marginBottom: '1.5rem' }}>
          {error}
        </div>
      )}
      
      {success && (
        <div className="alert alert-success" style={{ marginBottom: '1.5rem' }}>
          Timetables generated successfully!{' '}
          <Link to="/timetables" style={{ color: 'white', textDecoration: 'underline', fontWeight: 600 }}>
            View Timetables
          </Link>
        </div>
      )}

      <div className="card">
        <form onSubmit={handleGenerate}>
          <div className="form-group">
            <label className="label">Semester</label>
            <select
              className="input"
              value={semesterId}
              onChange={(e) => setSemesterId(e.target.value)}
              disabled={loading}
              required
            >
              <option value="" disabled>Select Semester</option>
              {sems.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.year})
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="label">Number of Alternatives (1-5)</label>
            <select
              className="input"
              value={numAlternatives}
              onChange={(e) => setNumAlternatives(Number(e.target.value))}
              disabled={loading}
            >
              {[1, 2, 3, 4, 5].map((num) => (
                <option key={num} value={num}>
                  {num} Option{num > 1 ? 's' : ''}
                </option>
              ))}
            </select>
          </div>

          <button 
            type="submit" 
            className="btn btn-primary" 
            style={{ width: '100%', justifyContent: 'center', marginTop: '1rem' }}
            disabled={loading}
          >
            {loading ? 'Generating...' : 'Generate Timetables'}
          </button>
        </form>
      </div>
    </div>
  )
}

export default Generate
