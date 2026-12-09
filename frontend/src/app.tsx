import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Activity, Bell, ChartNoAxesColumn, ChevronDown, Database, FlaskConical, FolderKanban, House, ListChecks, LogIn, ShieldCheck, Table2, Upload } from 'lucide-react'
import { Link, Navigate, NavLink, Outlet, Route, Routes, useLocation, useMatch, useNavigate, useOutletContext, useParams } from 'react-router-dom'
import { ApiError, type Role, type Session, type TreApi, type User } from './api/types'
import { integrationRoutes, isRole, ownsProject, workspaces, type NavigationItem } from './roles'
import { PageTitle, State, errorMessage, useResource } from './ui'
import { AccessRequest, Catalogue, DatasetMetadata, DiscoverDatasets, DiscoveryDetail, Home, Projects, ProjectWorkspace, Requests, canExplore } from './catalogue'
import { Analysis } from './explore'
import { GovernedDownload } from './download'
import { accountLabels, AccountLayout, AccountProfile, ApplicationStatus, Registration, VerifyEmail } from './accounts'
import { ExportQueue } from './airlock'
import { CoordinatorDatasets, IntakePage, ReviewQueue, ReviewRequest, UploadDataset } from './workflow-pages'
import { ActivityPage } from './activity'
import signInNetwork from './sign-in-network.svg'
import './sign-in.css'

const workflowPages = {
  'S-03': <UploadDataset />, 'S-04': <IntakePage step="check" />, 'S-05': <IntakePage step="terms" />,
  'S-06': <IntakePage step="prepare" />, 'S-09': <ReviewQueue />, 'S-09b': <ReviewRequest />, 'S-13': <ExportQueue />,
}

export const projectUrl = (project: string) => '/projects/' + encodeURIComponent(project)
export const datasetUrl = (project: string, dataset: string) => projectUrl(project) + '/datasets/' + encodeURIComponent(dataset)

type Context = {
  api: TreApi; user: User; project?: string; dataset?: string; projectTitle?: string; projectOwned: boolean
  select: (project: string, dataset?: string) => void
  onError: (error: unknown) => void
  changed: number; refresh: () => void
}
export const useTre = () => useOutletContext<Context>()

function isRestricted(identity: Session): identity is Exclude<Session, User> {
  return identity.accountStatus !== undefined && identity.accountStatus !== 'Approved'
}

