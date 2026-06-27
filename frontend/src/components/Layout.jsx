import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import './Layout.css' // Import CSS for consistent styling

const navItems = [
  { to: '/', label: 'Dashboard' },
  { to: '/departments', label: 'Departments' },
  { to: '/faculty', label: 'Faculty' },
  { to: '/classrooms', label: 'Classrooms' },
  { to: '/subjects', label: 'Subjects' },
  { to: '/batches', label: 'Batches' },
  { to: '/generate', label: 'Generate' },
  { to: '/timetables', label: 'Timetables' },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="sidebar-logo">Smart Timetable Scheduler</div>
          <div className="sidebar-tagline">SIH 2025</div>
        </div>
        <nav className="sidebar-nav">
          {navItems.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="user-info">
            <span className="user-username">{user?.username || 'Guest'}</span>
            <span className="user-role">({user?.role || 'User'})</span>
          </div>
          <button className="btn btn-sm btn-secondary" onClick={() => {
            logout()
            navigate('/login')
          }}>
            Logout
          </button>
        </div>
      </aside>
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  )
}