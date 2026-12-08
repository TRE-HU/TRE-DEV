import { useEffect, useState, type ReactNode } from 'react'
import { AlertCircle, LoaderCircle } from 'lucide-react'
import { ApiError } from './api/types'

export const errorMessage = (error: unknown) => error instanceof ApiError
  ? [error.message, ...Object.values(error.fields ?? {})].join(' ')
  : 'Could not reach the TRE service. Try again.'
const statusLabels: Record<string, string> = {
  AnalysisReady: 'Analysis ready', InReview: 'In review', CheckFailed: 'Check failed', ProcessFailed: 'Processing failed',
}
export const labelStatus = (value: string) => statusLabels[value] ?? value

export function useResource<T>(load: (signal: AbortSignal) => Promise<T>, key: string): {
  data?: T; error?: unknown; pending?: boolean; retry: () => void
} {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState<{ key: string; load: typeof load; data?: T; error?: unknown; pending?: boolean }>()
  const retry = () => setAttempt(value => value + 1)
  const token = key + ':' + attempt

  useEffect(() => {
    const controller = new AbortController()
    load(controller.signal).then(data => { if (!controller.signal.aborted) setResult({ key: token, load, data }) })
      .catch(error => { if (!controller.signal.aborted) setResult({ key: token, load, error }) })
    return () => controller.abort()
  }, [load, token])

  return { ...(result?.key === token && result.load === load ? result : { pending: true }), retry }
}

export function State({ loading, error, retry, children, variant }: {
  loading?: boolean; error?: unknown; retry?: () => void; children?: ReactNode; variant?: 'privacy'
}) {
  if (loading) return <div className="state loading" role="status"><LoaderCircle size={18} className="spin" /> Loading…</div>
  const blocked = error instanceof ApiError && [401, 403].includes(error.status)
  if (error) return <div className={blocked ? 'state error blocked' : 'state error'} role="alert"><AlertCircle size={18} />
    <span>{errorMessage(error)}</span>{retry && !(error instanceof ApiError && [400, 401, 403, 404, 413, 415, 422, 501].includes(error.status)) &&
      <button onClick={retry}>Retry</button>}
  </div>
  return <div className={variant === 'privacy' ? 'state privacy' : 'state'}>{children}</div>
}

export function Status({ value }: { value: string }) {
  const tone = ['Approved', 'AnalysisReady'].includes(value) ? 'good'
    : ['Denied', 'CheckFailed', 'ProcessFailed'].includes(value) ? 'bad'
      : ['InReview', 'Submitted', 'Pending'].includes(value) ? 'warn'
        : value === 'Processing' ? 'info' : 'neutral'
  return <span className={'status ' + tone}>{labelStatus(value)}</span>
}

export function PageTitle({ title, children, icon }: { title: string; children?: ReactNode; icon?: ReactNode }) {
  return <div className="page-title"><h1>{icon}{title}</h1><div className="actions">{children}</div></div>
}

export function Pager({ total, page, pageSize, onPage }: { total: number; page: number; pageSize: number; onPage: (page: number) => void }) {
  const last = Math.max(1, Math.ceil(total / pageSize))
  const shown = Math.max(0, Math.min(total - (page - 1) * pageSize, pageSize))
  return <div className="pager">
    <span>{shown ? (page - 1) * pageSize + 1 : 0}–{shown ? (page - 1) * pageSize + shown : 0} of {total} records</span>
    <div className="actions"><button disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</button>
      <span>Page {page} of {last}</span><button disabled={page >= last} onClick={() => onPage(page + 1)}>Next</button></div>
  </div>
}
