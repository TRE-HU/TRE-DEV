import type { Project, Role } from './api/types.ts'

export type NavigationItem = 'Home' | 'Projects' | 'Discover datasets' | 'Datasets' | 'Access Requests' | 'Explore' | 'Charts' | 'My datasets' | 'Upload' | 'Review Queue' | 'Export Queue'

export const workspaces: Record<Role, { label: string; title: string; navigation: readonly NavigationItem[] }> = {
  Researcher: { label: 'Researcher', title: 'Research workspace', navigation: ['Home', 'Projects', 'Discover datasets', 'Datasets', 'Access Requests', 'Explore', 'Charts'] },
  Coordinator: { label: 'Clinical coordinator', title: 'Coordinator workspace', navigation: ['Home', 'My datasets', 'Upload'] },
  Custodian: { label: 'Data custodian', title: 'Custodian workspace', navigation: ['Home', 'Review Queue', 'Export Queue'] },
}

export const integrationRoutes = [
  { role: 'Coordinator', path: 'coordinator/uploads/new', screen: 'S-03', title: 'Upload dataset' },
  { role: 'Coordinator', path: 'coordinator/datasets/:datasetId/check', screen: 'S-04', title: 'Check report' },
  { role: 'Coordinator', path: 'coordinator/datasets/:datasetId/local-terms', screen: 'S-05', title: 'Document local terms' },
  { role: 'Coordinator', path: 'coordinator/datasets/:datasetId/prepare', screen: 'S-06', title: 'Process and prepare dataset' },
  { role: 'Custodian', path: 'custodian/requests', screen: 'S-09', title: 'Review queue' },
  { role: 'Custodian', path: 'custodian/requests/:requestId', screen: 'S-09b', title: 'Review request' },
  { role: 'Custodian', path: 'custodian/exports', screen: 'S-13', title: 'Export queue' },
] as const

export function isRole(value: unknown): value is Role {
  return typeof value === 'string' && Object.hasOwn(workspaces, value)
}

export function ownsProject(project: Project | undefined, userId: string) {
  return project?.ownerId === userId
}
