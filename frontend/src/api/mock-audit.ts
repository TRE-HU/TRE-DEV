import type { ActivityEvent, ActivityQuery } from './audit'
import type { User } from './types'

export type DemoEvent = ActivityEvent & { userId: string; subjectId?: string; datasetId?: string; requestId?: string; projectId?: string }
export type EventDetails = Partial<Pick<DemoEvent, 'subjectId' | 'datasetId' | 'requestId' | 'projectId' | 'outcome' | 'previousState' | 'newState'>>

export function createMockAudit() {
  const events: DemoEvent[] = []
  return {
    record(user: User, action: string, resource: string, details: EventDetails = {}) {
      const number = events.length + 1
      const at = new Date(Date.UTC(2026, 11, 3, 15, 0, number)).toISOString()
      const event = { ...details, id: 'demo-activity-' + number, at, action, resource,
        actor: user.displayName, role: user.role, userId: user.userId, simulated: true }
      events.unshift(event)
      return event
    },
    page(query: ActivityQuery, visible: (event: DemoEvent) => boolean) {
      const search = query.search.toLowerCase()
      const action = query.action.toLowerCase()
      const matching = events.filter(event => visible(event)
        && event.action.toLowerCase().includes(action)
        && [event.action, event.resource, event.actor, event.outcome].join(' ').toLowerCase().includes(search))
      const offset = (query.page - 1) * query.pageSize
      return { page: query.page, pageSize: query.pageSize, total: matching.length,
        items: matching.slice(offset, offset + query.pageSize).map(({ userId, subjectId, datasetId, requestId, projectId, ...event }) => {
          void userId; void subjectId; void datasetId; void requestId; void projectId
          return event
        }) }
    },
  }
}
