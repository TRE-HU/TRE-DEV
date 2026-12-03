import type { ApiConfig } from './config'
import { record } from './decoders'
import { ApiError } from './types'

const messages: Record<number, string> = {
  400: 'The TRE could not read this request. Check your inputs.',
  401: 'Your session has expired. Sign in to continue.',
  403: 'You do not have permission for this operation.',
  404: 'This resource is unavailable.',
  409: 'The dataset or request state has changed. Refresh and try again.',
  410: 'This verification link is invalid or expired.',
  413: 'The selected file exceeds the service upload limit.',
  415: 'The service does not support this file format.',
  422: 'The service could not accept these inputs.',
  429: 'Too many requests. Wait a moment before trying again.',
}
const validationFields = new Set([
  'title', 'description', 'sourceInstitution', 'file', 'purpose', 'benefit', 'term', 'definition', 'reason',
  'fullName', 'email', 'organization', 'department', 'position', 'country', 'affiliation',
  'interests', 'orcid', 'invitation', 'consent', 'requestedRole',
])
const isJson = (response: Response) => /^application\/(?:json|[\w.+-]+\+json)(?:\s*;|$)/i.test(response.headers.get('Content-Type') ?? '')
export const invalidResponse = () => new ApiError(502, 'The TRE returned an invalid response. Try again or contact support.')

function publicFieldErrors(value: unknown) {
  if (!record(value)) return undefined
  const fields: Record<string, string> = {}
  for (const [field, message] of Object.entries(value)) {
    if (validationFields.has(field) && typeof message === 'string' && message.trim() &&
        message.length <= 200 && !/[\u0000-\u001f\u007f<>]/u.test(message) &&
        !/stack trace|traceback|\bexception\b|https?:\/\//i.test(message)) fields[field] = message.trim()
  }
  return Object.keys(fields).length ? fields : undefined
}

function fastApiFields(detail: unknown) {
  if (!Array.isArray(detail)) return undefined
  const safeMessages: Record<string, string> = {
    missing: 'This field is required.',
    string_too_short: 'Enter a longer value for this field.',
    string_too_long: 'Enter a shorter value for this field.',
    string_type: 'Enter text for this field.',
    value_error: 'Check the value for this field.',
  }
  const aliases: Record<string, string> = { site: 'sourceInstitution', project_id: 'project', dataset_id: 'dataset' }
  const fields: Record<string, string> = {}
  for (const issue of detail) {
    if (!record(issue) || !Array.isArray(issue.loc) || issue.loc[0] !== 'body' || typeof issue.type !== 'string') continue
    const field = issue.loc.at(-1)
    if (typeof field === 'string' && Object.hasOwn(safeMessages, issue.type)) fields[aliases[field] ?? field] = safeMessages[issue.type]
  }
  return publicFieldErrors(fields)
}

export function createClient(config: ApiConfig) {
  async function request<T>(path: string, read: (response: Response) => Promise<T>, options: {
    method?: string; body?: unknown; signal?: AbortSignal; accept?: string
  } = {}): Promise<T> {
    const { method = 'GET', body, signal, accept = 'application/json' } = options
    const multipart = body instanceof FormData
    const headers = new Headers({ Accept: accept })
    if (body !== undefined && !multipart) headers.set('Content-Type', 'application/json')
    if (method !== 'GET' && config.csrfCookie) {
      const token = document.cookie.split(';').map(part => part.trim())
        .find(part => part.startsWith(config.csrfCookie + '='))?.slice(config.csrfCookie.length + 1)
      if (!token) throw new ApiError(403, 'The request verification token is unavailable. Reload and sign in again.')
      headers.set('X-CSRF-Token', token)
    }
    const timeout = AbortSignal.timeout(config.timeout)
    try {
      const response = await fetch(config.base + path, {
        method, headers, credentials: config.credentials, cache: 'no-store', redirect: 'error',
        signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
        body: multipart ? body : body === undefined ? undefined : JSON.stringify(body),
      })
      if (!response.ok) {
        const status = response.status
        const error = [400, 409, 422].includes(status) && isJson(response)
          ? await response.json().catch(parseError => { if (parseError instanceof SyntaxError) return undefined; throw parseError })
          : undefined
        const code = status === 409 && (error?.code === 'ORIGINAL_OBJECT_EXISTS' || error?.error?.code === 'overwrite_rejected')
          ? 'ORIGINAL_OBJECT_EXISTS' : undefined
        throw new ApiError(status, messages[status] ?? 'The TRE service is unavailable. Try again.', code,
          status === 400 || status === 422 ? publicFieldErrors(error?.fieldErrors) ?? fastApiFields(error?.detail) : undefined)
      }
      return await read(response)
    } catch (error) {
      if (error instanceof ApiError || signal?.aborted) throw error
      if (timeout.aborted) throw new ApiError(504, 'The TRE request timed out. Check the service before repeating a submission.')
      if (error instanceof SyntaxError) throw invalidResponse()
      throw new ApiError(503, 'Could not reach the TRE service. Check your connection and try again.')
    }
  }
  function json<T>(path: string, check: (value: unknown) => boolean, method?: string, body?: unknown, signal?: AbortSignal) {
    return request(path, async response => {
      if (!isJson(response)) throw new ApiError(503, 'The TRE API is unavailable.')
      const result: unknown = await response.json()
      if (!check(result)) throw invalidResponse()
      return result as T
    }, { method, body, signal })
  }
  return { request, json }
}
