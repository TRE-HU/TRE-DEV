import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { ArrowDown, ArrowDownUp, ArrowRight, ArrowUp, Database, Download, FileText, FolderKanban, ListChecks, MoreVertical, Plus, Search, Table2 } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { datasetUrl, projectUrl, useScope, useTre } from './app'
import type { Dataset, DiscoveryDataset, Field } from './api/types'
import { ownsProject } from './roles'
import { ActivityTable, ProvenanceDetails } from './activity'
import { errorMessage, PageTitle, Pager, State, Status, useResource } from './ui'

export function Home() {
  const { api, changed, project, onError } = useTre()
  const load = useCallback((signal: AbortSignal) => api.projects(signal), [api])
  const projects = useResource(load, String(changed))
  useEffect(() => { if (projects.error) onError(projects.error) }, [projects.error, onError])
  return <section className="workspace researcher-surface researcher-home">
    <PageTitle title="Research workspace" icon={<FolderKanban size={21} />} />
    <div className="home-layout">
      <section className="panel home-projects">
        <header className="researcher-home-heading">
          <h2><FolderKanban size={16} aria-hidden="true" /> Research projects</h2>
          <Link className="button primary" to="/projects">Open projects <ArrowRight size={14} /></Link>
        </header>
        {projects.pending || projects.error ? <State loading={projects.pending} error={projects.error} retry={projects.retry} />
          : projects.data?.length ? <ul>{projects.data.slice(0, 5).map(item => <li key={item.projectId}>
            <div><Link className="item-link" to={projectUrl(item.projectId) + '/datasets'}>{item.title}</Link>
              {item.description && <p>{item.description}</p>}</div>
            <Link className="button" to={projectUrl(item.projectId) + '/datasets'} aria-label={'Browse datasets for ' + item.title}><Database size={15} /> Datasets <ArrowRight size={14} /></Link>
          </li>)}</ul> : <State>Your research projects will appear here.</State>}
      </section>
      <section className="panel welcome"><h2><Database size={16} /> Dataset access</h2>
        <p>Review study metadata, request project access, and explore prepared analysis datasets.</p>
        <Link className="button primary" to="/discover">Discover datasets <ArrowRight size={14} /></Link>
        {project && <Link className="button" to={projectUrl(project) + '/datasets'}>Continue to project datasets <ArrowRight size={14} /></Link>}
      </section>
    </div>
  </section>
}

export function Projects() {
  const { api, user, changed, select, refresh, onError } = useTre()
  const load = useCallback((signal: AbortSignal) => api.projects(signal), [api])
  const resource = useResource(load, String(changed))
  const [search, setSearch] = useState('')
  const [sort, setSort] = useState<'title' | 'createdAt'>('title')
  const [ascending, setAscending] = useState(true)
  const [page, setPage] = useState(1)
  const [creating, setCreating] = useState(false)
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const navigate = useNavigate()
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  const filtered = (resource.data ?? []).filter(item => (item.title + ' ' + (item.description ?? '')).toLowerCase().includes(search.toLowerCase()))
    .sort((a, b) => (ascending ? 1 : -1) * a[sort].localeCompare(b[sort]))
  const pageSize = 10
  const activePage = Math.min(page, Math.max(1, Math.ceil(filtered.length / pageSize)))

  function order(by: 'title' | 'createdAt') {
    setAscending(sort === by ? !ascending : true)
    setSort(by)
    setPage(1)
  }

  async function create(event: FormEvent) {
    event.preventDefault()
    if (!title.trim()) { setFailure('Enter a project name.'); return }
    setFailure('')
    setBusy(true)
    try {
      const project = await api.createProject(title.trim(), description.trim() || undefined)
      select(project.projectId)
      refresh()
      navigate(projectUrl(project.projectId) + '/datasets')
    } catch (error) { onError(error); setFailure(errorMessage(error)) }
    finally { setBusy(false) }
  }

  return <section className="workspace researcher-surface" data-screen="S-07">
    <PageTitle title="My projects" icon={<FolderKanban size={21} />}>
      <button className="primary" aria-expanded={creating} aria-controls={creating ? 'researcher-create-project' : undefined}
        onClick={() => { setFailure(''); setCreating(!creating) }}><Plus size={15} /> New project</button>
    </PageTitle>
    {creating && <form id="researcher-create-project" className="panel researcher-create" aria-label="Create project" onSubmit={create}>
      <h2>New research project</h2>
      <div className="inline-form researcher-project-fields">
        <label>Project name<input value={title} onChange={event => setTitle(event.target.value)} /></label>
        <label>Description <input value={description} onChange={event => setDescription(event.target.value)} /></label>
        <div className="actions">
          <button className="primary" disabled={busy}>{busy ? 'Creating…' : 'Create project'}</button>
          <button type="button" onClick={() => setCreating(false)}>Cancel</button>
        </div>
        {failure && <span className="field-error" role="alert">{failure}</span>}
      </div>
    </form>}
    <section className="panel catalogue researcher-catalogue">
      <div className="table-tools"><SearchBox text="Search projects" value={search} onChange={value => { setPage(1); setSearch(value) }} /></div>
      {resource.pending || resource.error ? <State loading={resource.pending} error={resource.error} retry={resource.retry} /> :
        <><div className="table-scroll researcher-table project-table" tabIndex={0} role="region" aria-label="Scrollable projects"><table className="list-table"><thead><tr>
          <SortHeader name="Project name" active={sort === 'title'} ascending={ascending} onClick={() => order('title')} />
          <th>Description</th><th>Project ownership</th>
          <SortHeader name="Created on" active={sort === 'createdAt'} ascending={ascending} onClick={() => order('createdAt')} />
          <th className="row-actions">Actions</th>
        </tr></thead><tbody>
          {filtered.slice((activePage - 1) * pageSize, activePage * pageSize).map(p => {
            const path = projectUrl(p.projectId) + '/datasets'
            return <tr key={p.projectId}><td><Link className="item-link" to={path} onClick={() => select(p.projectId)}><FolderKanban size={15} />{p.title}</Link></td>
              <td>{p.description ?? '—'}</td><td>{ownsProject(p, user.userId) ? <Status value="Project owner" /> : '—'}</td><td>{p.createdAt}</td><td><RowActions label={p.title}><Link to={path} onClick={() => select(p.projectId)}>Open project</Link></RowActions></td></tr>
          })}
        </tbody></table></div>
        {!filtered.length && <State>No projects match your search.</State>}
        <Pager total={filtered.length} page={activePage} pageSize={pageSize} onPage={setPage} /></>}
    </section>
  </section>
}

