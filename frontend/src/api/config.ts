import { ApiError } from './types'

type PublicEnvironment = Record<string, string | boolean | undefined>

export function readApiConfig(env: PublicEnvironment, origin: string) {
  const fail = (name: string) => { throw new ApiError(500, 'TRE configuration is invalid. Ask the deployment team to check ' + name + '.') }
  function endpoint(value: string, name: string) {
    let url: URL
    try { url = new URL(value, origin) }
    catch { return fail(name) }
    if ((!value.startsWith('/') && !/^https?:\/\//i.test(value)) || value.startsWith('//') || url.username ||
        url.password || url.search || url.hash || (url.protocol !== 'https:' && url.origin !== origin)) return fail(name)
    return url
  }
  const base = endpoint(String(env.VITE_TRE_API_BASE ?? '/api/v1').trim(), 'VITE_TRE_API_BASE')
  if (base.pathname === '/') return fail('VITE_TRE_API_BASE')
  const contract = env.VITE_TRE_API_CONTRACT ?? 'fastapi'
  if (contract !== 'fastapi' && contract !== 'provisional') return fail('VITE_TRE_API_CONTRACT')
  const loginEntry = env.VITE_TRE_LOGIN_URL ?? (contract === 'provisional' ? base.href.replace(/\/$/, '') + '/auth/login' : undefined)
  const login = loginEntry === undefined ? undefined : endpoint(String(loginEntry).trim(), 'VITE_TRE_LOGIN_URL').href
  const environment = env.VITE_TRE_ENVIRONMENT ?? (env.DEV ? 'development' : 'production')
  if (environment !== 'development' && environment !== 'staging' && environment !== 'production') return fail('VITE_TRE_ENVIRONMENT')
  const credentials = env.VITE_TRE_CREDENTIALS ?? 'same-origin'
  if (credentials !== 'same-origin' && credentials !== 'include' && credentials !== 'omit') return fail('VITE_TRE_CREDENTIALS')
  if (base.origin !== origin && credentials === 'same-origin') return fail('VITE_TRE_CREDENTIALS')
  const csrfCookie = String(env.VITE_TRE_CSRF_COOKIE ?? '').trim()
  if (csrfCookie && (!/^[\w.-]+$/.test(csrfCookie) || base.origin !== origin || credentials === 'omit')) return fail('VITE_TRE_CSRF_COOKIE')
  const timeout = Number(env.VITE_TRE_TIMEOUT_MS ?? 60_000)
  if (!Number.isInteger(timeout) || timeout < 1000 || timeout > 600_000) return fail('VITE_TRE_TIMEOUT_MS')
  return { base: base.href.replace(/\/$/, ''), login, credentials, csrfCookie, timeout, contract } as const
}

export type ApiConfig = ReturnType<typeof readApiConfig>
