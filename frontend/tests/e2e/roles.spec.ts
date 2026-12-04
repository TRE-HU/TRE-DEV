import { expect, test } from '@playwright/test'

const research = '/projects/methods/datasets/baseline'

for (const scenario of [
  { role: 'coordinator', title: 'Coordinator workspace', label: 'Clinical coordinator', name: 'Dr. Amina Kamau', own: '/coordinator/uploads/new', screen: 'S-03', action: 'Upload', other: '/custodian/requests' },
  { role: 'custodian', title: 'Custodian workspace', label: 'Data custodian', name: 'Daniel Okoro', own: '/custodian/requests/demo-pending', screen: 'S-09b', action: 'Review Queue', other: '/coordinator/uploads/new' },
]) {
  test(scenario.role + ' sees only supported navigation and cannot open other role routes', async ({ page }) => {
    await page.goto('/')
    await page.getByRole('button', { name: 'Sign in as demo ' + scenario.role }).click()
    await expect(page.getByRole('heading', { name: scenario.title })).toBeVisible()
    await expect(page.getByRole('button', { name: scenario.name + ' ' + scenario.label })).toBeVisible()
    await expect(page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link'))
      .toHaveText(scenario.role === 'coordinator' ? ['Home', 'My datasets', scenario.action] : ['Home', scenario.action])
    await expect(page.getByRole('navigation', { name: 'Workspace tabs' })).toHaveText('Home')
    await expect(page.getByRole('button', { name: 'New project' })).toHaveCount(0)
    await page.goto(scenario.own)
    await expect(page.locator('[data-screen="' + scenario.screen + '"]')).toBeVisible()
    await page.goto(scenario.other)
    await expect(page.getByRole('heading', { name: 'Workspace access denied' })).toBeVisible()
    await page.goto(research + '/analysis')
    await expect(page.getByRole('alert')).toContainText('requires the researcher role')
    await expect(page.getByRole('table', { name: 'Analysis results' })).toHaveCount(0)
    await page.getByRole('button', { name: scenario.name + ' ' + scenario.label }).click()
    await page.getByRole('button', { name: 'Sign out' }).click()
    await expect(page.getByRole('button', { name: 'Sign in as demo researcher' })).toBeVisible()
  })
}

test('researcher ownership remains distinct from restricted dataset access', async ({ page }) => {
  await page.goto('/projects')
  await page.getByRole('button', { name: 'Sign in as demo researcher' }).click()
  const owned = page.getByRole('row', { name: /Research methods review/ })
  await expect(owned.getByText('Project owner')).toBeVisible()
  await expect(page.getByRole('button', { name: 'New project' })).toBeVisible()
  await owned.getByRole('link', { name: 'Research methods review' }).click()
  await page.getByRole('link', { name: 'Kisumu HIV & Mental Health Baseline' }).click()
  await expect(page.getByText('Project workspace · Project owner')).toBeVisible()
  await expect(page.getByText('In review', { exact: true })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Explore dataset' })).toHaveCount(0)
  await page.goto(research + '/analysis')
  await expect(page.getByRole('alert')).toContainText('requires approval')
  await page.goto('/custodian/requests')
  await expect(page.getByRole('alert')).toContainText('requires the data custodian role')
})

test('captures role homes and local intake @visual', async ({ page }, info) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Sign in as demo coordinator' }).click()
  await expect(page.getByRole('heading', { name: 'Coordinator workspace' })).toBeVisible()
  await page.screenshot({ path: info.outputPath('coordinator-home.png'), animations: 'disabled' })
  await page.goto('/coordinator/uploads/new')
  await expect(page.getByRole('heading', { name: 'Upload dataset' })).toBeVisible()
  await page.screenshot({ path: info.outputPath('coordinator-upload.png'), animations: 'disabled' })
  await page.getByRole('button', { name: 'Dr. Amina Kamau Clinical coordinator' }).click()
  await page.getByRole('button', { name: 'Sign out' }).click()
  await page.getByRole('button', { name: 'Sign in as demo custodian' }).click()
  await expect(page.getByRole('heading', { name: 'Custodian workspace' })).toBeVisible()
  await page.screenshot({ path: info.outputPath('custodian-home.png'), animations: 'disabled' })
})