function SearchBox({ text, value, onChange }: { text: string; value: string; onChange: (value: string) => void }) {
  return <label className="search"><Search size={15} /><input type="search" aria-label={text} placeholder={text} value={value} onChange={event => onChange(event.target.value)} /></label>
}

function SortHeader({ name, active, ascending, onClick }: { name: string; active: boolean; ascending: boolean; onClick: () => void }) {
  const Icon = active ? (ascending ? ArrowUp : ArrowDown) : ArrowDownUp
  return <th aria-sort={active ? (ascending ? 'ascending' : 'descending') : 'none'}>
    <button className="text-button" onClick={onClick}>{name}<Icon size={13} /></button>
  </th>
}

function RowActions({ label, children }: { label: string; children: ReactNode }) {
  return <details className="row-menu" onBlur={event => {
    if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false
  }} onKeyDown={event => {
    if (event.key === 'Escape') { event.currentTarget.open = false; event.currentTarget.querySelector('summary')?.focus() }
  }}>
    <summary aria-label={'Actions for ' + label}><MoreVertical size={17} /></summary>
    <div className="row-menu-content" onClick={event => { if (event.target instanceof Element && event.target.closest('a')) event.currentTarget.closest('details')?.removeAttribute('open') }}>{children}</div>
  </details>
}

export const canExplore = (item: Dataset) => item.accessStatus === 'Approved' && item.readiness === 'AnalysisReady'
export const canRequest = (item: Dataset) => ['Not requested', 'Denied'].includes(item.accessStatus)