export function App({ api }: { api: TreApi }) {
  const [user, setUser] = useState<User>()
  const [session, setSession] = useState<'loading' | 'ready' | 'guest' | 'error' | 'restricted'>('loading')
  const [restricted, setRestricted] = useState<Exclude<Session, User>>()
  const [error, setError] = useState<unknown>()
  const [signingIn, setSigningIn] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  useLayoutEffect(() => { window.scrollTo(0, 0) }, [location.pathname])
  const applicationPath = useMatch('/account/applications/:applicationId')
  const demo = import.meta.env.DEV && api.demo
  const entryRole = location.pathname.startsWith('/coordinator/') ? 'Coordinator'
    : location.pathname.startsWith('/custodian/') ? 'Custodian'
      : location.pathname.startsWith('/projects') ? 'Researcher' : undefined
  const verify = useCallback(async () => {
    try {
      const identity = await api.me()
      setError(undefined)
      if (identity && isRestricted(identity)) {
        setUser(undefined)
        setRestricted(identity)
        setSession('restricted')
        return
      }
      if (!identity || !('role' in identity) || !isRole(identity.role)) throw new ApiError(403, 'This account has no supported TRE role.')
      setRestricted(undefined)
      setUser(identity)
      setSession('ready')
    } catch (error) {
      setUser(undefined)
      if (error instanceof ApiError && error.status === 401) { setError(undefined); setSession('guest') }
      else {
        setError(error instanceof ApiError && error.status === 404
          ? new ApiError(503, 'The TRE session service is unavailable. Check the API configuration and try again.') : error)
        setSession('error')
      }
    }
  }, [api])

  useEffect(() => { void verify() }, [verify])

  const onError = useCallback((error: unknown) => {
    if (error instanceof ApiError && error.status === 401) {
      setUser(undefined)
      setSession('guest')
      setError(error)
    }
  }, [])

  async function authenticate(role?: Role) {
    setSigningIn(true)
    setError(undefined)
    try {
      if (import.meta.env.DEV && api.demo && role && api.signInDemo) await api.signInDemo(role)
      else await api.signIn()
      if (demo) await verify()
    } catch (error) { setError(error) }
    finally { setSigningIn(false) }
  }

  async function signOut() {
    try { await api.signOut() }
    catch (error) {
      if (!(error instanceof ApiError && error.status === 401)) { setError(error); return }
    }
    setUser(undefined)
    setRestricted(undefined)
    setSession('guest')
    setError(undefined)
    navigate({ pathname: '/sign-in', search: demo ? location.search : '' }, { replace: true })
  }

  async function switchPersona(role: Role) {
    navigate({ pathname: '/', search: location.search.startsWith('?scenario=') ? location.search : '' })
    await authenticate(role)
  }

  if (location.pathname === '/account/request') return <Registration api={api.accounts} demo={demo} />
  if (location.pathname === '/account/verify') return <VerifyEmail api={api.accounts} />
  if (applicationPath) return <Routes><Route path="/account/applications/:applicationId" element={
    <ApplicationStatus key={applicationPath.params.applicationId} api={api.accounts} demo={demo} onActivate={verify} />
  } /></Routes>

  if (session === 'restricted' && restricted) {
    return <AccountLayout>
      <h1>Workspace access restricted</h1>
      <p role="alert">{accountLabels[restricted.accountStatus] ?? 'Account status unavailable'}. Workspace access requires an approved account and an assigned role.</p>
      {restricted.reason && <p>{restricted.reason}</p>}
      <div className="actions">
        {restricted.applicationId && <Link className="button" to={'/account/applications/' + encodeURIComponent(restricted.applicationId)}>View application status</Link>}
        <button onClick={() => void verify()}>Check account status</button>
        <button onClick={() => void signOut()}>Sign out</button>
      </div>
    </AccountLayout>
  }

  if (session !== 'ready' || !user) {
    const screen = entryRole === 'Coordinator' ? 'S-01' : entryRole === 'Custodian' ? 'S-01c' : 'S-01b'
    return <main className="institution-sign-in" data-screen={screen}>
      <div className="sign-in-mobile-brand"><Brand /></div>
      <section className="sign-in-auth" aria-labelledby="sign-in-title">
        <div className="sign-in-content">
          <span className="sign-in-emblem" aria-hidden="true"><ShieldCheck size={25} /></span>
          <h1 id="sign-in-title">{entryRole ? workspaces[entryRole].label + ' sign-in' : 'Welcome'}</h1>
          <p className="sign-in-intro">Access your institutional research workspace.</p>
          {session === 'loading' && <State loading />}
          {session === 'error' && <State error={error} retry={() => { setSession('loading'); void verify() }} />}
          {session === 'guest' && <>
            {error !== undefined && <p className="sign-in-error" role="alert">{errorMessage(error)}</p>}
            <button className="primary sign-in-action" disabled={signingIn} onClick={() => void authenticate()}><LogIn size={17} aria-hidden="true" />{demo ? 'Sign in as demo researcher' : 'Sign in with your institution'}</button>
            {signingIn && <p className="sign-in-note" role="status">Opening sign-in…</p>}
            <div className="sign-in-divider" aria-hidden="true" />
            <Link className="button sign-in-action sign-in-secondary" to="/account/request">Request an account</Link>
            <p className="sign-in-note">New applicants must verify their email and complete institutional verification before accessing the research environment.</p>
            <p className="sign-in-recovery"><strong>Having trouble signing in?</strong> Recover your credentials through your institution’s sign-in service.</p>
            {demo && <div className="login-demo"><strong>Demo · Synthetic data</strong><p>Sign-in, access decisions, notifications and downloads are simulated in this workspace.</p>
              <div className="actions demo-roles">
                <button disabled={signingIn} onClick={() => void authenticate('Coordinator')}>Sign in as demo coordinator</button>
                <button disabled={signingIn} onClick={() => void authenticate('Custodian')}>Sign in as demo custodian</button>
              </div>
              <p><a href="/?scenario=clean">Start with no projects</a> · <a href="/">Open sample projects</a></p>
            </div>}</>}
        </div>
      </section>
      <section className="sign-in-story" aria-labelledby="sign-in-story-title">
        <header className="sign-in-brand"><Brand /></header>
        <div className="sign-in-story-content">
          <h2 id="sign-in-story-title">Better data.<br />Trusted access.<br /><span>Global impact.</span></h2>
          <p>Connecting health institutions and researchers through a governed research environment.</p>
          <img className="sign-in-network" src={signInNetwork} alt="" width="600" height="210" />
          <ul className="sign-in-capabilities">
            <li><ShieldCheck size={18} aria-hidden="true" />Governed data access</li>
            <li><Database size={18} aria-hidden="true" />Research-ready datasets</li>
            <li><ChartNoAxesColumn size={18} aria-hidden="true" />Integrated research and analysis</li>
          </ul>
        </div>
      </section>
    </main>
  }

  return <Routes>
    <Route element={<Shell key={user.userId} api={api} user={user} signOut={signOut} switchPersona={switchPersona} onError={onError} error={error} />}>
      <Route index element={user.role === 'Researcher' ? <Home /> : <IntegrationHome role={user.role} />} />
      <Route path="sign-in" element={<Navigate to="/" replace />} />
      <Route path="account/profile" element={<AccountProfile />} />
      <Route element={<RoleRoute role="Researcher" />}>
      <Route path="activity" element={<ActivityPage key="personal" kind="personal" />} />
      <Route path="activity/downloads" element={<ActivityPage key="downloads" kind="downloads" />} />
      <Route path="discover" element={<DiscoverDatasets />} />
      <Route path="discover/:datasetId" element={<DiscoveryDetail />} />
      <Route path="discover/:datasetId/request" element={<DiscoveryDetail requesting />} />
      <Route path="projects" element={<Projects />} />
      <Route path="projects/:projectId" element={<ProjectWorkspace section="overview" />} />
      <Route path="projects/:projectId/analysis" element={<ProjectWorkspace section="analysis" />} />
      <Route path="projects/:projectId/activity" element={<ProjectWorkspace section="activity" />} />
      <Route path="projects/:projectId/datasets" element={<Catalogue />} />
      <Route path="projects/:projectId/requests" element={<Requests />} />
      <Route path="projects/:projectId/datasets/:datasetId" element={<DatasetMetadata />} />
      <Route path="projects/:projectId/datasets/:datasetId/request" element={<AccessRequest />} />
      <Route path="projects/:projectId/datasets/:datasetId/analysis" element={<Analysis />} />
      <Route path="projects/:projectId/datasets/:datasetId/download" element={<GovernedDownload />} />
      </Route>
      <Route element={<RoleRoute role="Coordinator" />}>
        <Route path="coordinator/datasets" element={<CoordinatorDatasets />} />
        <Route path="coordinator/datasets/:datasetId/activity" element={<ActivityPage kind="dataset" />} />
      </Route>
      {integrationRoutes.map(route => <Route key={route.screen} element={<RoleRoute role={route.role} />}>
        <Route path={route.path} element={workflowPages[route.screen]} />
      </Route>)}
      <Route path="*" element={<section className="workspace"><PageTitle title="Workspace not found" /><Link to="/">Return to workspace</Link></section>} />
    </Route>
  </Routes>

}

