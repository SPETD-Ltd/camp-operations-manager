import { useCallback, useEffect, useMemo, useState, type FormEvent, type ReactNode } from 'react'
import {
  Activity, AlertCircle, ArrowRight,
  Bell, Boxes, Building2, CalendarDays, Check, ChevronDown, ChevronRight,
  ClipboardList, Command, Compass, Factory, FileText, Gauge, HardHat,
  LayoutDashboard, LogOut, Menu, Settings2,
  ShieldCheck, Truck, Users, Wrench, X,
} from 'lucide-react'
import './App.css'

type Company = { id: string; code: string; name: string }
type Project = {
  id: string; code: string; name: string; status: string; is_active: boolean
  priority: string; start_date?: string | null; end_date?: string | null
}
type Site = { id: string; code: string; name: string; is_active: boolean }
type User = { id: string; username: string; email?: string | null }

const navGroups = [
  { label: 'WORKSPACE', items: [
    { label: 'Overview', icon: LayoutDashboard },
    { label: 'Projects', icon: Building2 },
    { label: 'People & teams', icon: Users },
    { label: 'Work planning', icon: ClipboardList },
  ]},
  { label: 'OPERATIONS', items: [
    { label: 'Machinery', icon: Wrench },
    { label: 'Inventory', icon: Boxes },
    { label: 'Transport', icon: Truck },
    { label: 'Training', icon: HardHat },
  ]},
  { label: 'MANAGEMENT', items: [
    { label: 'Reports', icon: FileText },
    { label: 'Administration', icon: Settings2 },
  ]},
]

async function api<T>(path: string, token: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
      ...init?.headers,
    },
  })
  if (response.status === 204) return undefined as T
  const body = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = typeof body.detail === 'string' ? body.detail : 'The request could not be completed.'
    throw new Error(detail)
  }
  return body as T
}

function dateLabel() {
  return new Intl.DateTimeFormat('en', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(new Date())
}

function statusLabel(status: string) {
  return status.replaceAll('_', ' ').replace(/\b\w/g, c => c.toUpperCase())
}

function Login({ onLogin }: { onLogin: (token: string) => Promise<void> }) {
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setBusy(true); setError('')
    try {
      const response = await fetch('/api/v1/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ identifier, password }),
      })
      const body = await response.json()
      if (!response.ok) throw new Error(body.detail || 'Unable to sign in.')
      await onLogin(body.access_token)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to sign in.')
    } finally { setBusy(false) }
  }
  return (
    <main className="login-shell">
      <section className="login-art">
        <div className="login-brand"><span className="brand-mark"><Command size={21}/></span><span>CAMP<span className="brand-light">OPS</span></span></div>
        <div className="login-art-copy">
          <span className="eyebrow">OPERATIONS, IN ONE PLACE</span>
          <h1>Clarity for<br/><em>the work ahead.</em></h1>
          <p>One company. Every site. A clear view of what is happening and what needs attention.</p>
        </div>
        <div className="login-art-footer"><span>PRIVATE COMPANY SYSTEM</span><span>EST. 2026</span></div>
      </section>
      <section className="login-panel">
        <div className="login-panel-inner">
          <span className="eyebrow green">WELCOME BACK</span>
          <h2>Sign in to CampOps</h2>
          <p className="muted">Use your company account to continue.</p>
          <form onSubmit={submit} className="login-form">
            <label>Username or email<input autoComplete="username" autoFocus value={identifier} onChange={e => setIdentifier(e.target.value)} placeholder="Enter your username" required /></label>
            <label>Password<input type="password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Enter your password" required /></label>
            {error && <div className="form-error"><AlertCircle size={16}/>{error}</div>}
            <button className="primary-button login-button" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}<ArrowRight size={17}/></button>
          </form>
          <div className="login-security"><ShieldCheck size={16}/><span>Secure company access · Your session is protected</span></div>
        </div>
        <div className="login-copyright">CAMP OPERATIONS MANAGER <span>•</span> PRIVATE ACCESS</div>
      </section>
    </main>
  )
}