export function Catalogue() {
  const { projectId = '' } = useParams()
  const { api, changed, select, onError, projectTitle } = useTre()
  const load = useCallback((signal: AbortSignal) => api.datasets(projectId, signal), [api, projectId])
  const resource = useResource(load, projectId + changed)
  const [search, setSearch] = useState('')
  const [readiness, setReadiness] = useState('')
  const [sort, setSort] = useState<'title' | 'createdAt'>('title')
  const [ascending, setAscending] = useState(true)
  const [page, setPage] = useState(1)
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  useEffect(() => { if (resource.data) select(projectId) }, [resource.data, select, projectId])

  const records = resource.data ?? []
  const filtered = records.filter(item => (!readiness || item.readiness === readiness)
    && [item.title, item.description, item.sourceInstitution].join(' ').toLowerCase().includes(search.toLowerCase()))
    .sort((a, b) => (ascending ? 1 : -1) * (a[sort] ?? '').localeCompare(b[sort] ?? ''))
  const pageSize = 10
  const activePage = Math.min(page, Math.max(1, Math.ceil(filtered.length / pageSize)))

  function order(by: 'title' | 'createdAt') {
    setAscending(sort === by ? !ascending : true)
    setSort(by)
    setPage(1)
  }

  return <section className="workspace researcher-surface">
    <PageTitle title="Project datasets" icon={<Database size={21} />}><Link className="button primary" to="/discover">Discover datasets</Link><Link className="button" to="/projects">Change project</Link></PageTitle>
    <section className="panel catalogue dataset-catalogue researcher-catalogue">
      <div className="table-tools">
        <h2><Table2 size={16} /> {projectTitle ?? 'Associated datasets'}</h2>
        <label className="inline-label">Status<select value={readiness} onChange={event => { setReadiness(event.target.value); setPage(1) }}>
          <option value="">All statuses</option>{[...new Set(records.map(item => item.readiness))].map(value => <option key={value} value={value}>{value === 'AnalysisReady' ? 'Analysis ready' : value}</option>)}
        </select></label>
        <SearchBox text="Search datasets" value={search} onChange={value => { setSearch(value); setPage(1) }} />
      </div>
      {resource.pending || resource.error ? <State loading={resource.pending} error={resource.error} retry={resource.retry} /> :
        <><div className="table-scroll researcher-table" tabIndex={0} role="region" aria-label="Scrollable associated datasets"><table className="list-table"><colgroup><col className="dataset-name-col" /><col className="type-col" /><col /><col className="source-col" /><col className="state-col" /><col className="state-col" /><col className="created-col" /><col className="actions-col" /></colgroup><thead><tr>
          <SortHeader name="Dataset name" active={sort === 'title'} ascending={ascending} onClick={() => order('title')} />
          <th>Type</th><th>Description</th><th>Source institution</th><th>Dataset status</th><th>Project access</th>
          <SortHeader name="Created on" active={sort === 'createdAt'} ascending={ascending} onClick={() => order('createdAt')} />
          <th className="row-actions">Actions</th>
        </tr></thead><tbody>
          {filtered.slice((activePage - 1) * pageSize, activePage * pageSize).map(item => {
            const path = datasetUrl(projectId, item.datasetId)
            return <tr key={item.datasetId}>
              <td><Link className="item-link" to={path}><Database size={15} />{item.title}</Link></td>
              <td>{item.fileType ? <span className="file-type">{item.fileType}</span> : '—'}</td><td>{item.description}</td><td>{item.sourceInstitution ?? '—'}</td>
              <td><Status value={item.readiness} /></td><td><Status value={item.accessStatus} /></td><td>{item.createdAt ?? '—'}</td>
              <td><RowActions label={item.title}><Link to={path}><FileText size={15} /> Open metadata</Link>
                {canExplore(item) && <><Link to={path + '/analysis'}><Table2 size={15} /> Explore data</Link><Link to={path + '/download'}><Download size={15} /> Download options</Link></>}
                {canRequest(item) && <Link to={path + '/request'}><ListChecks size={15} /> Request access</Link>}
              </RowActions></td>
            </tr>
          })}
        </tbody></table></div>
        {!filtered.length && <State>{records.length ? 'No datasets match your search.' : 'No associated datasets. Discover a dataset and submit a request for this project.'}</State>}
        <Pager total={filtered.length} page={activePage} pageSize={pageSize} onPage={setPage} /></>}
    </section>
  </section>
}

export function Dictionary({ fields, showClassification = false }: { fields: Field[]; showClassification?: boolean }) {
  const hasDetails = fields.some(field => field.allowedValues || field.missingValueHandling || field.localTerminology || field.translationStatus)
  if (!fields.length) return <State>No dictionary fields are available.</State>
  return <div className="table-scroll" tabIndex={showClassification ? undefined : 0}
    role={showClassification ? undefined : 'region'} aria-label={showClassification ? undefined : 'Scrollable data dictionary'}>
    <table className="list-table dictionary"><thead><tr><th>Field</th><th>Type</th><th>Description</th>
    {hasDetails && <><th>Allowed values</th><th>Missing values</th><th>Local terminology</th></>}
    {showClassification && <th>Identifier</th>}<th>Accepted translation</th></tr></thead>
    <tbody>{fields.map(field => <tr key={field.fieldId}><td><strong>{field.label}</strong><small>{field.fieldId}</small></td>
      <td>{field.dataType}</td><td>{field.description ?? '—'}</td>
      {hasDetails && <><td>{field.allowedValues?.join(', ') ?? '—'}</td><td>{field.missingValueHandling ?? '—'}</td><td>{field.localTerminology ?? '—'}</td></>}
      {showClassification && <td>{field.isIdentifier === undefined ? 'Unclassified' : field.isIdentifier ? 'Yes' : 'No'}</td>}
      <td>{field.acceptedTranslation ?? '—'}{field.translationStatus && <small>{field.translationStatus}</small>}</td></tr>)}</tbody>
  </table></div>
}