function RoleRoute({ role }: { role: Role }) {
  const context = useTre()
  if (context.user.role === role) return <Outlet context={context} />
  return <section className="workspace">
    <PageTitle title="Workspace access denied" />
    <section className="panel">
      <State error={new ApiError(403, 'This page requires the ' + workspaces[role].label.toLowerCase() + ' role.')} />
      <div className="panel-body"><Link className="button" to="/">Return to workspace</Link></div>
    </section>
  </section>
}

function IntegrationHome({ role }: { role: Exclude<Role, 'Researcher'> }) {
  const coordinator = role === 'Coordinator'
  return <section className="workspace operations-workspace operations-home">
    <PageTitle title={workspaces[role].title} icon={<FolderKanban size={21} />} />
    <section className="panel integration-workflows">
      <h2>{coordinator ? 'Dataset intake' : 'Dataset access review'}</h2>
      <div className="panel-body">
        <p>{coordinator ? 'Upload a study dataset, review the checks and document local terms before preparation.' : 'Review project-scoped access requests for study datasets.'}</p>
        <div className="actions account-actions"><Link className="button primary" to={coordinator ? '/coordinator/uploads/new' : '/custodian/requests'}>
          {coordinator ? 'Upload dataset' : 'Open review queue'}
        </Link>{coordinator && <Link className="button" to="/coordinator/datasets">My datasets</Link>}</div>
      </div>
    </section>
  </section>
}

function Brand() {
  return <span className="brand"><span className="brand-mark"><FlaskConical size={17} /></span><span>Global Health <b>TRE</b></span></span>
}

