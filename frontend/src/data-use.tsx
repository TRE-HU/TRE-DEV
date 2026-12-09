import { useCallback, useEffect, useState } from 'react'
import { useTre } from './app'
import { ApiError, type DataUseTerms } from './api/types'
import { errorMessage, State, useResource } from './ui'

// Data-use agreement: shown before a researcher first opens a dataset, when the server requires it.
export function useDataUse(project: string, dataset: string, active: boolean) {
  const { api } = useTre()
  const load = useCallback((signal: AbortSignal) => active && api.dataUse
    ? api.dataUse.get(project, dataset, signal) : Promise.resolve<DataUseTerms | undefined>(undefined), [api, project, dataset, active])
  const resource = useResource(load, project + ':' + dataset + ':' + active)
  const needed = !!resource.data && resource.data.required && !resource.data.accepted
  return { resource, needed }
}

export function DataUseGate({ project, dataset, resource }: {
  project: string; dataset: string; resource: ReturnType<typeof useDataUse>['resource']
}) {
  const { api, onError } = useTre()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  useEffect(() => { if (resource.error) onError(resource.error) }, [resource.error, onError])
  if (!resource.data) return <State loading={resource.pending} error={resource.error} retry={resource.retry} />
  const terms = resource.data
  async function agree() {
    if (!api.dataUse) return
    setBusy(true); setError(''); setNotice('')
    try { await api.dataUse.accept(project, dataset, terms.version); resource.retry() }
    catch (error) {
      if (error instanceof ApiError && error.status === 409) { setNotice('The terms have changed. Please read the new version below.'); resource.retry() }
      else { setError(errorMessage(error)); onError(error) }
    } finally { setBusy(false) }
  }
  return <section className="panel data-use-agreement" aria-labelledby="data-use-heading">
    <h2 id="data-use-heading">Data-use agreement</h2>
    <div className="panel-body">
      <p>Before you open this dataset, read and accept the terms for using it. Version {terms.version}.</p>
      {notice && <p className="scope-note attention" role="status">{notice}</p>}
      <div className="data-use-terms" tabIndex={0} style={{ whiteSpace: 'pre-wrap', maxHeight: '20rem', overflowY: 'auto' }}>{terms.terms}</div>
      {error && <p className="field-error" role="alert">{error}</p>}
      <div className="actions"><button className="primary" disabled={busy} onClick={() => void agree()}>{busy ? 'Saving…' : 'I agree'}</button></div>
    </div>
  </section>
}