export function DatasetMetadata() {
  const { api, changed, onError } = useTre()
  const scope = useScope()
  const { projectId, datasetId } = scope
  const load = useCallback((signal: AbortSignal) => api.dictionary(projectId, datasetId, signal), [api, projectId, datasetId])
  const fields = useResource(load, projectId + ':' + datasetId + ':' + changed)
  const path = datasetUrl(projectId, datasetId)
  useEffect(() => { if (fields.error) onError(fields.error) }, [fields.error, onError])
  if (!scope.data) return <State loading={scope.pending} error={scope.error} retry={scope.retry} />
  const item = scope.data
  return <section className="workspace researcher-surface">
    <PageTitle title={item.title} icon={<Database size={21} />}>
      {canExplore(item) && <><Link className="button" to={path + '/download'}>Download options</Link>
        <Link className="button primary" to={path + '/analysis'}><Table2 size={15} /> Explore dataset</Link></>}
      {canRequest(item) && <Link className="button primary" to={path + '/request'}>Request access</Link>}
      {!canExplore(item) && !canRequest(item) && <Link className="button" to={projectUrl(projectId) + '/requests'}>View access requests</Link>}
    </PageTitle>
    <div className="metadata researcher-metadata">
      <div className="researcher-metadata-main">
      <section className="panel"><h2>Dataset description</h2><div className="panel-body"><p>{item.description}</p>
        {!!item.localTerms?.length && <><h3>Local terminology</h3><dl>{item.localTerms.map(term => <div key={term.term}><dt>{term.term}</dt><dd>{term.definition}</dd></div>)}</dl></>}
      </div></section>
      <section className="panel"><h2>Attribution</h2><div className="panel-body"><dl>
        {item.sourceInstitution && <div><dt>Source institution</dt><dd>{item.sourceInstitution}</dd></div>}
        {item.contributor && <div><dt>Contributor</dt><dd>{item.contributor}</dd></div>}
        {item.createdAt && <div><dt>Created on</dt><dd>{item.createdAt}</dd></div>}
        {!item.sourceInstitution && !item.contributor && !item.createdAt && <div><dd>No attribution available.</dd></div>}
      </dl></div></section>
      </div>
      <section className="panel"><h2>Access and versioning</h2><div className="panel-body"><dl>
        <div><dt>Processing status</dt><dd><Status value={item.readiness} /></dd></div>
        <div><dt>Project access</dt><dd><Status value={item.accessStatus} /></dd></div>
        {item.version && <div><dt>Version</dt><dd>{item.version}</dd></div>}
        {item.restrictions && <div><dt>Usage restrictions</dt><dd>{item.restrictions}</dd></div>}
      </dl>{item.provenance && <ProvenanceDetails value={item.provenance} />}</div></section>
    </div>
    <section className="panel metadata-dictionary"><h2><FileText size={15} /> Data dictionary</h2>
      {fields.pending || fields.error ? <State loading={fields.pending} error={fields.error} retry={fields.retry} /> : <Dictionary fields={fields.data ?? []} />}
    </section>
  </section>
}

export function AccessRequest() {
  const { api, onError, refresh, projectTitle } = useTre()
  const scope = useScope()
  const navigate = useNavigate()
  return <section className="workspace researcher-surface researcher-request" data-screen="S-08">
    <PageTitle title="Request project access" icon={<ListChecks size={21} />} />
    {!scope.data ? <State loading={scope.pending} error={scope.error} retry={scope.retry} /> :
      <RequestForm key={scope.projectId + ':' + scope.datasetId} item={scope.data} projectTitle={projectTitle} demo={(import.meta.env.DEV && api.demo)} cancel={datasetUrl(scope.projectId, scope.datasetId)}
        submit={async (purpose, benefit) => {
          await api.requestAccess(scope.projectId, scope.datasetId, purpose, benefit)
          refresh()
          navigate(projectUrl(scope.projectId) + '/requests')
        }} onError={onError} />}
  </section>
}

