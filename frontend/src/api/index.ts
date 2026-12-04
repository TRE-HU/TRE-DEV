import { createHttpApi } from './http'
import { readApiConfig } from './config'
import { createFastApi } from './fastapi'
import type { TreApi } from './types'

export async function loadApi(): Promise<TreApi> {
  if (import.meta.env.DEV && import.meta.env.MODE === 'demo') {
    return (await import('./mock')).createMockApi()
  }
  const config = readApiConfig(import.meta.env, window.location.origin)
  return config.contract === 'fastapi' ? createFastApi(config) : createHttpApi(config)
}
