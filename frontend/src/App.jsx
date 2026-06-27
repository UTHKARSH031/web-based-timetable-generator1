import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, ProtectedRoute } from './context/AuthContext'
import Layout from './components/Layout'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Departments from './pages/Departments'
import Faculty from './pages/Faculty'
import Classrooms from './pages/Classrooms'
import Subjects from './pages/Subjects'
import Batches from './pages/Batches'
import Generate from './pages/Generate'
import TimetablesList from './pages/TimetablesList'
import TimetableView from './pages/TimetableView'

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<ProtectedRoute><Layout /></ProtectedRoute>}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/departments" element={<Departments />} />
            <Route path="/faculty" element={<Faculty />} />
            <Route path="/classrooms" element={<Classrooms />} />
            <Route path="/subjects" element={<Subjects />} />
            <Route path="/batches" element={<Batches />} />
            <Route path="/generate" element={<Generate />} />
            <Route path="/timetables" element={<TimetablesList />} />
            <Route path="/timetables/:id" element={<TimetableView />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