function RequestForm({ item, projectTitle, demo, cancel, submit, onError }: {
  item: Dataset; projectTitle?: string; demo: boolean; cancel: string
  submit: (purpose: string, benefit: string) => Promise<void>; onError: (error: unknown) => void
}) {
  const [purpose, setPurpose] = useState('')
  const [benefit, setBenefit] = useState('')
  const [checked, setChecked] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const invalidPurpose = checked && !purpose.trim()
  const invalidBenefit = checked && !benefit.trim()

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setChecked(true)
    if (!purpose.trim() || !benefit.trim()) return
    setError('')
    setBusy(true)
    try { await submit(purpose.trim(), benefit.trim()) }
    catch (error) { onError(error); setError(errorMessage(error)) }
    finally { setBusy(false) }
  }

  return <form className="panel form request-form" onSubmit={handleSubmit} data-screen={invalidPurpose ? 'S-08e' : 'S-08'} noValidate>
    <h2><ListChecks size={16} /> Access request details</h2>
    <dl className="request-context">
      <div><dt>Research project</dt><dd>{projectTitle ?? 'Project workspace'}</dd></div>
      <div><dt>Dataset</dt><dd>{item.title}</dd></div>
      <div><dt>Project access</dt><dd><Status value={item.accessStatus} /></dd></div>
    </dl>
    {!canRequest(item) ? <div className="panel-body"><Link className="button" to={cancel}>Return to dataset details</Link></div> : <div className="panel-body request-fields">
    {demo && <p className="form-note">Demo requests and access decisions are simulated.</p>}
    <label>Research purpose <span aria-hidden="true">*</span>
      <textarea required value={purpose} onChange={event => setPurpose(event.target.value)} aria-invalid={invalidPurpose} aria-describedby={invalidPurpose ? 'purpose-error' : undefined} />
      {invalidPurpose && <span id="purpose-error" className="field-error" role="alert">Enter a research purpose.</span>}
    </label>
    <label>Expected benefit <span aria-hidden="true">*</span>
      <textarea required value={benefit} onChange={event => setBenefit(event.target.value)} aria-invalid={invalidBenefit} aria-describedby={invalidBenefit ? 'benefit-error' : undefined} />
      {invalidBenefit && <span id="benefit-error" className="field-error" role="alert">Enter an expected benefit.</span>}
    </label>
    {error && <p className="field-error" role="alert">{error}</p>}
    <div className="actions"><button className="primary" disabled={busy}>{busy ? 'Submitting…' : 'Submit request'}</button><Link className="button" to={cancel}>Cancel</Link></div></div>}
  </form>
}

export function Requests() {
  const { projectId = '' } = useParams()
  const { api, changed, onError, projectTitle } = useTre()
  const load = useCallback(async (signal: AbortSignal) => {
    const [requests, catalogue] = await Promise.all([api.requests(projectId, signal), api.datasets(projectId, signal)])
    return { requests, catalogue }
  }, [api, projectId])
  const resource = useResource(load, projectId + changed)
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  return <section className="workspace researcher-surface">
    <PageTitle title="Access requests" icon={<ListChecks size={21} />}><Link className="button" to="/activity">My access and activity</Link><button onClick={resource.retry}>Refresh status</button></PageTitle>
    {projectTitle && <p className="researcher-project-context"><FolderKanban size={16} aria-hidden="true" /> {projectTitle}</p>}
    {(import.meta.env.DEV && api.demo) && <p className="scope-note">Demo decisions and notifications are simulated. Refresh status after submitting a request.</p>}
    <section className="panel">
      {resource.pending || resource.error ? <State loading={resource.pending} error={resource.error} retry={resource.retry} /> :
        resource.data?.requests.length ? <div className="table-scroll researcher-table request-table" tabIndex={0} role="region" aria-label="Scrollable access requests">
        <table className="list-table"><thead><tr><th>Dataset</th><th>Purpose</th><th>Expected benefit</th><th>Status</th><th>Submitted</th><th>Decision</th></tr></thead>
          <tbody>{resource.data.requests.map(request => <tr key={request.requestId}>
            <td><Link to={datasetUrl(projectId, request.datasetId)}>{resource.data?.catalogue.find(item => item.datasetId === request.datasetId)?.title ?? 'Dataset details'}</Link></td>
            <td>{request.purpose}</td><td>{request.benefit}</td><td><Status value={request.status} />{request.approvedUntil && <small> until {request.approvedUntil}</small>}{request.accessExpired && <> <span className="badge expired">Expired</span></>}</td><td>{request.submittedAt ?? '—'}</td>
            <td>{request.visibleReason ?? request.decidedAt ?? '—'}{request.visibleReason && request.decidedAt && <small>{request.decidedAt}</small>}</td>
          </tr>)}</tbody></table></div> : <State>No access requests for this project.</State>}
    </section>
  </section>
}

