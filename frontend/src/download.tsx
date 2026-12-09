import { useCallback, useEffect, useRef, useState } from 'react'
import { Download, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { datasetUrl, projectUrl, useScope, useTre } from './app'
import { canRequest } from './catalogue'
import { ResearcherExports } from './airlock'
import { ApiError } from './api/types'
import { AuditReference } from './activity'
import { errorMessage, PageTitle, State, Status, useResource } from './ui'

export function GovernedDownload() {
  const scope = useScope()
  const { api } = useTre()
  return <section className="workspace researcher-surface researcher-download" data-screen="S-12">
    <PageTitle title="Governed download" icon={<Download size={21} />} />
    {!scope.data ? <State loading={scope.pending} error={scope.error} retry={scope.retry} /> :
      <DownloadOptions key={scope.projectId + ':' + scope.datasetId} project={scope.projectId} dataset={scope.datasetId} title={scope.data.title}
        mayRequest={canRequest(scope.data)} />}
    {scope.data && !(import.meta.env.DEV && api.demo) && <ResearcherExports project={scope.projectId} dataset={scope.datasetId} />}
  </section>
}

function DownloadOptions({ project, dataset, title, mayRequest }: { project: string; dataset: string; title: string; mayRequest: boolean }) {
  const { api, onError } = useTre()
  const load = useCallback(async (signal: AbortSignal) => {
    const [eligibility, projects] = await Promise.all([api.eligibility(project, dataset, signal), api.projects(signal)])
    return { ...eligibility, projectTitle: projects.find(item => item.projectId === project)?.title }
  }, [api, project, dataset])
  const resource = useResource(load, project + ':' + dataset)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<unknown>()
  const [success, setSuccess] = useState('')
  const [simulatedRows, setSimulatedRows] = useState<number>()
  const [receipt, setReceipt] = useState<string>()
  const attempt = useRef(0)
  const downloadRequest = useRef<AbortController | undefined>(undefined)
  useEffect(() => () => { attempt.current++; downloadRequest.current?.abort() }, [])
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])

  async function download() {
    if (downloadRequest.current) return
    const controller = new AbortController()
    downloadRequest.current = controller
    const current = ++attempt.current
    setBusy(true)
    setError(undefined)
    setSuccess('')
    setSimulatedRows(undefined)
    setReceipt(undefined)
    try {
      const result = await api.download(project, dataset, controller.signal)
      if (attempt.current !== current) return
      if ((import.meta.env.DEV && api.demo) && result.simulated) {
        const count = result.simulatedRowCount
        setSuccess('Demo download authorized. No file or audit record was created.')
        if (count !== undefined) setSimulatedRows(count)
        return
      }
      if (!result.blob) throw new ApiError(502, 'The service did not return a download.')
      const url = URL.createObjectURL(result.blob)
      const link = document.createElement('a')
      link.href = url
      link.download = result.filename ?? 'analysis-data'
      document.body.appendChild(link)
      link.click()
      link.remove()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
      setSuccess(result.auditReceipt ? 'Download started. The server confirmed an audit receipt.' : 'Download started. Audit confirmation was not returned.')
      setReceipt(result.auditReceipt)
    } catch (error) {
      if (attempt.current === current) { setError(error); onError(error) }
    } finally {
      downloadRequest.current = undefined
      if (attempt.current === current) setBusy(false)
    }
  }

  if (resource.pending || resource.error) return <State loading={resource.pending} error={resource.error} retry={resource.retry} />
  if (!resource.data) return null
  const info = resource.data
  const denied = !info.eligible || (error instanceof ApiError && error.status === 403)
  const path = datasetUrl(project, dataset)
  return <section className="panel download-panel" data-screen={denied ? 'S-12e' : undefined}>
    <h2><ShieldCheck size={17} /> {title}</h2>
    <div className="panel-body">
      <dl className="download-context">
        <div><dt>Research project</dt><dd>{info.projectTitle ?? project}</dd></div>
        <div><dt>Project access</dt><dd><Status value={info.accessStatus} /></dd></div>
        <div><dt>Download eligibility</dt><dd>{denied ? 'Unavailable' : api.capabilities?.directDownloadGate ? 'Grant on file' : 'Eligible'}</dd></div>
      </dl>
      <p className="download-policy">{(import.meta.env.DEV && api.demo) ? 'Demo mode checks the prepared synthetic source and records simulated activity. It issues no file or server audit receipt.' :
        'The TRE checks approval and eligibility when you request the prepared analysis file. The service records successful exports.'}</p>
      {denied && <p role="alert" className="field-error">{error ? errorMessage(error) : (info.reasonCode ?? 'Project-scoped approval is required.') + '. No file was issued.'}</p>}
      {error != null && !denied && <p role="alert" className="field-error">{errorMessage(error)}</p>}
      {success && <p role="status" className="success">{success}</p>}
      {simulatedRows !== undefined && <p>{simulatedRows} prepared synthetic records were eligible.</p>}
      {receipt && <p>Audit receipt <AuditReference key={receipt} reference={receipt} /></p>}
      <div className="actions download-actions">
        <button className="primary" disabled={busy || denied} onClick={download}><Download size={15} /> {busy ? 'Requesting…' : (import.meta.env.DEV && api.demo) ? 'Simulate download' : 'Download analysis file'}</button>
        {denied && <Link className="button" to={mayRequest ? path + '/request' : projectUrl(project) + '/requests'}>{mayRequest ? 'Request access' : 'View access requests'}</Link>}
      </div>
      <nav className="actions download-support" aria-label="Download context">
        <Link className="button" to={path}>Dataset details</Link>
        <Link className="button" to="/activity/downloads">Download history</Link>
      </nav>
    </div>
  </section>
}
