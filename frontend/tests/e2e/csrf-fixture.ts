import assert from 'node:assert/strict'
import type { Page, Request } from '@playwright/test'

export const csrfCookieName = 'tre_csrf'
const syntheticCredential = 'synthetic-e2e-verification'

export async function seedCsrfCookie(page: Page, origin: string) {
  await page.context().addCookies([{
    name: csrfCookieName,
    value: syntheticCredential,
    url: origin,
    httpOnly: false,
    sameSite: 'Lax',
  }])
}

export async function assertCsrfRequest(request: Request) {
  const headers = await request.allHeaders()
  const cookieMatches = (headers.cookie ?? '').split(';').some(cookie =>
    cookie.trim() === csrfCookieName + '=' + syntheticCredential)
  assert.ok(cookieMatches && headers['x-csrf-token'] === syntheticCredential,
    'Expected the intercepted write to carry the matching synthetic verification cookie and header')
}