export function ProjectWorkspace({ section }: { section: 'overview' | 'analysis' | 'activity' }) {
  const { projectId = '' } = useParams()
  const { api, changed, onError } = useTre()
  const load = useCallback(async (signal: AbortSignal) => {
    const [projects, datasets] = await Promise.all([api.projects(signal), api.datasets(projectId, signal)])
    return { project: projects.find(project => project.projectId === projectId), datasets }
  }, [api, projectId])
  const resource = useResource(load, projectId + ':' + changed)
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  if (!resource.data) return <State loading={resource.pending} error={resource.error} retry={resource.retry} />
  const eligible = resource.data.datasets.filter(canExplore)
  return <section className={section === 'activity' ? 'workspace researcher-surface researcher-activity' : 'workspace researcher-surface'}>
    <PageTitle title={section === 'overview' ? resource.data.project?.title ?? 'Project overview' : section === 'analysis' ? 'Project analysis' : 'Project activity'}
      icon={<FolderKanban size={21} />}><Link className="button" to="/discover">Discover datasets</Link></PageTitle>
    {section !== 'overview' && resource.data.project && <p className="researcher-project-context"><FolderKanban size={16} aria-hidden="true" /> {resource.data.project.title}</p>}
    {section === 'overview' && <section className="panel researcher-overview"><h2>Project overview</h2><div className="panel-body">
      {resource.data.project?.description && <p>{resource.data.project.description}</p>}
      <dl className="researcher-project-summary">
        <div><dt>Associated datasets</dt><dd>{resource.data.datasets.length}</dd></div>
        <div><dt>Approved dataset grants</dt><dd>{resource.data.datasets.filter(dataset => dataset.accessStatus === 'Approved').length}</dd></div>
        <div><dt>Approved and analysis ready</dt><dd>{eligible.length}</dd></div>
      </dl>
    </div></section>}
    {section === 'analysis' && <section className="panel researcher-analysis-list"><h2>Approved analysis datasets</h2>
      {eligible.length ? <ul>{eligible.map(item => <li key={item.datasetId}>
        <div className="researcher-analysis-entry"><strong>{item.title}</strong><Status value={item.readiness} /></div>
        <div className="actions">
          <Link className="button primary" to={datasetUrl(projectId, item.datasetId) + '/analysis'}>Explore dataset</Link>
          <Link className="button" to={datasetUrl(projectId, item.datasetId) + '/analysis?tab=charts'}>Create chart</Link>
        </div>
      </li>)}</ul> : <State>No approved, analysis-ready datasets in this project.</State>}
    </section>}
    {section === 'activity' && <ActivityTable key={projectId} kind="project" id={projectId} />}
  </section>
}

export const discoveryUrl = (id: string) => '/discover/' + encodeURIComponent(id)