function App() {
  const [token, setToken] = useState<string | null>(() => sessionStorage.getItem('campops_token'))
  const [user, setUser] = useState<User | null>(null)
  const [company, setCompany] = useState<Company | null>(null)
  const [projects, setProjects] = useState<Project[]>([])
  const [sites, setSites] = useState<Site[]>([])
  const [employees, setEmployees] = useState<{ id: string; is_active: boolean }[]>([])
  const [page, setPage] = useState('Overview')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [mobileNav, setMobileNav] = useState(false)
  const [refreshing, setRefreshing] = useState(false)

  const loadWorkspace = useCallback(async (activeToken: string) => {
    setError('')
    const me = await api<User>('/api/v1/auth/me', activeToken)
    const companies = await api<Company[]>('/api/v1/companies', activeToken)
    setUser(me)
    if (!companies.length) throw new Error('Your account has no company access. Ask an administrator to review your membership.')
    const selected = companies.find(c => c.code === 'SPETD') || companies[0]
    setCompany(selected)
    const [projectRows, siteRows, employeeRows] = await Promise.all([
      api<Project[]>(`/api/v1/companies/${selected.id}/projects`, activeToken),
      api<Site[]>(`/api/v1/companies/${selected.id}/sites`, activeToken),
      api<{ id: string; is_active: boolean }[]>(`/api/v1/employees?company_id=${selected.id}&limit=200`, activeToken),
    ])
    setProjects(projectRows)
    setSites(siteRows)
    setEmployees(employeeRows)
  }, [])

  const signIn = async (newToken: string) => {
    await loadWorkspace(newToken)
    sessionStorage.setItem('campops_token', newToken)
    setToken(newToken)
  }

  const signOut = async () => {
    if (token) { try { await api('/api/v1/auth/logout', token, { method: 'POST' }) } catch { /* local session is still cleared */ } }
    sessionStorage.removeItem('campops_token')
    setToken(null); setUser(null); setCompany(null); setProjects([]); setSites([]); setEmployees([])
  }

  const refresh = async () => {
    if (!token) return
    setRefreshing(true)
    try { await loadWorkspace(token) } catch (err) { setError(err instanceof Error ? err.message : 'Refresh failed.') }
    finally { setRefreshing(false) }
  }

  useEffect(() => {
    if (!token) { setLoading(false); return }
    loadWorkspace(token).catch(err => {
      sessionStorage.removeItem('campops_token'); setToken(null)
      setError(err instanceof Error ? err.message : 'Session expired.')
    }).finally(() => setLoading(false))
  }, [token, loadWorkspace])

  const activeProjects = useMemo(() => projects.filter(p => p.is_active && !['completed', 'abandoned'].includes(p.status)), [projects])
  const activeEmployees = useMemo(() => employees.filter(e => e.is_active), [employees])
  const attentionProjects = useMemo(() => activeProjects.filter(p => ['suspended', 'at_risk'].includes(p.status) || p.priority === 'high'), [activeProjects])

  if (!token) return <Login onLogin={signIn}/>
  if (loading || !user || !company) return <div className="boot-screen"><div className="boot-mark"><Command size={24}/></div><span>Preparing your workspace…</span></div>

  const pageTitle = page === 'Overview' ? 'Company overview' : page
  const isProjects = page === 'Projects'

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`}>
        <div className="sidebar-brand">
          <span className="brand-mark"><Command size={19}/></span>
          <span className="brand-name">CAMP<span>OPS</span><small>OPERATIONS MANAGER</small></span>
          <button className="mobile-close" onClick={() => setMobileNav(false)} aria-label="Close menu"><X size={18}/></button>
        </div>
        <div className="company-switcher">
          <div className="company-avatar">S</div>
          <div className="company-details"><strong>{company.name}</strong><span>{company.code} · Company workspace</span></div>
          <ChevronDown size={15}/>
        </div>
        <nav className="main-nav">
          {navGroups.map(group => <div className="nav-group" key={group.label}>
            <div className="nav-label">{group.label}</div>
            {group.items.map(item => {
              const Icon = item.icon
              return <button key={item.label} className={`nav-item ${page === item.label ? 'active' : ''}`} onClick={() => { setPage(item.label); setMobileNav(false) }}>
                <Icon size={18} strokeWidth={1.8}/><span>{item.label}</span>{item.label === 'Projects' && <span className="nav-count">{activeProjects.length}</span>}
              </button>
            })}
          </div>)}
        </nav>
        <div className="sidebar-bottom">
          <div className="connection-card"><span className="connection-dot"/><div><strong>Connected</strong><small>Live company database</small></div><Check size={15}/></div>
          <button className="profile-row" onClick={signOut}>
            <div className="profile-avatar">{(user.username[0] || 'U').toUpperCase()}</div>
            <div className="profile-info"><strong>{user.username}</strong><span>General management</span></div>
            <LogOut size={17}/>
          </button>
        </div>
      </aside>
      {mobileNav && <button className="nav-scrim" onClick={() => setMobileNav(false)} aria-label="Close navigation"/>}
      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left"><button className="mobile-menu" onClick={() => setMobileNav(true)} aria-label="Open menu"><Menu size={20}/></button><div className="breadcrumbs"><span>Workspace</span><ChevronRight size={14}/><strong>{pageTitle}</strong></div></div>
          <div className="topbar-right"><div className="date-chip"><CalendarDays size={15}/>{dateLabel()}</div><button className="icon-button" title="Refresh data" onClick={refresh}><Activity size={18} className={refreshing ? 'spin' : ''}/></button><button className="notification-button" title="Notifications"><Bell size={18}/><i/></button><div className="top-user">{user.username.slice(0,1).toUpperCase()}</div></div>
        </header>
        <div className="page-content">
          {error && <div className="alert-banner"><AlertCircle size={17}/><span>{error}</span><button onClick={() => setError('')}><X size={16}/></button></div>}
          {page === 'Overview' ? (
            <>
              <section className="welcome-row">
                <div><span className="eyebrow green">{new Intl.DateTimeFormat('en', { weekday: 'long' }).format(new Date()).toUpperCase()} BRIEFING</span><h1>Good to have you back.</h1><p>Here’s the operational picture across {company.name}.</p></div>
                <button className="outline-button" onClick={refresh}><Activity size={16}/>Refresh overview</button>
              </section>
              <section className="hero-panel">
                <div className="hero-copy"><span className="hero-kicker"><span className="live-pulse"/> COMPANY OPERATIONS</span><h2>One clear view.<br/><em>Every moving part.</em></h2><p>Your operational overview, bringing projects, people and sites into one place.</p><button className="hero-link" onClick={() => setPage('Projects')}>Explore projects <ArrowRight size={16}/></button></div>
                <div className="hero-visual" aria-hidden="true"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="visual-core"><Command size={34}/></div><div className="visual-node node-a"><Building2 size={18}/></div><div className="visual-node node-b"><Users size={18}/></div><div className="visual-node node-c"><Gauge size={18}/></div><div className="visual-node node-d"><Boxes size={18}/></div></div>
                <div className="hero-foot"><span>SPETD · COMPANY-WIDE</span><span>OPERATIONAL CONTROL CENTRE</span></div>
              </section>
              <section className="section-heading"><div><span className="eyebrow">THE BIG PICTURE</span><h2>At a glance</h2></div><span className="section-note">Live records · Updated just now</span></section>
              <section className="metric-grid">
                <Metric icon={<Building2/>} label="Active projects" value={activeProjects.length} note={projects.length ? `${projects.length} total project records` : 'No projects registered yet'} tone="green" trend="—"/>
                <Metric icon={<Users/>} label="Active workforce" value={activeEmployees.length} note={employees.length ? `${employees.length} employee records` : 'Employee register is ready'} tone="sage" trend="—"/>
                <Metric icon={<Compass/>} label="Operating sites" value={sites.filter(s => s.is_active).length} note={sites.length ? `${sites.length} site records` : 'Sites can be configured'} tone="sand" trend="—"/>
                <Metric icon={<ShieldCheck/>} label="Needs attention" value={attentionProjects.length} note="Project-level exceptions" tone="rose" trend="—"/>
              </section>
              <section className="lower-grid">
                <div className="surface-card projects-card">
                  <div className="card-heading"><div><span className="eyebrow">DELIVERY</span><h3>Project pulse</h3></div><button className="text-link" onClick={() => setPage('Projects')}>All projects <ArrowRight size={15}/></button></div>
                  {projects.length ? <div className="project-list">{projects.slice(0,5).map(project => <div className="project-row" key={project.id}><div className="project-symbol"><Factory size={18}/></div><div className="project-name"><strong>{project.name}</strong><span>{project.code} · {statusLabel(project.status)}</span></div><span className={`priority-pill priority-${project.priority}`}>{statusLabel(project.priority)} priority</span><ChevronRight size={16} className="row-chevron"/></div>)}</div> : <EmptyState icon={<Building2 size={21}/>} title="Your project board is ready" text="Projects will appear here as soon as they are registered." action="Open projects" onAction={() => setPage('Projects')}/>}
                </div>
                <div className="surface-card sites-card">
                  <div className="card-heading"><div><span className="eyebrow">LOCATIONS</span><h3>Company sites</h3></div><span className="tiny-tag">{sites.length} SITES</span></div>
                  {sites.length ? <div className="site-list">{sites.slice(0,4).map(site => <div className="site-row" key={site.id}><div className="site-icon"><Building2 size={17}/></div><div><strong>{site.name}</strong><span>{site.code}</span></div><span className={`site-status ${site.is_active ? 'site-active' : ''}`}>{site.is_active ? 'Active' : 'Inactive'}</span></div>)}</div> : <EmptyState icon={<Compass size={21}/>} title="No sites configured" text="Camp and operating locations will be listed here."/>}
                  <div className="site-card-footer"><span>ONE COMPANY</span><span className="footer-dot"/> <span>MULTIPLE LOCATIONS</span></div>
                </div>
              </section>
              <section className="bottom-strip"><div className="strip-icon"><ShieldCheck size={18}/></div><div><strong>Company systems are connected</strong><span>You're viewing live records from the Camp Operations database.</span></div><span className="strip-status"><i/> HEALTHY</span></section>
            </>
          ) : isProjects ? (
            <ProjectsPage projects={projects} onRefresh={refresh} refreshing={refreshing}/>
          ) : (
            <section className="module-placeholder">
              <div className="placeholder-icon"><Command size={28}/></div><span className="eyebrow green">WORKSPACE MODULE</span><h1>{page}</h1><p>This workspace is being connected to its live operational records. The navigation and shared design system are in place.</p><button className="outline-button" onClick={() => setPage('Overview')}><ArrowRight size={16}/>Back to overview</button>
            </section>
          )}
          <footer className="page-footer"><span>CAMP OPERATIONS MANAGER <b>·</b> PRIVATE COMPANY SYSTEM</span><span>BUILD 0.1.0 <b>·</b> API v1</span></footer>
        </div>
      </main>
    </div>
  )
}

function Metric({ icon, label, value, note, tone, trend }: { icon: ReactNode; label: string; value: number; note: string; tone: string; trend: string }) {
  return <article className="metric-card"><div className={`metric-icon ${tone}`}>{icon}</div><span className="metric-trend">{trend}</span><span className="metric-label">{label}</span><strong className="metric-value">{value.toLocaleString('en')}</strong><span className="metric-note">{note}</span></article>
}

function EmptyState({ icon, title, text, action, onAction }: { icon: ReactNode; title: string; text: string; action?: string; onAction?: () => void }) {
  return <div className="empty-state"><div className="empty-icon">{icon}</div><strong>{title}</strong><p>{text}</p>{action && onAction && <button className="text-link" onClick={onAction}>{action}<ArrowRight size={14}/></button>}</div>
}

function ProjectsPage({ projects, onRefresh, refreshing }: { projects: Project[]; onRefresh: () => void; refreshing: boolean }) {
  const [filter, setFilter] = useState('all')
  const filtered = projects.filter(p => filter === 'all' || p.status === filter)
  return <><section className="welcome-row"><div><span className="eyebrow green">PROJECT DELIVERY</span><h1>Projects</h1><p>Project identity, status and priority across the company.</p></div><button className="outline-button" onClick={onRefresh}><Activity size={16} className={refreshing ? 'spin' : ''}/>Refresh</button></section>
    <section className="project-summary-row"><div className="summary-tile"><span>Total projects</span><strong>{projects.length}</strong></div><div className="summary-tile"><span>In progress</span><strong>{projects.filter(p => p.status === 'in_progress').length}</strong></div><div className="summary-tile"><span>Suspended</span><strong>{projects.filter(p => p.status === 'suspended').length}</strong></div><div className="summary-tile"><span>Completed</span><strong>{projects.filter(p => p.status === 'completed').length}</strong></div></section>
    <section className="surface-card full-project-card"><div className="card-heading"><div><span className="eyebrow">REGISTER</span><h3>Project register</h3></div><div className="filter-row">{['all','planned','in_progress','suspended','completed'].map(f => <button key={f} className={filter === f ? 'filter-active' : ''} onClick={() => setFilter(f)}>{f === 'all' ? 'All' : statusLabel(f)}</button>)}</div></div>
    {filtered.length ? <div className="table-wrap"><table><thead><tr><th>PROJECT</th><th>STATUS</th><th>PRIORITY</th><th>START DATE</th><th>END DATE</th></tr></thead><tbody>{filtered.map(p => <tr key={p.id}><td><div className="table-project"><span><Factory size={17}/></span><div><strong>{p.name}</strong><small>{p.code}</small></div></div></td><td><span className={`status-pill status-${p.status}`}>{statusLabel(p.status)}</span></td><td>{statusLabel(p.priority)}</td><td>{p.start_date || '—'}</td><td>{p.end_date || '—'}</td></tr>)}</tbody></table></div> : <EmptyState icon={<Building2 size={22}/>} title={filter === 'all' ? 'No projects yet' : `No ${statusLabel(filter).toLowerCase()} projects`} text="When projects are added to the company register, they will appear here."/>}
    </section>
  </>
}

export default App
