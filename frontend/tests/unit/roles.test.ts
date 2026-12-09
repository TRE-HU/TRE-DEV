import assert from 'node:assert/strict'
import { test } from 'node:test'
import { integrationRoutes, isRole, ownsProject, workspaces } from '../../src/roles.ts'

test('recognizes only confirmed platform roles and gives each its own navigation', () => {
  assert.deepEqual(Object.keys(workspaces), ['Researcher', 'Coordinator', 'Custodian'])
  assert.deepEqual(workspaces.Researcher.navigation, ['Home', 'Projects', 'Discover datasets', 'Datasets', 'Access Requests', 'Explore', 'Charts'])
  assert.deepEqual(workspaces.Coordinator.navigation, ['Home', 'My datasets', 'Upload'])
  assert.deepEqual(workspaces.Custodian.navigation, ['Home', 'Review Queue', 'Export Queue'])
  for (const role of Object.keys(workspaces)) assert.ok(isRole(role))
  for (const role of ['Administrator', 'PI', 'constructor', null]) assert.equal(isRole(role), false)
})

test('reserves only the specified coordinator and custodian screens', () => {
  assert.deepEqual(integrationRoutes.map(route => [route.role, route.screen]), [
    ['Coordinator', 'S-03'], ['Coordinator', 'S-04'], ['Coordinator', 'S-05'], ['Coordinator', 'S-06'],
    ['Custodian', 'S-09'], ['Custodian', 'S-09b'], ['Custodian', 'S-13'],
  ])
  assert.equal(new Set(integrationRoutes.map(route => route.path)).size, integrationRoutes.length)
})

test('presents ownership only when the project explicitly names this user', () => {
  const project = { projectId: 'p', title: 'Project', createdAt: '2026-12-02' }
  assert.equal(ownsProject(undefined, 'u'), false)
  assert.equal(ownsProject(project, 'u'), false)
  assert.equal(ownsProject({ ...project, ownerId: 'another' }, 'u'), false)
  assert.equal(ownsProject({ ...project, ownerId: 'u' }, 'u'), true)
})