export function DiscoverDatasets() {
  const { api, onError } = useTre()
  const [search, setSearch] = useState('')
  const [source, setSource] = useState('')
  const [status, setStatus] = useState('')
  const [type, setType] = useState('')
  const [sort, setSort] = useState<'title' | 'createdAt'>('title')
  const [page, setPage] = useState(1)
  const demoLoad = useCallback(() => import.meta.env.DEV && api.demo && api.discover ? api.discover() : Promise.resolve([]), [api])
  const query = useCallback((signal: AbortSignal) => api.discoverPage?.({
    page, pageSize: 10, q: search.trim(), sourceInstitution: source, fileType: type,
    readiness: status, sort: sort === 'title' ? 'title' : '-createdAt',
  }, signal) ?? Promise.resolve(undefined), [api, page, search, source, type, status, sort])
  const demoData = useResource(demoLoad, 'demo-discovery')
  const server = useResource(query, 'discovery')
  const resource = api.discoverPage ? server : demoData
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  const items = demoData.data ?? []
  const demoMatching = items.filter(item =>
    (!source || item.sourceInstitution === source) && (!status || item.readiness === status) && (!type || item.fileType === type)
      && [item.title, item.description, item.sourceInstitution].join(' ').toLowerCase().includes(search.trim().toLowerCase()))
    .sort((a, b) => sort === 'title' ? a.title.localeCompare(b.title) : (b.createdAt ?? '').localeCompare(a.createdAt ?? ''))
  const total = server.data?.total ?? demoMatching.length
  const activePage = api.discoverPage ? server.data?.page ?? page : Math.min(page, Math.max(1, Math.ceil(total / 10)))
  const matching = api.discoverPage ? server.data?.items ?? [] : demoMatching.slice((activePage - 1) * 10, activePage * 10)
  const filters = [
    { key: 'institution', label: 'Source institution', value: source, change: setSource, choices: server.data?.facets?.institutions ?? items.flatMap(item => item.sourceInstitution ?? []) },
    { key: 'type', label: 'Dataset type', value: type, change: setType, choices: server.data?.facets?.fileTypes ?? items.flatMap(item => item.fileType ?? []) },
    { key: 'readiness', label: 'Analysis readiness', value: status, change: setStatus, choices: server.data?.facets?.readiness ?? items.map(item => item.readiness) },
  ]
  return <section className="workspace researcher-surface">
    <PageTitle title="Discover datasets" icon={<Database size={21} />}><Link className="button" to="/projects">My projects</Link></PageTitle>
    <section className="panel catalogue dataset-catalogue researcher-catalogue"><h2>Platform catalogue</h2>
      <div className="table-tools discovery-tools">
        <SearchBox text="Search catalogue" value={search} onChange={value => { setSearch(value); setPage(1) }} />
        {filters.filter(filter => filter.choices.length || filter.value).map(filter => <label key={filter.key}>{filter.label}
          <select value={filter.value} onChange={event => { filter.change(event.target.value); setPage(1) }}>
            <option value="">All</option>{[...new Set([...filter.choices, filter.value].filter(Boolean))].sort().map(value =>
              <option key={value} value={value}>{value === 'AnalysisReady' ? 'Analysis ready' : value}</option>)}
          </select></label>)}
        <label>Sort by<select value={sort} onChange={event => { setSort(event.target.value === 'title' ? 'title' : 'createdAt'); setPage(1) }}>
          <option value="title">Title</option><option value="createdAt">Newest first</option>
        </select></label>
        <button onClick={() => { setSearch(''); setSource(''); setStatus(''); setType(''); setPage(1) }}>Clear search</button>
      </div>
      {resource.pending || resource.error ? <State loading={resource.pending} error={resource.error} retry={resource.retry} /> :
        <>{matching.length ? <div className="table-scroll researcher-table" tabIndex={0} role="region" aria-label="Scrollable platform catalogue"><table className="list-table">
          <thead><tr><th>Dataset</th><th>Description</th><th>Source institution</th><th>Type</th><th>Readiness</th><th>Version</th><th>Access</th></tr></thead>
          <tbody>{matching.map(item => <tr key={item.datasetId}>
            <td><Link className="item-link" to={discoveryUrl(item.datasetId)}><Database size={15} />{item.title}</Link></td>
            <td>{item.description || '—'}</td><td>{item.sourceInstitution ?? '—'}</td><td>{item.fileType ?? '—'}</td>
            <td><Status value={item.readiness} /></td><td>{item.version ?? '—'}</td><td>Controlled access</td>
          </tr>)}</tbody>
        </table></div> : <State>{search || source || status || type ? 'No datasets match your search.' : 'No datasets are available for discovery.'}</State>}
          <Pager total={total} page={activePage} pageSize={10} onPage={setPage} /></>}
    </section>
  </section>
}

export function DiscoveryDetail({ requesting = false }: { requesting?: boolean }) {
  const { api, onError } = useTre()
  const { datasetId = '' } = useParams()
  const load = useCallback((signal: AbortSignal) => api.discoveryMetadata(datasetId, signal), [api, datasetId])
  const resource = useResource(load, datasetId)
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  if (!resource.data) return <State loading={resource.pending} error={resource.error} retry={resource.retry} />
  const item = resource.data
  if (requesting) return <DiscoveryRequest key={item.datasetId} item={item} />
  return <section className="workspace researcher-surface">
    <PageTitle title={item.title} icon={<Database size={21} />}>
      <Link className="button" to="/discover">Back to discovery</Link>
      <Link className="button primary" to={discoveryUrl(item.datasetId) + '/request'}>Request access</Link>
    </PageTitle>
    <div className="metadata researcher-metadata">
      <div className="researcher-metadata-main">
      <section className="panel"><h2>Dataset description</h2><div className="panel-body">
        <p>{item.description || 'No description provided.'}</p>
        {!!item.localTerms?.length && <dl>{item.localTerms.map(term => <div key={term.term}><dt>{term.term}</dt><dd>{term.definition}</dd></div>)}</dl>}
      </div></section>
      <section className="panel"><h2>Provenance</h2><div className="panel-body"><dl>
        {item.sourceInstitution && <div><dt>Source institution</dt><dd>{item.sourceInstitution}</dd></div>}
        {item.contributor && <div><dt>Contributor</dt><dd>{item.contributor}</dd></div>}
        {item.createdAt && <div><dt>Created on</dt><dd>{item.createdAt}</dd></div>}
        {item.version && <div><dt>Version</dt><dd>{item.version}</dd></div>}
      </dl>{item.provenance && <ProvenanceDetails value={item.provenance} />}</div></section>
      </div>
      <section className="panel"><h2>Access and readiness</h2><div className="panel-body">
        <p>Controlled access. Request approval for a specific project before opening analysis data.</p>
        <Status value={item.readiness} />{item.restrictions && <p>{item.restrictions}</p>}
      </div></section>
    </div>
    <section className="panel metadata-dictionary"><h2>Data dictionary</h2>
      <Dictionary fields={item.dictionary?.filter(field => !field.isIdentifier) ?? []} />
    </section>
  </section>
}