function Shell({ api, user, signOut, switchPersona, onError, error }: {
  api: TreApi; user: User; signOut: () => Promise<void>; switchPersona: (role: Role) => Promise<void>; onError: (error: unknown) => void; error: unknown
}) {
  const match = useMatch('/projects/:projectId/*')
  const datasetMatch = useMatch('/projects/:projectId/datasets/:datasetId/*')
  const location = useLocation()
  const workspace = workspaces[user.role]
  const researcher = user.role === 'Researcher'
  const [selected, setSelected] = useState<Pick<Context, 'project' | 'dataset'>>({})
  const select = useCallback((project: string, dataset?: string) => {
    setSelected(previous => previous.project === project && previous.dataset === dataset ? previous : { project, dataset })
  }, [])
  const [changed, setChanged] = useState(0)
  const [popup, setPopup] = useState<'alerts' | 'account'>()
  const alertTrigger = useRef<HTMLButtonElement>(null)
  const accountTrigger = useRef<HTMLButtonElement>(null)
  useEffect(() => { setPopup(undefined) }, [location.key])
  const activeProject = researcher ? match?.params.projectId ?? selected.project : undefined
  const activeDataset = researcher ? datasetMatch?.params.datasetId ?? (activeProject === selected.project ? selected.dataset : undefined) : undefined
  const project = activeProject && match ? projectUrl(activeProject) : undefined
  const dataset = project && activeDataset ? datasetUrl(activeProject!, activeDataset) : undefined
  const activeMode = new URLSearchParams(location.search).get('tab') === 'charts' ? 'Charts' : 'Explore'
  const loadProjects = useCallback((signal: AbortSignal) => researcher ? api.projects(signal) : Promise.resolve([]), [api, researcher])
  const loadNotices = useCallback((signal: AbortSignal) => popup === 'alerts' ? api.notifications(signal) : Promise.resolve([]), [api, popup])
  const projects = useResource(loadProjects, String(changed))
  const notices = useResource(loadNotices, String(changed))
  const loadAnalysisAccess = useCallback((signal: AbortSignal) => project && activeProject && activeDataset
    ? api.metadata(activeProject, activeDataset, signal).then(canExplore, () => false) : Promise.resolve(false),
  [api, project, activeProject, activeDataset])
  const analysisAccess = useResource(loadAnalysisAccess, project + ':' + activeDataset + ':' + changed)
  const currentProject = projects.data?.find(item => item.projectId === activeProject)
  const contextName = currentProject?.title
  const projectOwned = ownsProject(currentProject, user.userId)
  const context: Context = {
    api, user, project: activeProject, dataset: activeDataset, projectTitle: contextName, projectOwned,
    select,
    onError, changed, refresh: () => setChanged(value => value + 1),
  }
  useEffect(() => { if (projects.error || notices.error) onError(projects.error ?? notices.error) }, [projects.error, notices.error, onError])
  const items: { label: NavigationItem; href?: string; Icon: typeof House }[] = [
    { label: 'Home', href: '/', Icon: House },
    { label: 'Projects', href: '/projects', Icon: FolderKanban },
    { label: 'Discover datasets', href: '/discover', Icon: Database },
    { label: 'Datasets', href: project && project + '/datasets', Icon: Database },
    { label: 'Access Requests', href: project && project + '/requests', Icon: ListChecks },
    { label: 'Explore', href: project && (dataset && analysisAccess.data ? dataset + '/analysis' : project + '/analysis'), Icon: Table2 },
    { label: 'Charts', href: project && (dataset && analysisAccess.data ? dataset + '/analysis?tab=charts' : project + '/analysis'), Icon: ChartNoAxesColumn },
    { label: 'My datasets', href: '/coordinator/datasets', Icon: Database },
    { label: 'Upload', href: '/coordinator/uploads/new', Icon: Upload },
    { label: 'Review Queue', href: '/custodian/requests', Icon: ListChecks },
    { label: 'Export Queue', href: '/custodian/exports', Icon: ListChecks },
  ]
  const isActive = (label: string, href: string) => label === 'Charts' || label === 'Explore'
    ? location.pathname === dataset + '/analysis' && label === activeMode
    : location.pathname === href || (label === 'Datasets' && location.pathname === dataset)
      || (label === 'Discover datasets' && location.pathname.startsWith('/discover/'))

  return <div className="authenticated">
    <a className="skip" href="#workspace">Skip to workspace</a>
    <header className="global" onKeyDown={event => {
      if (event.key !== 'Escape' || !popup) return
      const trigger = popup === 'account' ? accountTrigger : alertTrigger
      setPopup(undefined)
      trigger.current?.focus()
    }}
      onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setPopup(undefined) }}>
      <Link to="/" className="brand-link"><Brand /></Link>
      <span className="workspace-name"><FolderKanban size={16} /><span><small>{project ? 'Project workspace' : 'Workspace'}{project && projectOwned && ' · Project owner'}</small><strong>{(project && contextName) || workspace.title}</strong></span></span>
      {(import.meta.env.DEV && api.demo) && <span className="demo-badge">Demo · Synthetic data</span>}
      <div className="global-actions">
        {researcher && <button ref={alertTrigger} aria-label="Notifications" aria-expanded={popup === 'alerts'} onClick={() => setPopup(popup === 'alerts' ? undefined : 'alerts')}><Bell size={17} /></button>}
        <button ref={accountTrigger} className="account" aria-expanded={popup === 'account'} onClick={() => setPopup(popup === 'account' ? undefined : 'account')}>
          <span className="avatar" aria-hidden="true">{user.displayName.split(/\s+/).slice(-2).map(word => word[0]).join('')}</span>
          <span className="account-identity"><strong>{user.displayName}</strong><small>{workspace.label}</small></span><ChevronDown size={13} />
        </button>
      </div>
      {popup === 'alerts' && <section className="popover" aria-label="Notifications"><h2>Notifications</h2>
        {notices.pending || notices.error ? <State loading={notices.pending} error={notices.error} retry={notices.retry} />
          : notices.data?.length ? <ul>{notices.data.map(n => <li key={n.id}>{n.message}<small>{n.createdAt}</small></li>)}</ul>
            : <p>No notifications.</p>}
      </section>}
      {popup === 'account' && <section className="popover account-popover" aria-label="Account controls">
        <button onClick={() => void signOut()}>Sign out</button>
        <Link className="button" to="/account/profile">Account profile</Link>
        {import.meta.env.DEV && api.demo && <div className="demo-controls">
          <h3>Switch demo persona</h3>
          {(Object.keys(workspaces) as Role[]).filter(role => role !== user.role).map(role =>
            <button key={role} onClick={() => { setPopup(undefined); void switchPersona(role) }}>Switch to {role.toLowerCase()}</button>)}
          <button onClick={() => api.resetDemo?.()}>Reset demo</button>
        </div>}
      </section>}
    </header>
    <nav className="toolbar" aria-label="Main navigation">
      {items.filter(item => workspace.navigation.includes(item.label) && (item.label !== 'Export Queue' || !!api.airlock)).map(({ label, href, Icon }) => href
        ? <Link key={label} to={href} aria-current={isActive(label, href) ? 'page' : undefined} onClick={() => setPopup(undefined)}><Icon size={15} />{label}</Link>
        : <span key={label} aria-disabled="true" title={activeProject ? 'Choose a dataset' : 'Choose a project'}><Icon size={15} />{label}</span>)}
    </nav>
    <nav className="tabs workspace-tabs" aria-label="Workspace tabs">
      <NavLink end to="/"><House size={13} /> Home</NavLink>
      {researcher && <NavLink end to="/projects"><FolderKanban size={13} /> Projects</NavLink>}
      {researcher && location.pathname.startsWith('/discover') && <NavLink to="/discover"><Database size={13} /> Discovery</NavLink>}
      {project && <>
        <NavLink end to={project}>Overview</NavLink>
        <NavLink end to={project + '/datasets'}><Database size={13} /> Associated datasets</NavLink>
        <NavLink end to={project + '/requests'}><ListChecks size={13} /> Access requests</NavLink>
        <NavLink end to={project + '/analysis'}><Table2 size={13} /> Analysis</NavLink>
        <NavLink end to={project + '/activity'}><Activity size={13} /> Activity</NavLink>
      </>}
      {user.role === 'Coordinator' && location.pathname.startsWith('/coordinator/') && <NavLink end to="/coordinator/datasets"><Database size={13} /> My datasets</NavLink>}
      {dataset && <NavLink end to={dataset}><Database size={13} /> Dataset details</NavLink>}
      {dataset && location.pathname === dataset + '/request' && <NavLink to={dataset + '/request'}><ListChecks size={13} /> Request access</NavLink>}
      {dataset && location.pathname === dataset + '/analysis' && <Link aria-current="page" to={location.pathname + location.search}><Activity size={13} /> {activeMode}</Link>}
      {dataset && location.pathname === dataset + '/download' && <NavLink to={dataset + '/download'}><Activity size={13} /> Download</NavLink>}
    </nav>
    <main id="workspace" tabIndex={-1}>
      {error !== undefined && <State error={error} />}
      <Outlet context={context} />
    </main>
  </div>
}

export function useScope() {
  const { projectId = '', datasetId = '' } = useParams()
  const { api, onError, changed, select } = useTre()
  const load = useCallback((signal: AbortSignal) => api.metadata(projectId, datasetId, signal), [api, projectId, datasetId])
  const resource = useResource(load, projectId + ':' + datasetId + ':' + changed)
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  useEffect(() => { if (resource.data) select(projectId, datasetId) }, [resource.data, projectId, datasetId, select])
  return { ...resource, projectId, datasetId }
}
