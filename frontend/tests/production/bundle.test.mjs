import assert from 'node:assert/strict'
import { readdir, readFile } from 'node:fs/promises'
import { test } from 'node:test'

test('production JavaScript excludes demo roles, sign-in controls and fixtures', async () => {
  const directory = new URL('../../dist/assets/', import.meta.url)
  const files = (await readdir(directory)).filter(file => file.endsWith('.js'))
  assert.ok(files.length, 'Build the application before checking the bundle.')
  const bundle = (await Promise.all(files.map(file => readFile(new URL(file, directory), 'utf8')))).join('\n')
  assert.ok(bundle.includes('/auth/login'), 'The institutional login path must be bundled.')
  for (const marker of [
    'signInDemo', 'tre-demo-session', 'Sign in as demo researcher', 'Sign in as demo coordinator',
    'Sign in as demo custodian', 'demo-coordinator', 'demo-custodian', 'demo-researcher',
    'Kisumu HIV & Mental Health Baseline',
    'participant_name', 'ccc_number', 'date_of_birth',
    'TRE-DEMO-VERIFY', 'TRE-DEMO-INVITE', 'Simulate account approval', 'Simulate account rejection', 'demo-onboarded-', 'synthetic-missing-columns.csv',
    'demo-activity-', 'Simulated authorization', 'The demo does not issue audit receipts.',
    'demo-origin-', 'demo-analysis-', 'Switch demo persona', 'Reset demo', 'Start with no projects',
    'Kisumu baseline example', 'This file contains synthetic data only', 'MissingQuotes',
    'Synthetic row number', 'The simulated processing session ended.',
    'Simulate download', 'Simulated structural check report', 'Check selected file',
    'Demo mode checks the prepared synthetic source', 'Demo decisions and notifications are simulated',
  ]) {
    assert.equal(bundle.includes(marker), false, 'Unexpected demo artifact: ' + marker)
  }
  assert.doesNotMatch(bundle, /-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|(?:AKIA|ASIA)[A-Z0-9]{16}|eyJ[A-Za-z0-9_-]{12,}\.eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}/)
  assert.ok(bundle.includes('/download-eligibility'), 'Governed eligibility must be bundled.')
  assert.ok(bundle.includes('/auth/me') && bundle.includes('/datasets/upload'), 'The confirmed FastAPI profile must be bundled.')
  assert.doesNotMatch(bundle, /data:text\/csv|kisumu_baseline_raw|mymemory\.translated\.net/i)
})