function DiscoveryRequest({ item }: { item: DiscoveryDataset }) {
  const { api, project, changed, onError, refresh, select } = useTre()
  const [selected, setSelected] = useState(project ?? '')
  const [creating, setCreating] = useState(false)
  const [title, setTitle] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const load = useCallback((signal: AbortSignal) => api.projects(signal), [api])
  const projects = useResource(load, String(changed))
  const loadAccess = useCallback(async (signal: AbortSignal) => selected ? (await api.datasets(selected, signal)).find(dataset => dataset.datasetId === item.datasetId) : undefined,
    [api, selected, item.datasetId])
  const access = useResource(loadAccess, selected)
  useEffect(() => { if (projects.error || access.error) onError(projects.error ?? access.error) }, [projects.error, access.error, onError])
  const navigate = useNavigate()
  const path = discoveryUrl(item.datasetId)
  const activeProject = projects.data?.find(entry => entry.projectId === selected)
  async function create(event: FormEvent) {
    event.preventDefault()
    if (!title.trim()) { setError('Enter a project name.'); return }
    setError(''); setBusy(true)
    try {
      const created = await api.createProject(title.trim())
      setSelected(created.projectId)
      setCreating(false)
      refresh()
    } catch (error) { setError(errorMessage(error)); onError(error) }
    finally { setBusy(false) }
  }
  return <section className="workspace researcher-surface researcher-request" data-screen="S-08">
    <PageTitle title="Request project access" icon={<ListChecks size={21} />}><Link className="button" to={path}>Dataset metadata</Link></PageTitle>
    {!activeProject && <p className="researcher-project-context"><Database size={16} aria-hidden="true" /> {item.title}</p>}
    <section className="panel workflow-form researcher-project-picker"><h2>Select a research project</h2><div className="panel-body">
      {projects.pending || projects.error ? <State loading={projects.pending} error={projects.error} retry={projects.retry} /> : <div className="actions">
        <div className="researcher-project-choice">
          <label htmlFor="discovery-request-project">Research project</label>
          <select id="discovery-request-project" value={activeProject?.projectId ?? ''} onChange={event => setSelected(event.target.value)}>
            <option value="">Select a project</option>{projects.data?.map(entry => <option value={entry.projectId} key={entry.projectId}>{entry.title}</option>)}
          </select>
        </div>
        <button onClick={() => { setCreating(!creating); setError('') }}>{creating ? 'Cancel new project' : 'New project'}</button>
      </div>}
      {creating && <form className="account-form" aria-label="Create project" onSubmit={create}>
        <label>Project name<input value={title} onChange={event => setTitle(event.target.value)} /></label>
        {error && <p role="alert" className="field-error">{error}</p>}
        <div className="actions"><button className="primary" disabled={busy}>Create project</button></div>
      </form>}
    </div></section>
    {activeProject && (access.pending || access.error ? <State loading={access.pending} error={access.error} retry={access.retry} /> :
      <RequestForm item={{ ...item, accessStatus: access.data?.accessStatus ?? 'Not requested' }} projectTitle={activeProject.title}
        demo={(import.meta.env.DEV && api.demo)} cancel={access.data ? datasetUrl(selected, item.datasetId) : path} onError={onError}
        submit={async (purpose, benefit) => {
          await api.requestAccess(selected, item.datasetId, purpose, benefit)
          select(selected)
          refresh()
          navigate(projectUrl(selected) + '/requests')
        }} />)}
  </section>
}
