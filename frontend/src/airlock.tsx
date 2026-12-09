import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { ClipboardCheck } from 'lucide-react'
import { useTre } from './app'
import type { Download, ExportRequest } from './api/types'
import { errorMessage, PageTitle, State, useResource } from './ui'

function save(result: Download, fallback: string) {
  if (!result.blob) return
  const url = URL.createObjectURL(result.blob)
  const link = document.createElement('a')
  link.href = url
  link.download = result.filename ?? fallback
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

// Researcher (UC-10): request an export of the approved analysis data and download it once a custodian approves it.
export function ResearcherExports({ project, dataset }: { project: string; dataset: string }) {
  const { api, onError } = useTre()
  const load = useCallback((signal: AbortSignal) => api.airlock ? api.airlock.list({ projectId: project }, signal) : Promise.resolve<ExportRequest[]>([]), [api, project])
  const resource = useResource(load, 'exports:' + project)
  const [justification, setJustification] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  if (!api.airlock) return null
  const airlock = api.airlock
  const mine = (resource.data ?? []).filter(item => item.datasetId === dataset)
  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!justification.trim()) { setError('Explain why you need this export.'); return }
    setBusy(true); setError(''); setNotice('')
    try { await airlock.create(project, dataset, justification.trim()); setJustification(''); setNotice('Export requested. A custodian will review it.'); resource.retry() }
    catch (error) { setError(errorMessage(error)); onError(error) }
    finally { setBusy(false) }
  }
  async function download(item: ExportRequest) {
    setError('')
    try { save(await airlock.download(item.exportId), 'export-' + item.exportId + '.csv'); resource.retry() }
    catch (error) { setError(errorMessage(error)); onError(error) }
  }
  return <section className="panel airlock-exports" aria-labelledby="exports-heading">
    <h2 id="exports-heading">Export requests</h2>
    <div className="panel-body">
      <form className="account-form" onSubmit={submit} noValidate>
        <label>Why do you need this export?<textarea value={justification} onChange={event => setJustification(event.target.value)} required /></label>
        <div className="actions"><button className="primary" disabled={busy}>{busy ? 'Requesting…' : 'Request export'}</button></div>
      </form>
      {notice && <p className="scope-note" role="status">{notice}</p>}
      {error && <p className="field-error" role="alert">{error}</p>}
      {!resource.data ? <State loading={resource.pending} error={resource.error} retry={resource.retry} /> : mine.length === 0 ? <p>No export requests for this dataset yet.</p> :
        <div className="table-scroll" tabIndex={0} role="region" aria-label="Export requests"><table className="list-table">
          <thead><tr><th>Requested</th><th>Reason</th><th>Status</th><th>Action</th></tr></thead>
          <tbody>{mine.map(item => <tr key={item.exportId}><td>{item.createdAt}</td><td>{item.justification}</td>
            <td>{item.status}{item.reason && <small> · {item.reason}</small>}</td>
            <td>{item.status === 'Approved' ? <button onClick={() => void download(item)}>Download</button> : '—'}</td></tr>)}</tbody>
        </table></div>}
    </div>
  </section>
}

// Custodian (UC-10): pending exports, a preview of exactly what would leave the TRE, and approve / reject / revoke.
export function ExportQueue() {
  const { api, onError } = useTre()
  const load = useCallback((signal: AbortSignal) => api.airlock ? api.airlock.list({}, signal) : Promise.resolve<ExportRequest[]>([]), [api])
  const resource = useResource(load, 'export-queue')
  const [selected, setSelected] = useState<string>()
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const loadPreview = useCallback((signal: AbortSignal) => api.airlock && selected ? api.airlock.preview(selected, signal) : Promise.resolve(undefined), [api, selected])
  const preview = useResource(loadPreview, 'preview:' + (selected ?? ''))
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  const items = resource.data ?? []
  const current = items.find(item => item.exportId === selected)
  async function decide(decision: 'approve' | 'reject' | 'revoke') {
    if (!api.airlock || !current) return
    if (decision !== 'approve' && reason.trim().length === 0) { setError('Enter a reason to ' + decision + ' this export.'); return }
    setBusy(true); setError(''); setNotice('')
    try {
      await api.airlock.review(current.exportId, decision, decision === 'approve' ? undefined : reason.trim())
      setNotice('Export ' + (decision === 'approve' ? 'approved' : decision === 'reject' ? 'rejected' : 'revoked') + '.')
      setReason(''); resource.retry()
    } catch (error) { setError(errorMessage(error)); onError(error) }
    finally { setBusy(false) }
  }
  return <section className="workspace operations-workspace" data-screen="S-13"><PageTitle title="Export queue" icon={<ClipboardCheck size={20} />} />
    {!api.airlock ? <p>Exports are not available in this environment.</p> : !resource.data ? <State loading={resource.pending} error={resource.error} retry={resource.retry} /> : <>
      {items.length === 0 ? <p>No export requests.</p> :
        <div className="table-scroll operations-table" tabIndex={0} role="region" aria-label="Export requests"><table className="list-table">
          <thead><tr><th>Requested</th><th>Project</th><th>Dataset</th><th>Reason</th><th>Status</th><th>Review</th></tr></thead>
          <tbody>{items.map(item => <tr key={item.exportId}><td>{item.createdAt}</td><td>{item.projectId}</td><td>{item.datasetId}</td>
            <td>{item.justification}</td><td>{item.status}</td>
            <td><button onClick={() => { setSelected(item.exportId); setError(''); setNotice('') }}>{item.status === 'Pending' ? 'Preview and decide' : 'Open'}</button></td></tr>)}</tbody>
        </table></div>}
      {current && <section className="panel" aria-labelledby="export-preview-heading"><h2 id="export-preview-heading">Export {current.exportId}</h2><div className="panel-body">
        <p><strong>Researcher's reason:</strong> {current.justification}</p>
        {current.status === 'Pending' && (!preview.data ? <State loading={preview.pending} error={preview.error} retry={preview.retry} /> : <>
          <p>{preview.data.totalRows} row(s) and {preview.data.columns.length} column(s) would leave the TRE. Showing the first {preview.data.rowsShown}.</p>
          {preview.data.belowMinCohort && <p className="field-error" role="alert">Warning: this export has fewer rows than the minimum group size ({preview.data.minCohortSize}). People could be identifiable.</p>}
          <div className="table-scroll" tabIndex={0} role="region" aria-label="Export preview rows"><table className="list-table">
            <thead><tr>{preview.data.columns.map(column => <th key={column}>{column}</th>)}</tr></thead>
            <tbody>{preview.data.rows.map((row, index) => <tr key={index}>{preview.data!.columns.map(column => <td key={column}>{row[column]}</td>)}</tr>)}</tbody>
          </table></div></>)}
        {(current.status === 'Pending' || current.status === 'Approved') && <>
          <label>Reason (required to reject or revoke)<textarea value={reason} onChange={event => setReason(event.target.value)} /></label>
          <div className="actions">
            {current.status === 'Pending' && <><button className="primary" disabled={busy} onClick={() => void decide('approve')}>Approve export</button>
              <button className="danger" disabled={busy} onClick={() => void decide('reject')}>Reject export</button></>}
            {current.status === 'Approved' && <button className="danger" disabled={busy} onClick={() => void decide('revoke')}>Revoke export</button>}
          </div></>}
        {notice && <p className="scope-note" role="status">{notice}</p>}
        {error && <p className="field-error" role="alert">{error}</p>}
      </div></section>}
    </>}
  </section>
}
