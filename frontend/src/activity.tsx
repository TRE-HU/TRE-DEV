import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { History } from 'lucide-react'
import { Link, NavLink, useParams } from 'react-router-dom'
import type { ActivityScope, Provenance } from './api/audit'
import { useTre } from './app'
import { PageTitle, Pager, State, labelStatus, useResource } from './ui'

export function ActivityPage({ kind }: { kind: 'dataset' | 'personal' | 'downloads' }) {
  const { datasetId = '' } = useParams()
  return <section className={kind === 'dataset' ? 'workspace operations-workspace operations-activity' : 'workspace researcher-surface researcher-activity'}>
    <PageTitle title={kind === 'dataset' ? 'Dataset activity' : kind === 'downloads' ? 'Download history' : 'My access and activity'} icon={<History size={20} />}>
      {kind !== 'dataset' && <Link className="button" to={kind === 'downloads' ? '/activity' : '/activity/downloads'}>{kind === 'downloads' ? 'My activity' : 'Download history'}</Link>}
    </PageTitle>
    {kind === 'dataset' && <DatasetAuditTabs id={datasetId} />}
    <ActivityTable key={datasetId} kind={kind} id={datasetId} />
  </section>
}

export function DatasetAuditTabs({ id }: { id: string }) {
  const base = '/coordinator/datasets/' + encodeURIComponent(id)
  return <nav className="tabs dataset-audit-tabs" aria-label="Dataset panels">
    <NavLink end to={base + '/check'}>Check report</NavLink>
    <NavLink end to={base + '/local-terms'}>Local terms</NavLink>
    <NavLink end to={base + '/prepare'}>Preparation</NavLink>
    <NavLink end to={base + '/activity'}>Dataset activity</NavLink>
  </nav>
}

export function ActivityTable({ kind, id = '' }: { kind: ActivityScope['kind']; id?: string }) {
  const { api, onError } = useTre()
  const [search, setSearch] = useState('')
  const [action, setAction] = useState('')
  const [applied, setApplied] = useState({ search: '', action: '' })
  const [page, setPage] = useState(1)
  const pageSize = 10
  const load = useCallback((signal: AbortSignal) => {
    const scope: ActivityScope = kind === 'dataset' || kind === 'request' || kind === 'project' ? { kind, id } : { kind }
    return api.audit.list(scope, { ...applied, page, pageSize }, signal)
  }, [kind, id, applied, page, api])
  const result = useResource(load, JSON.stringify([kind, id, page, applied]))
  useEffect(() => { if (result.error) onError(result.error) }, [result.error, onError])

  function filter(event: FormEvent) {
    event.preventDefault()
    setPage(1)
    setApplied({ search: search.trim(), action: action.trim() })
  }

  const ordered = [...(result.data?.items ?? [])].sort((a, b) => Date.parse(b.at) - Date.parse(a.at))
  return <section className="panel activity-panel" aria-label="Activity history">
    <h2><History size={16} /> Activity history</h2>
    {(import.meta.env.DEV && api.demo) && <p className="panel-body">Simulated activity. This history contains no server audit receipts.</p>}
    <form className="table-tools activity-tools" onSubmit={filter}>
      <label className="inline-label">Search activity<input type="search" value={search} onChange={event => setSearch(event.target.value)} /></label>
      <label className="inline-label">Action filter<input value={action} onChange={event => setAction(event.target.value)} /></label>
      <button className="primary">Apply filters</button>
      <button type="button" onClick={() => { setSearch(''); setAction(''); setApplied({ search: '', action: '' }); setPage(1) }}>Clear filters</button>
    </form>
    {result.pending || result.error ? <State loading={result.pending} error={result.error} retry={result.retry} /> :
      <>{!ordered.length ? <State>No activity records found.</State> :
        <div className="table-scroll" tabIndex={0} role="region" aria-label="Scrollable activity records">
          <table className="list-table" aria-label="Activity records">
          <thead><tr>{['Timestamp', 'Actor', 'Role', 'Action', 'Resource', 'Outcome', 'Previous state', 'New state', 'Audit reference'].map(title => <th scope="col" key={title}>{title}</th>)}</tr></thead>
          <tbody>{ordered.map(event => <tr key={event.id}>
            <td><time dateTime={event.at}>{event.at}</time></td><td>{event.actor ?? '—'}</td><td>{event.role ?? '—'}</td>
            <td>{event.action}{event.simulated && <small>Simulated</small>}</td><td>{event.resource}</td><td>{event.outcome ?? '—'}</td>
            <td>{event.previousState ? labelStatus(event.previousState) : '—'}</td><td>{event.newState ? labelStatus(event.newState) : '—'}</td>
            <td>{event.auditReference && !event.simulated ? <AuditReference reference={event.auditReference} /> : '—'}</td>
          </tr>)}</tbody>
        </table></div>}
        <Pager total={result.data?.total ?? 0} page={page} pageSize={pageSize} onPage={setPage} />
      </>}
  </section>
}

export function AuditReference({ reference }: { reference: string }) {
  const { api, onError } = useTre()
  const [feedback, setFeedback] = useState('')
  const [busy, setBusy] = useState(false)
  async function verify() {
    setBusy(true)
    setFeedback('')
    try {
      const result = await api.audit.verify(reference)
      setFeedback(result.reference === reference && result.status === 'Confirmed' ? 'Receipt confirmed by the server.' : 'Receipt not confirmed.')
    } catch (error) { onError(error); setFeedback('Receipt verification is unavailable.') }
    finally { setBusy(false) }
  }
  return <span className="audit-reference"><code>{reference}</code>
    {!(import.meta.env.DEV && api.demo) && <button type="button" disabled={busy} onClick={() => void verify()}>Verify receipt</button>}
    {feedback && <small role="status">{feedback}</small>}
  </span>
}

export function ProvenanceDetails({ value }: { value: Provenance }) {
  return <dl className="account-summary">
    {value.version && <div><dt>Recorded version</dt><dd>{value.version}</dd></div>}
    {value.uploadedAt && <div><dt>Upload timestamp</dt><dd><time dateTime={value.uploadedAt}>{value.uploadedAt}</time></dd></div>}
    {value.originalStored === true && <div><dt>Original storage</dt><dd>Storage confirmed by the server</dd></div>}
    {value.uploadReceipt && <div><dt>Server upload receipt</dt><dd><AuditReference reference={value.uploadReceipt} /></dd></div>}
    {value.validationReceipt && <div><dt>Server validation receipt</dt><dd><AuditReference reference={value.validationReceipt} /></dd></div>}
    {value.preparationReceipt && <div><dt>Server preparation receipt</dt><dd><AuditReference reference={value.preparationReceipt} /></dd></div>}
    {value.checksum && <div><dt>Server-reported checksum ({value.checksum.algorithm})</dt><dd><code>{value.checksum.value}</code></dd></div>}
  </dl>
}
